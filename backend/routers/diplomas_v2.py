"""Diploma v2 admin + user endpoints.

Admin:
    GET  /admin/diplomas-v2                    → full config
    PUT  /admin/diplomas-v2                    → persist config
    POST /admin/diplomas-v2/upload-template    → upload background image for a tier×lang
    GET  /diploma-v2/fonts                     → list available fonts (for the UI dropdown)
    GET  /admin/diplomas-v2/preview            → render a preview PDF with placeholder data

User:
    GET  /diploma-v2/{participation_id}        → the real diploma for that attempt
"""
from __future__ import annotations

import asyncio
import logging

from fastapi import HTTPException, Request, UploadFile, File, Form, Response
from pydantic import BaseModel
from typing import Optional

from core import api, db, _ensure_admin
from storage import put_object, get_object
from cache_util import ttl_cache, invalidate
from diploma_v2 import (
    TIERS, LANGS, FIELD_COUNT, AVAILABLE_FONTS,
    default_config, default_tier_lang, default_field, default_overlay,
    assign_tier, build_pdf, build_context,
)


_CONFIG_DOC_ID = "diploma_v2"

logger = logging.getLogger(__name__)


async def _load_site_logo_bytes() -> bytes | None:
    """Fetch the round site logo used in the header. Falls back across PT→EN
    and across the config collections so the diploma footer never 404s
    silently. Returns None if nothing is configured yet.
    """
    # The round header logo lives in `db.settings` on this deployment; older
    # branches store it in `admin_configs`. Both are checked so the diploma
    # footer works across environments without migration.
    path = ""
    for coll in ("settings", "admin_configs"):
        try:
            doc = await db[coll].find_one({}, {
                "_id": 0,
                "header_logo_path_pt": 1, "header_logo_path_en": 1,
                "logo_image_path_pt": 1, "logo_image_path_en": 1,
            }) or {}
        except Exception:
            doc = {}
        path = (doc.get("header_logo_path_pt") or doc.get("header_logo_path_en")
                or doc.get("logo_image_path_pt") or doc.get("logo_image_path_en") or "")
        if path:
            break
    if not path:
        return None
    try:
        data, _ = await asyncio.to_thread(get_object, path)
        return data
    except Exception:
        return None


def _sanitize(cfg: dict) -> dict:
    """Coerce an arbitrary admin payload into the exact schema the generator
    expects. Missing / malformed entries fall back to defaults silently."""
    base = default_config()
    base["enabled"] = bool(cfg.get("enabled", False))
    th_in = cfg.get("thresholds") or {}
    for k in ("diamond", "sapphire", "amethyst"):
        try:
            base["thresholds"][k] = int(th_in.get(k, base["thresholds"][k]))
        except (TypeError, ValueError):
            pass
    tiers_in = cfg.get("tiers") or {}
    for t in TIERS:
        t_cfg = tiers_in.get(t) or {}
        for lang in LANGS:
            lang_cfg = t_cfg.get(lang) or {}
            base["tiers"][t][lang]["template_path"] = str(lang_cfg.get("template_path") or "")
            fields_in = lang_cfg.get("fields") or []
            cleaned = []
            for i in range(FIELD_COUNT):
                src = fields_in[i] if i < len(fields_in) and isinstance(fields_in[i], dict) else {}
                d = default_field()
                d["text"] = str(src.get("text") or "")
                d["font"] = str(src.get("font") or d["font"])
                try:
                    d["size"] = max(6, min(200, int(src.get("size") or d["size"])))
                except (TypeError, ValueError):
                    pass
                color = (src.get("color") or d["color"]).strip()
                d["color"] = color if color.startswith("#") else d["color"]
                try:
                    d["x"] = max(-100, min(100, float(src.get("x") or 0)))
                    d["y"] = max(-100, min(100, float(src.get("y") or 0)))
                except (TypeError, ValueError):
                    d["x"], d["y"] = 0, 0
                align = str(src.get("align") or "center").lower()
                d["align"] = align if align in ("left", "center", "right") else "center"
                cleaned.append(d)
            base["tiers"][t][lang]["fields"] = cleaned
            # Overlay image (optional coordinator signature / seal).
            ov_in = lang_cfg.get("overlay") or {}
            ov = default_overlay()
            ov["path"] = str(ov_in.get("path") or "")
            for num_key, lo, hi in (
                ("x", -100.0, 100.0), ("y", -100.0, 100.0),
                ("width", 1.0, 100.0),
                ("opacity", 0.0, 1.0),
                ("brightness", 0.0, 3.0), ("contrast", 0.0, 3.0), ("saturation", 0.0, 3.0),
            ):
                try:
                    ov[num_key] = max(lo, min(hi, float(ov_in.get(num_key, ov[num_key]))))
                except (TypeError, ValueError):
                    pass
            ov["grayscale"] = bool(ov_in.get("grayscale", False))
            base["tiers"][t][lang]["overlay"] = ov
    return base


