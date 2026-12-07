"""Admin CRUD for editable email templates."""
import re
from fastapi import Request, HTTPException
from pydantic import BaseModel
from typing import Optional
from core import api, db, _ensure_admin
from email_templates_defs import DEFAULTS, TEMPLATE_KEYS, TEMPLATE_META


async def get_template(key: str, lang: str) -> dict:
    """Return the effective {subject, body} for a template key + language.

    Admin DB overrides take precedence; otherwise the built-in default is used.
    For BR, falls back to the European PT values when the BR field is empty.
    """
    lang = (lang or "pt").lower()
    if lang not in ("en", "br"):
        lang = "pt"
    base = DEFAULTS.get(key, {})
    doc = await db.email_templates.find_one({"key": key}, {"_id": 0}) or {}

    def pick(suffix):
        v = doc.get(f"{lang}_{suffix}")
        if v is None or v == "":
            v = base.get(f"{lang}_{suffix}")
        if (v is None or v == "") and lang != "pt":
            v = doc.get(f"pt_{suffix}") or base.get(f"pt_{suffix}")
        return v or ""

    cc = doc.get("cc") if doc.get("cc") is not None else base.get("cc", "")
    return {"subject": pick("subject").strip(), "body": pick("body"), "cc": (cc or "").strip()}


@api.get("/admin/email-templates")
async def list_email_templates(request: Request):
    await _ensure_admin(request)
    saved = {d["key"]: d async for d in db.email_templates.find({}, {"_id": 0})}
    out = []
    for key in TEMPLATE_KEYS:
        base = DEFAULTS[key]
        cur = saved.get(key, {})
        meta = TEMPLATE_META[key]
        out.append({
            "key": key,
            "label_pt": meta["label_pt"],
            "label_en": meta["label_en"],
            "variables": meta["variables"],
            "pt_subject": cur.get("pt_subject", base["pt_subject"]),
            "pt_body": cur.get("pt_body", base["pt_body"]),
            "en_subject": cur.get("en_subject", base["en_subject"]),
            "en_body": cur.get("en_body", base["en_body"]),
            "br_subject": cur.get("br_subject", ""),
            "br_body": cur.get("br_body", ""),
            "cc": cur.get("cc", base.get("cc", "")),
            "default_pt_subject": base["pt_subject"],
            "default_pt_body": base["pt_body"],
            "default_en_subject": base["en_subject"],
            "default_en_body": base["en_body"],
        })
    return out


class EmailTemplateUpdate(BaseModel):
    key: str
    pt_subject: Optional[str] = None
    pt_body: Optional[str] = None
    en_subject: Optional[str] = None
    en_body: Optional[str] = None
    br_subject: Optional[str] = None
    br_body: Optional[str] = None
    cc: Optional[str] = None


@api.put("/admin/email-templates")
async def update_email_template(body: EmailTemplateUpdate, request: Request):
    await _ensure_admin(request)
    if body.key not in TEMPLATE_KEYS:
        return {"ok": False, "error": "invalid key"}
    if body.cc and not re.fullmatch(r"[^@\s,;]+@[^@\s,;]+\.[^@\s,;]+", body.cc.strip()):
        raise HTTPException(400, "Email CC inválido")
    upd = {k: (v.strip() if k == "cc" else v) for k, v in body.model_dump().items() if k != "key" and v is not None}
    await db.email_templates.update_one(
        {"key": body.key}, {"$set": {"key": body.key, **upd}}, upsert=True
    )
    return {"ok": True}


@api.post("/admin/email-templates/{key}/reset")
async def reset_email_template(key: str, request: Request):
    await _ensure_admin(request)
    if key not in TEMPLATE_KEYS:
        return {"ok": False, "error": "invalid key"}
    text_fields = {f"{lg}_{s}": "" for lg in ("pt", "en", "br") for s in ("subject", "body")}
    await db.email_templates.update_one({"key": key}, {"$unset": text_fields})
    return {"ok": True, "defaults": DEFAULTS[key]}
