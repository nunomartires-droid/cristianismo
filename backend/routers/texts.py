"""Site i18n texts (PT/EN)."""
from fastapi import Request, Response
from core import api, db, _ensure_admin, _now_iso
from cache_util import ttl_cache, invalidate
from models import SiteTextUpdate
import brand


async def _load_texts():
    items = await db.site_texts.find({}, {"_id": 0}).to_list(500)
    out = {}
    for d in items:
        out[d["key"]] = {"pt": d.get("pt", ""), "en": d.get("en", ""), "br": d.get("br", "")}
    brand.set_from_texts(out)
    return out


@api.get("/texts")
async def get_texts(response: Response = None):
    if response is not None:
        response.headers["Cache-Control"] = "public, max-age=10, stale-while-revalidate=30"
    return await ttl_cache("texts", 5, _load_texts)


@api.get("/admin/texts")
async def admin_get_texts(request: Request):
    await _ensure_admin(request)
    return await _load_texts()


@api.put("/admin/texts")
async def admin_update_text(body: SiteTextUpdate, request: Request):
    await _ensure_admin(request)
    await db.site_texts.update_one(
        {"key": body.key},
        {"$set": {"key": body.key, "pt": body.pt, "en": body.en, "br": body.br or "", "updated_at": _now_iso()}},
        upsert=True,
    )
    invalidate("texts")
    if body.key == "app_name":
        brand.set_values(body.pt, body.en, body.br)
    return {"ok": True}