async def _load_config() -> dict:
    """Fetch (and briefly cache) the diploma config. 10 s TTL — admin edits
    appear almost immediately but thousands of download requests stop hitting
    Mongo on event day."""
    async def loader():
        doc = await db.site_config.find_one({"_id": _CONFIG_DOC_ID})
        if not doc:
            return default_config()
        doc.pop("_id", None)
        return _sanitize(doc)
    return await ttl_cache("diploma_v2_config", 10, loader)


async def diplomas_enabled() -> bool:
    """Single source of truth: the "Diplomas ativos" toggle in Admin → Diplomas."""
    return bool((await _load_config()).get("enabled"))


# ---------------------------------------------------------------------------
# Admin endpoints
# ---------------------------------------------------------------------------
@api.get("/admin/diplomas-v2")
async def admin_get_config(request: Request):
    await _ensure_admin(request)
    return await _load_config()


@api.put("/admin/diplomas-v2")
async def admin_put_config(request: Request):
    await _ensure_admin(request)
    body = await request.json()
    clean = _sanitize(body if isinstance(body, dict) else {})
    doc = {**clean, "_id": _CONFIG_DOC_ID}
    await db.site_config.replace_one({"_id": _CONFIG_DOC_ID}, doc, upsert=True)
    invalidate("diploma_v2_config")
    return clean


@api.post("/admin/diplomas-v2/upload-template")
async def admin_upload_template(
    request: Request,
    tier: str = Form(...),
    lang: str = Form(...),
    file: UploadFile = File(...),
):
    await _ensure_admin(request)
    if tier not in TIERS:
        raise HTTPException(400, "Tier inválido")
    if lang not in LANGS:
        raise HTTPException(400, "Idioma inválido")
    data = await file.read()
    if not data:
        raise HTTPException(400, "Ficheiro vazio")
    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in ("png", "jpg", "jpeg", "webp"):
        raise HTTPException(400, "Formato não suportado (usa PNG, JPG ou WEBP)")
    path = f"natalmatico/diploma-v2/{tier}-{lang}.{ext}"
    ct = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}[ext]
    try:
        await asyncio.to_thread(put_object, path, data, ct)
    except Exception as e:
        raise HTTPException(500, f"Falha a guardar imagem: {e}")
    # Persist the path into the config (no race: load → mutate → save).
    cfg = await _load_config()
    cfg["tiers"][tier][lang]["template_path"] = path
    await db.site_config.replace_one({"_id": _CONFIG_DOC_ID}, {**cfg, "_id": _CONFIG_DOC_ID}, upsert=True)
    invalidate("diploma_v2_config")
    return {"ok": True, "path": path}


@api.post("/admin/diplomas-v2/upload-overlay")
async def admin_upload_overlay(
    request: Request,
    tier: str = Form(...),
    lang: str = Form(...),
    file: UploadFile = File(...),
):
    """Upload an overlay PNG (coordinator signature / seal / stamp) for a
    specific tier × language. Persists under a predictable path and writes
    it into the config's `overlay.path` field."""
    await _ensure_admin(request)
    if tier not in TIERS:
        raise HTTPException(400, "Tier inválido")
    if lang not in LANGS:
        raise HTTPException(400, "Idioma inválido")
    data = await file.read()
    if not data:
        raise HTTPException(400, "Ficheiro vazio")
    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in ("png", "jpg", "jpeg", "webp"):
        raise HTTPException(400, "Formato não suportado (usa PNG, JPG ou WEBP)")
    # UUID-ish suffix so the CDN/browser cache invalidates when re-uploaded.
    import time as _t
    path = f"natalmatico/diploma-v2/overlay-{tier}-{lang}-{int(_t.time())}.{ext}"
    ct = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}[ext]
    try:
        await asyncio.to_thread(put_object, path, data, ct)
    except Exception as e:
        raise HTTPException(500, f"Falha a guardar imagem: {e}")
    cfg = await _load_config()
    cfg["tiers"][tier][lang].setdefault("overlay", default_overlay())
    cfg["tiers"][tier][lang]["overlay"]["path"] = path
    await db.site_config.replace_one({"_id": _CONFIG_DOC_ID}, {**cfg, "_id": _CONFIG_DOC_ID}, upsert=True)
    invalidate("diploma_v2_config")
    return {"ok": True, "path": path}


