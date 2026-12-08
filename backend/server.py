"""NATALMÁTICO API — application entrypoint.

Shared state (db, router `api`, base helpers) lives in `core`; shared models in
`models`. Route groups are being progressively split into `routers/` modules.
"""
from core import logger, client, db, api, _gen_id, _now_iso

import os
import asyncio

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from auth import hash_password, verify_password
from storage import init_storage
from default_texts import DEFAULT_TEXTS

app = FastAPI(title="NATALMATICO API")

# Modular route groups (importing registers their routes on the shared `api` router).
from routers import uploads as _r_uploads  # noqa: E402,F401
from routers import rankings as _r_rankings  # noqa: E402,F401
from routers import texts as _r_texts  # noqa: E402,F401
from routers import newsletter as _r_newsletter  # noqa: E402,F401
from routers import quizzes as _r_quizzes  # noqa: E402,F401
from routers import questions as _r_questions  # noqa: E402,F401
from routers import credentials as _r_credentials  # noqa: E402,F401
from routers import email_logs as _r_email_logs  # noqa: E402,F401
from routers import diploma_configs as _r_diploma_configs  # noqa: E402,F401
from routers import settings as _r_settings  # noqa: E402,F401
from routers.settings import get_settings  # noqa: E402
from routers import auth as _r_auth  # noqa: E402,F401
from routers import accounts as _r_accounts  # noqa: E402,F401
from routers import buttons as _r_buttons  # noqa: E402,F401
from routers import site_config as _r_site_config  # noqa: E402,F401
from routers import email as _r_email  # noqa: E402,F401
from routers import diplomas as _r_diplomas  # noqa: E402,F401
from routers import diplomas_v2 as _r_diplomas_v2  # noqa: E402,F401
from routers import enrollments_payments as _r_enroll_pay  # noqa: E402,F401
from routers import smtp_config as _r_smtp  # noqa: E402,F401
from routers import email_templates as _r_email_templates  # noqa: E402,F401
from routers import health as _r_health  # noqa: E402,F401
from routers import test_zone as _r_test_zone  # noqa: E402,F401
from routers import play as _r_play  # noqa: E402,F401
from routers import perf_api as _r_perf  # noqa: E402,F401
from routers import payment_config_api as _r_pc  # noqa: E402,F401
from routers import brand_preview as _r_brand_preview  # noqa: E402,F401
from routers import quiz_transfer as _r_quiz_transfer  # noqa: E402,F401
from routers import quiz_bulk as _r_quiz_bulk  # noqa: E402,F401
from routers.enrollments_payments import _ifthenpay_poll_loop  # noqa: E402
from perf import PerfMiddleware, alerts_loop  # noqa: E402


# ============= STARTUP =============


async def _migrate_english_texts():
    """One-shot (idempotent): replace legacy English text values in the
    `site_texts` collection with the current default from DEFAULT_TEXTS.
    Safe to run on every boot — only writes when the current value differs
    from the default AND is one of the known legacy strings."""
    try:
        LEGACY_EN = {
            "compete_login": {"Sign in", "Sign In", "SIGN IN", "sign in"},
            # Older EN default for compete_title; replace with the current one
            # on boot so production reflects the latest copywriting without a
            # manual edit in Admin → Textos.
            "compete_title": {"Log in to start your competition.",
                              "Log in to start your competition",
                              "Login to start your competition.",
                              "Login to start your competition"},
        }
        fixed = 0
        async for doc in db.site_texts.find({"en": {"$exists": True}}):
            key = doc.get("key")
            en_val = doc.get("en")
            if not isinstance(en_val, str):
                continue
            new_default = (DEFAULT_TEXTS.get(key) or {}).get("en")
            should_update = False
            if not en_val.strip() and new_default:
                # Earlier migration blanked the field; restore the default.
                should_update = True
            elif "NATALM" in en_val.upper() and new_default and "NATALM" not in new_default.upper():
                should_update = True
            elif key in LEGACY_EN and en_val in LEGACY_EN[key] and new_default:
                should_update = True
            if should_update and en_val != new_default:
                await db.site_texts.update_one(
                    {"_id": doc["_id"]},
                    {"$set": {"en": new_default, "updated_at": _now_iso()}},
                )
                fixed += 1
        if fixed:
            logger.info("Migrated %d English text value(s) in site_texts to current defaults", fixed)
    except Exception as e:
        logger.warning("_migrate_english_texts failed (non-fatal): %s", e)


