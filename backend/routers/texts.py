"""Site i18n texts (PT/EN)."""
from fastapi import Request
from core import api, db, _ensure_admin, _now_iso
from models import SiteTextUpdate


@api.get("/texts")
async def get_texts():
    items = await db.site_texts.find({}, {"_id": 0}).to_list(500)
    out = {}
    for d in items:
        out[d["key"]] = {"pt": d.get("pt", ""), "en": d.get("en", ""), "br": d.get("br", "")}
    return out


@api.get("/admin/texts")
async def admin_get_texts(request: Request):
    await _ensure_admin(request)
    return await get_texts()


@api.put("/admin/texts")
async def admin_update_text(body: SiteTextUpdate, request: Request):
    await _ensure_admin(request)
    await db.site_texts.update_one(
        {"key": body.key},
        {"$set": {"key": body.key, "pt": body.pt, "en": body.en, "br": body.br or "", "updated_at": _now_iso()}},
        upsert=True,
    )
    return {"ok": True}