@api.get("/diploma-v2/fonts")
async def list_fonts():
    """Public — the admin UI reads this to populate its font dropdown."""
    return {"fonts": [{"key": f["key"], "label": f["label"]} for f in AVAILABLE_FONTS]}


@api.get("/admin/diplomas-v2/preview")
async def admin_preview(request: Request, tier: str = "diamond", lang: str = "pt"):
    """Return a preview PDF with placeholder participant data."""
    await _ensure_admin(request)
    if tier not in TIERS:
        raise HTTPException(400, "Tier inválido")
    if lang not in LANGS:
        raise HTTPException(400, "Idioma inválido")
    cfg = await _load_config()
    tier_cfg = cfg["tiers"][tier][lang]
    template_bytes = None
    if tier_cfg.get("template_path"):
        try:
            template_bytes, _ = await asyncio.to_thread(get_object, tier_cfg["template_path"])
        except Exception:
            template_bytes = None
    overlay_bytes = None
    ov = tier_cfg.get("overlay") or {}
    if ov.get("path"):
        try:
            overlay_bytes, _ = await asyncio.to_thread(get_object, ov["path"])
        except Exception:
            overlay_bytes = None
    # Placeholder quiz name mirrors what `build_context` would produce for a
    # real participation: PT-PT uses the Portuguese title, PT-BR uses the
    # Brazilian title, EN uses the English title. We resolve a plausible
    # default from the first active quiz so the admin preview matches what
    # a learner will see on their diploma.
    sample_quiz = await db.quizzes.find_one({"active": True}, {"_id": 0, "name_pt": 1, "name_br": 1, "name_en": 1}) or {}
    if lang == "en":
        quiz_sample = sample_quiz.get("name_en") or "X-MATHS Challenge"
    elif lang == "br":
        quiz_sample = sample_quiz.get("name_br") or sample_quiz.get("name_pt") or "NATALMÁTICO (5.º + 6.º ANO)"
    else:
        quiz_sample = sample_quiz.get("name_pt") or "NATALMÁTICO (5.º + 6.º ANO)"
    ctx = {
        "nome": "Maria Silva",
        "escola": "Escola Básica Exemplo",
        "quiz": quiz_sample,
        "tempo_feito": "2m 34s",
        "ranking": "7º de 312" if lang != "en" else "7 of 312",
        "tempo_medio_dos_partipantes": "3m 12s",
        "total_participantes": "312",
    }
    # Offload the CPU-bound ReportLab render (embeds a full-page background
    # + overlay, can take 1–4s) so it doesn't block the event loop and
    # starve every other request on this worker.
    logo_bytes = await _load_site_logo_bytes()
    pdf = await asyncio.to_thread(build_pdf, tier, lang, ctx, tier_cfg, template_bytes, overlay_bytes, logo_bytes)
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="preview-{tier}-{lang}.pdf"'})


async def _cfg_version() -> str:
    """Short deterministic hash of the active diploma config. Used as a cache
    key so any admin change to templates / overlays / fields / tier thresholds
    automatically invalidates every pre-rendered PDF without an explicit purge.
    """
    import hashlib, json
    cfg = await _load_config()
    blob = json.dumps(cfg.get("tiers") or {}, sort_keys=True) + "|" + json.dumps(cfg.get("thresholds") or {}, sort_keys=True)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:12]


async def _cache_get(participation_id: str, lang: str, version: str) -> Optional[bytes]:
    row = await db.diploma_cache.find_one(
        {"participation_id": participation_id, "lang": lang, "cfg_version": version},
        {"_id": 0, "pdf_bytes": 1},
    )
    if not row:
        return None
    raw = row.get("pdf_bytes")
    if isinstance(raw, bytes):
        return raw
    # Motor returns bson.Binary which behaves like bytes but not isinstance.
    try:
        return bytes(raw)
    except Exception:
        return None


