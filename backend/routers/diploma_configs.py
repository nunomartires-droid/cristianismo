"""Diploma configs per category (admin)."""
from typing import Optional
from fastapi import Request
from pydantic import BaseModel
from core import api, db, _ensure_admin, _now_iso, _clean, DIPLOMA_CATEGORIES, CATEGORY_DEFS


class DiplomaConfigUpdate(BaseModel):
    active: Optional[bool] = None
    template_path: Optional[str] = None
    logo_path: Optional[str] = None
    title_pt: Optional[str] = None
    title_en: Optional[str] = None
    subtitle_pt: Optional[str] = None
    subtitle_en: Optional[str] = None
    footer_pt: Optional[str] = None
    footer_en: Optional[str] = None
    message_pt: Optional[str] = None
    message_en: Optional[str] = None
    text_color: Optional[str] = None


@api.get("/admin/diploma-configs")
async def admin_get_diploma_configs(request: Request):
    await _ensure_admin(request)
    out = []
    for cat in DIPLOMA_CATEGORIES:
        cfg = await db.diploma_configs.find_one({"id": cat}, {"_id": 0}) or {}
        out.append({
            "category": cat,
            "label_pt": CATEGORY_DEFS[cat]["pt"],
            "label_en": CATEGORY_DEFS[cat]["en"],
            "active": cfg.get("active", True),
            "template_path": cfg.get("template_path", ""),
            "logo_path": cfg.get("logo_path", ""),
            "title_pt": cfg.get("title_pt", ""), "title_en": cfg.get("title_en", ""),
            "subtitle_pt": cfg.get("subtitle_pt", ""), "subtitle_en": cfg.get("subtitle_en", ""),
            "footer_pt": cfg.get("footer_pt", ""), "footer_en": cfg.get("footer_en", ""),
            "message_pt": cfg.get("message_pt", ""), "message_en": cfg.get("message_en", ""),
            "text_color": cfg.get("text_color", ""),
        })
    return out


@api.put("/admin/diploma-configs/{category}")
async def admin_put_diploma_config(category: str, body: DiplomaConfigUpdate, request: Request):
    await _ensure_admin(request)
    if category not in DIPLOMA_CATEGORIES:
        raise HTTPException(404, "Categoria inválida")
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    upd["id"] = category
    await db.diploma_configs.update_one({"id": category}, {"$set": upd}, upsert=True)
    return await db.diploma_configs.find_one({"id": category}, {"_id": 0})


