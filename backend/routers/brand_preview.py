"""Admin preview of the site name (brand) before saving it."""
from typing import Optional
from fastapi import Request
from pydantic import BaseModel
from core import api, _ensure_admin
import brand as _brand
from email_templates_defs import TEMPLATE_KEYS, TEMPLATE_META
from routers.email_templates import get_template
from routers.settings import get_settings


class BrandPreviewReq(BaseModel):
    pt: Optional[str] = ""
    en: Optional[str] = ""
    br: Optional[str] = ""


_SAMPLE = {"code": "ABC123", "quiz_name": "Concurso 2026", "class_name": "4.º A",
           "teacher_name": "Prof. Ana", "username": "aluno01", "num_students": 24}


@api.post("/admin/brand/preview")
async def admin_brand_preview(body: BrandPreviewReq, request: Request):
    """Return sample email subjects, sender names and diploma titles rendered
    with the proposed name — nothing is saved."""
    await _ensure_admin(request)
    from email_templates_defs import render_subject
    from email_service import _resolve_sender, _parse_from
    from core import db
    names = {
        "pt": _brand._plain(body.pt) or _brand.DEFAULT_PT,
        "en": _brand._plain(body.en) or _brand.DEFAULT_EN,
    }
    names["br"] = _brand._plain(body.br) or names["pt"]
    smtp_cfg = await db.smtp_config.find_one({"id": "smtp"}, {"_id": 0}) or {}
    settings = await get_settings()
    out = {"names": names, "langs": {}}
    for lg in ("pt", "br", "en"):
        name = names[lg]
        subjects = []
        for key in TEMPLATE_KEYS:
            tmpl = await get_template(key, lg)
            subj = render_subject(tmpl.get("subject", ""), _SAMPLE)
            subjects.append({
                "key": key,
                "label": TEMPLATE_META[key]["label_en" if lg == "en" else "label_pt"],
                "subject": _brand.apply(subj, lg, name),
            })
        addr, disp = _parse_from(_resolve_sender(lg, smtp_cfg))
        sender_name = _brand.apply(disp, lg, name) if disp else name
        title_key = "diploma_title_en" if lg == "en" else "diploma_title_pt"
        dtitle = settings.get(title_key) or ("X-MATHS Challenge" if lg == "en" else "NATALMÁTICO")
        out["langs"][lg] = {
            "subjects": subjects,
            "sender": f"{sender_name} <{addr}>" if addr else sender_name,
            "diploma_title": _brand.apply(dtitle, lg, name),
        }
    return out