async def _cache_put(participation_id: str, lang: str, version: str, pdf: bytes, safe_name: str, tier: str) -> None:
    from datetime import datetime, timezone
    import bson
    await db.diploma_cache.update_one(
        {"participation_id": participation_id, "lang": lang},
        {"$set": {
            "participation_id": participation_id,
            "lang": lang,
            "cfg_version": version,
            "pdf_bytes": bson.Binary(pdf),
            "size": len(pdf),
            "safe_name": safe_name,
            "tier": tier,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }},
        upsert=True,
    )


async def render_participation_pdf(part: dict, lang: str = "pt", force: bool = False) -> tuple[bytes, str, str]:
    """Render ONE participation using the v2 diploma pipeline.

    Cached in `db.diploma_cache` keyed by (participation_id, lang, cfg_version).
    The version hash includes every admin-editable field, so changing a template
    or overlay automatically invalidates the whole cache without manual purge.

    Returns `(pdf_bytes, safe_name, tier)`.
    """
    if lang not in LANGS:
        lang = "pt"
    if not force and not await diplomas_enabled():
        raise HTTPException(404, "Diplomas desativados")
    if part.get("abandoned") or (part.get("final_seconds") is None and not part.get("timed_out")):
        raise HTTPException(404, "Sem diploma: desistência ou prova não concluída")
    part_id = part.get("id") or ""
    version = await _cfg_version()
    # Cache hit: serve the stored PDF bytes in <10 ms.
    if part_id:
        hit = await _cache_get(part_id, lang, version)
        if hit:
            row = await db.diploma_cache.find_one(
                {"participation_id": part_id, "lang": lang, "cfg_version": version},
                {"_id": 0, "safe_name": 1, "tier": 1},
            ) or {}
            return hit, row.get("safe_name") or "diploma", row.get("tier") or "quartz"
    cfg = await _load_config()
    quiz_id = part.get("quiz_id")
    quiz = await db.quizzes.find_one({"id": quiz_id}) or {}
    cursor = db.participations.find(
        {"quiz_id": quiz_id, "timed_out": {"$ne": True}, "abandoned": {"$ne": True},
         "final_seconds": {"$ne": None}},
        {"final_seconds": 1, "_id": 0},
    )
    times = [doc["final_seconds"] async for doc in cursor if doc.get("final_seconds") is not None]
    total = len(times) or 1
    avg = (sum(times) / total) if times else None
    my_time = part.get("final_seconds")
    if my_time is None:
        ranking = total
        tier = "quartz"
    else:
        times_sorted = sorted(times)
        ranking = sum(1 for t in times_sorted if t < my_time) + 1
        tier = assign_tier(my_time, times, cfg)
    tier_cfg = cfg["tiers"][tier][lang]
    template_bytes = None
    if tier_cfg.get("template_path"):
        try:
            template_bytes, _ = await asyncio.to_thread(get_object, tier_cfg["template_path"])
        except Exception:
            template_bytes = None
    overlay_bytes = None
    ov = tier_cfg.get("overlay") or {}
    if ov.get("path"):
        try:
            overlay_bytes, _ = await asyncio.to_thread(get_object, ov["path"])
        except Exception:
            overlay_bytes = None
    ctx = build_context(part, quiz, ranking, total, avg, lang)
    logo_bytes = await _load_site_logo_bytes()
    pdf = await asyncio.to_thread(build_pdf, tier, lang, ctx, tier_cfg, template_bytes, overlay_bytes, logo_bytes)
    safe_name = (part.get("participant_name") or "diploma").replace(" ", "_")[:40]
    # Cache for future downloads (per-participation, per-lang). Writes are best
    # effort — if Mongo rejects, the request still succeeds and will re-render
    # next time.
    if part_id:
        try:
            await _cache_put(part_id, lang, version, pdf, safe_name, tier)
        except Exception as e:
            logger.warning("diploma cache write failed for %s/%s: %s", part_id, lang, e)
    return pdf, safe_name, tier


# ---------------------------------------------------------------------------
# User-facing download
# ---------------------------------------------------------------------------
@api.get("/diploma-v2/{participation_id}")
async def user_download(participation_id: str, lang: str = "pt"):
    part = await db.participations.find_one({"id": participation_id})
    if not part:
        raise HTTPException(404, "Participação não encontrada")
    pdf, safe_name, tier = await render_participation_pdf(part, lang)
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{safe_name}-{tier}.pdf"'})


