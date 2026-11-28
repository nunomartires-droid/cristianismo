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

from fastapi import HTTPException, Request, UploadFile, File, Form, Response
from pydantic import BaseModel

from core import api, db, _ensure_admin
from storage import put_object, get_object
from cache_util import ttl_cache, invalidate
from diploma_v2 import (
    TIERS, LANGS, FIELD_COUNT, AVAILABLE_FONTS,
    default_config, default_tier_lang, default_field, default_overlay,
    assign_tier, build_pdf, build_context,
)


_CONFIG_DOC_ID = "diploma_v2"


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


async def render_participation_pdf(part: dict, lang: str = "pt") -> tuple[bytes, str, str]:
    """Render ONE participation using the v2 diploma pipeline.

    Returns `(pdf_bytes, safe_name, tier)`. Separated from `user_download` so
    the teacher-bulk endpoints in `diplomas.py` can share the exact same
    rendering (template + overlay + OFFICIAL seal + Eudactica footer) and
    the admin-configured fields/tiers apply identically to both flows.
    """
    cfg = await _load_config()
    if not cfg.get("enabled"):
        raise HTTPException(404, "Diplomas desativados")
    if lang not in LANGS:
        lang = "pt"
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