async def ensure_indexes():
    """Create indexes for hot-path queries (idempotent). Critical for the December
    peak (~2000 concurrent users taking timed quizzes)."""
    try:
        # users — auth lookups by email
        await db.users.create_index("email")
        # teacher/parent accounts
        await db.accounts.create_index("email")
        await db.accounts.create_index("id")
        await db.accounts.create_index("google_sub")
        await db.accounts.create_index("facebook_sub")
        # quizzes — fetched by id constantly; listed by type/active and ordered
        await db.quizzes.create_index("id")
        await db.quizzes.create_index([("type", 1), ("active", 1)])
        await db.quizzes.create_index("order")
        # questions — loaded per quiz
        await db.questions.create_index("quiz_id")
        await db.questions.create_index("id")
        # credentials — HOT during contest login/start/submit
        await db.credentials.create_index([("quiz_id", 1), ("username", 1)])
        await db.credentials.create_index([("username", 1), ("password", 1)])
        await db.credentials.create_index("id")
        await db.credentials.create_index("email")
        await db.credentials.create_index("enrollment_id")
        await db.credentials.create_index([("quiz_id", 1), ("is_test", 1)])
        # participations — HOTTEST during contest (submit + ranking)
        await db.participations.create_index([("quiz_id", 1), ("username", 1)])
        await db.participations.create_index([("quiz_id", 1), ("timed_out", 1), ("final_seconds", 1)])
        await db.participations.create_index([("quiz_id", 1), ("submitted_at", 1)])
        await db.participations.create_index([("username", 1), ("submitted_at", -1)])
        await db.participations.create_index("participant_id")
        await db.participations.create_index("id")
        # participants — looked up by id on submit, and by (quiz_id, username) on reset
        await db.participants.create_index("id")
        await db.participants.create_index([("quiz_id", 1), ("username", 1)])
        # files — served on every image request; without this, each /api/files/*
        # call scans the entire collection even on cache hits
        await db.files.create_index([("storage_path", 1), ("is_deleted", 1)])
        # enrollments
        await db.enrollments.create_index("quiz_id")
        await db.enrollments.create_index("id")
        await db.enrollments.create_index("created_at")
        # payments
        await db.payment_transactions.create_index("session_id")
        await db.payment_transactions.create_index("ifthenpay_order_id")
        await db.payment_transactions.create_index("reference")
        await db.payment_transactions.create_index("created_at")
        # misc
        await db.home_buttons.create_index("order")
        await db.side_buttons.create_index([("group", 1), ("order", 1)])
        await db.site_texts.create_index("key")
        await db.newsletter_subscribers.create_index("email")
        # Back-fill quiz-level penalty on legacy quizzes that still relied on the
        # now-removed per-question penalty_seconds. Default to 90 s so the admin
        # can tune it afterwards. Idempotent — only touches docs missing the key.
        await db.quizzes.update_many(
            {"penalty_seconds": {"$exists": False}},
            {"$set": {"penalty_seconds": 90}},
        )
        logger.info("Indexes ensured")
    except Exception as e:
        logger.warning(f"ensure_indexes failed (non-fatal): {e}")
    # Diploma cache: compound unique index on (participation_id, lang). The
    # cfg_version column is checked at read time to decide whether to serve
    # the cached PDF or re-render after an admin change.
    try:
        await db.diploma_cache.create_index(
            [("participation_id", 1), ("lang", 1)], unique=True
        )
    except Exception as e:
        logger.warning(f"diploma_cache index skipped (non-fatal): {e}")


@app.on_event("startup")
async def on_startup():
    # Seed admin
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@natalmatico.pt").lower()
    admin_password = os.environ.get("ADMIN_PASSWORD", "Natal2026!")
    # If the admin already changed their own email/password in Admin → "O meu acesso",
    # never re-seed or reset it from env vars again.
    managed = await db.users.find_one({"role": "admin", "credentials_managed_in_app": True})
    existing = await db.users.find_one({"email": admin_email})
    if managed:
        pass
    elif not existing:
        await db.users.insert_one({
            "id": _gen_id(),
            "email": admin_email,
            "password_hash": hash_password(admin_password),
            "role": "admin",
            "created_at": _now_iso(),
        })
        logger.info(f"Seeded admin: {admin_email}")
    elif not verify_password(admin_password, existing["password_hash"]):
        await db.users.update_one(
            {"email": admin_email},
            {"$set": {"password_hash": hash_password(admin_password)}},
        )
        logger.info("Admin password updated from .env")

    # Seed default site texts (idempotent: only insert missing keys)
    for key, vals in DEFAULT_TEXTS.items():
        existing = await db.site_texts.find_one({"key": key})
        if not existing:
            await db.site_texts.insert_one({
                "key": key, "pt": vals["pt"], "en": vals["en"], "updated_at": _now_iso(),
            })
    # Prime the brand-name cache (Admin-editable site name) from site texts.
    try:
        from routers.texts import _load_texts
        await _load_texts()
    except Exception as e:
        logger.warning(f"brand cache prime failed (non-fatal): {e}")

    # Seed default GERAL side buttons (idempotent: only if none exist yet)
    if await db.side_buttons.count_documents({"group": "geral"}) == 0:
        for i, (pt, en, color, icon) in enumerate([
            ("Novidades", "News", "coral", "sparkles"),
            ("Passatempo", "Giveaway", "teal", "gift"),
        ]):
            await db.side_buttons.insert_one({
                "id": _gen_id(), "group": "geral",
                "label_pt": pt, "label_en": en, "subtitle_pt": "", "subtitle_en": "",
                "icon": icon, "color": color, "format": "clay", "effect": "lift", "size": "sm",
                "title_size": 0, "subtitle_size": 0,
                "link_type": "internal", "link_url": "/", "active": True, "order": i,
                "created_at": _now_iso(),
            })
        logger.info("Seeded default GERAL side buttons")

    # Seed settings
    await get_settings()

    # One-shot migrations
    await _migrate_english_texts()

    # Ensure DB indexes (critical for high-concurrency December peak)
    await ensure_indexes()

    # Init storage (non-fatal)
    init_storage()
    # Start Ifthenpay payment poller (Multibanco/PIX confirmation without callback)
    asyncio.create_task(_ifthenpay_poll_loop())
    # Start sustained-overload alert checker (CPU/latency)
    asyncio.create_task(alerts_loop())
    logger.info("Startup complete")


@app.on_event("shutdown")
async def on_shutdown():
    client.close()


app.include_router(api)

# Perf monitoring middleware (adds <0.2ms/req; stores a 5-min sliding window per worker).
app.add_middleware(PerfMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count"],
)