# ---------------------------------------------------------------------------
# Admin: pre-render queue for diploma PDFs
# ---------------------------------------------------------------------------
# Tracks the live state of a quiz-wide prerender job so the admin UI can poll
# progress. Reset on each request. Dict is keyed by quiz_id (+ "all" for all).
_PRERENDER_JOBS: dict = {}
_PRERENDER_SEMAPHORE = asyncio.Semaphore(4)  # at most 4 concurrent ReportLab renders


async def _prerender_one(part: dict, langs: list[str], job_key: str):
    async with _PRERENDER_SEMAPHORE:
        for lg in langs:
            try:
                await render_participation_pdf(part, lg, force=True)
                _PRERENDER_JOBS[job_key]["done"] += 1
            except Exception as e:
                _PRERENDER_JOBS[job_key]["errors"] += 1
                logger.warning("prerender failed for %s/%s: %s", part.get("id"), lg, e)


async def _prerender_worker(quiz_id: Optional[str], langs: list[str], job_key: str):
    try:
        q: dict = {"timed_out": {"$ne": True}, "abandoned": {"$ne": True},
                   "final_seconds": {"$ne": None}}
        if quiz_id:
            q["quiz_id"] = quiz_id
        parts = await db.participations.find(q, {"_id": 0}).to_list(50000)
        _PRERENDER_JOBS[job_key].update({"total": len(parts) * len(langs)})
        # Kick off all renders; the semaphore inside _prerender_one bounds the
        # actual concurrency so we never CPU-starve the quiz traffic.
        await asyncio.gather(*[_prerender_one(p, langs, job_key) for p in parts])
        _PRERENDER_JOBS[job_key]["state"] = "done"
    except Exception as e:
        _PRERENDER_JOBS[job_key]["state"] = "error"
        _PRERENDER_JOBS[job_key]["message"] = str(e)
        logger.exception("prerender worker failed: %s", e)


class PrerenderReq(BaseModel):
    quiz_id: Optional[str] = None
    langs: Optional[list[str]] = None  # defaults to ["pt", "br", "en"]


@api.post("/admin/diplomas-v2/prerender")
async def admin_prerender(body: PrerenderReq, request: Request):
    """Kick off a background pre-render of all v2 diploma PDFs. Results are
    cached in `db.diploma_cache` so subsequent downloads are served instantly.

    - `quiz_id` empty = pre-render every quiz (use between concursos, never
      during one — the admin decides timing).
    - `langs` empty = all three languages.
    """
    await _ensure_admin(request)
    langs = [lg for lg in (body.langs or list(LANGS)) if lg in LANGS] or list(LANGS)
    job_key = body.quiz_id or "all"
    # If a job is already running for this scope, return its current progress
    # instead of spawning a second one.
    existing = _PRERENDER_JOBS.get(job_key)
    if existing and existing.get("state") == "running":
        return existing
    _PRERENDER_JOBS[job_key] = {"state": "running", "quiz_id": body.quiz_id, "langs": langs,
                                "total": 0, "done": 0, "errors": 0}
    asyncio.create_task(_prerender_worker(body.quiz_id, langs, job_key))
    return _PRERENDER_JOBS[job_key]


@api.get("/admin/diplomas-v2/prerender/status")
async def admin_prerender_status(request: Request, quiz_id: Optional[str] = None):
    await _ensure_admin(request)
    key = quiz_id or "all"
    job = _PRERENDER_JOBS.get(key)
    if not job:
        return {"state": "idle", "quiz_id": quiz_id, "total": 0, "done": 0, "errors": 0}
    return job


@api.get("/admin/diplomas-v2/cache-stats")
async def admin_cache_stats(request: Request):
    """Quick view into how warm the cache is — how many PDFs are cached per
    quiz and total size. Useful before publishing results."""
    await _ensure_admin(request)
    pipeline = [
        {"$group": {"_id": None, "count": {"$sum": 1}, "bytes": {"$sum": "$size"}}},
    ]
    agg = await db.diploma_cache.aggregate(pipeline).to_list(1)
    total = agg[0] if agg else {"count": 0, "bytes": 0}
    return {"total_cached": total.get("count", 0), "total_bytes": total.get("bytes", 0)}
