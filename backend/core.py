"""Shared core: env loading, logger, Mongo client/db, the shared `api` router
and low-level helpers used across all route modules."""
from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

import os
import uuid
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Request
from motor.motor_asyncio import AsyncIOMotorClient

from auth import get_current_admin
from email_service import send_email

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("natalmatico")

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(
    mongo_url,
    maxPoolSize=int(os.environ.get('MONGO_MAX_POOL_SIZE', '200')),
    minPoolSize=int(os.environ.get('MONGO_MIN_POOL_SIZE', '10')),
    serverSelectionTimeoutMS=5000,
    connectTimeoutMS=5000,
    waitQueueTimeoutMS=10000,
    retryWrites=True,
)
db = client[os.environ['DB_NAME']]

# Shared router — every route module registers on this one.
api = APIRouter(prefix="/api")

DIPLOMA_CATEGORIES = ["top10", "top20", "top50", "above_avg", "below_avg", "timeout"]

CATEGORY_DEFS = {
    "top10":     {"pt": "Diploma Top 10", "en": "Top 10 Diploma"},
    "top20":     {"pt": "Diploma Top 20", "en": "Top 20 Diploma"},
    "top50":     {"pt": "Diploma Top 50", "en": "Top 50 Diploma"},
    "above_avg": {"pt": "Resultado acima da média", "en": "Above-average result"},
    "below_avg": {"pt": "Resultado abaixo da média", "en": "Below-average result"},
    "timeout":   {"pt": "Tempo esgotado", "en": "Time ran out"},
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _gen_id() -> str:
    return str(uuid.uuid4())


def _clean(doc: dict) -> dict:
    if not doc:
        return doc
    doc.pop("_id", None)
    return doc


async def _ensure_admin(req: Request) -> dict:
    return await get_current_admin(req)


async def _send_email(to: str, subject: str, body_html: str, body_text: str = "",
                      lang: str = "pt", cc: str = "", attachments: list = None,
                      context: str = "") -> bool:
    """Send an email and record the outcome in db.email_logs for auditing.
    Uses the admin SMTP config from the DB (falls back to environment variables)."""
    smtp_cfg = await db.smtp_config.find_one({"id": "smtp"}, {"_id": 0}) or {}
    # Append the configurable email footer (Admin → Emails) to every message.
    lg = (lang or "pt").lower()
    footer = smtp_cfg.get(f"footer_{lg}") or smtp_cfg.get("footer_pt") or ""
    if footer:
        import re
        footer_html = footer.replace("\n", "<br>")
        block = ('<div style="color:#888;font-size:12px;line-height:1.55;margin-top:14px;'
                 'border-top:1px solid #e5e5e5;padding-top:12px">' + footer_html + '</div>')
        idx = body_html.rfind("</div>")
        body_html = (body_html[:idx] + block + body_html[idx:]) if idx != -1 else (body_html + block)
        body_text = (body_text or "") + "\n\n----\n" + re.sub(r"<[^>]+>", "", footer)
    ok, error = send_email(to, subject, body_html, body_text, lang=lang, cc=cc,
                           attachments=attachments, config=smtp_cfg)
    try:
        await db.email_logs.insert_one({
            "id": _gen_id(), "to": to, "cc": cc or "", "subject": subject,
            "lang": lang, "context": context, "ok": bool(ok),
            "error": error or "", "created_at": _now_iso(),
        })
    except Exception as e:
        logger.error("email_log insert failed: %s", e)
    return bool(ok)
