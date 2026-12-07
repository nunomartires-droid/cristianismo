"""Admin-managed SMTP credentials + test email."""
import os
from typing import Optional
from fastapi import Request
from pydantic import BaseModel
from core import api, db, _ensure_admin, _gen_id, _now_iso
from email_service import send_email


class SmtpConfigUpdate(BaseModel):
    provider: Optional[str] = None
    sendgrid_api_key: Optional[str] = None
    sendgrid_region: Optional[str] = None
    host: Optional[str] = None
    port: Optional[int] = None
    use_ssl: Optional[bool] = None
    pt_user: Optional[str] = None
    pt_pass: Optional[str] = None
    pt_from: Optional[str] = None
    en_user: Optional[str] = None
    en_pass: Optional[str] = None
    en_from: Optional[str] = None
    footer_pt: Optional[str] = None
    footer_br: Optional[str] = None
    footer_en: Optional[str] = None


class SmtpTestReq(BaseModel):
    to: str
    lang: str = "pt"


@api.get("/admin/smtp-config")
async def admin_get_smtp_config(request: Request):
    await _ensure_admin(request)
    cfg = await db.smtp_config.find_one({"id": "smtp"}, {"_id": 0}) or {}
    # Never expose stored passwords; only report whether they are set.
    return {
        "provider": cfg.get("provider") or os.environ.get("EMAIL_PROVIDER", "smtp"),
        "sendgrid_key_set": bool(cfg.get("sendgrid_api_key") or os.environ.get("SENDGRID_API_KEY")),
        "sendgrid_region": cfg.get("sendgrid_region") or os.environ.get("SENDGRID_REGION", "global"),
        "host": cfg.get("host", "") or os.environ.get("SMTP_HOST", ""),
        "port": cfg.get("port") or int(os.environ.get("SMTP_PORT", "465") or 465),
        "use_ssl": cfg.get("use_ssl", True),
        "pt_user": cfg.get("pt_user", "") or os.environ.get("SMTP_PT_USER", ""),
        "pt_from": cfg.get("pt_from", "") or os.environ.get("SMTP_PT_FROM", ""),
        "en_user": cfg.get("en_user", "") or os.environ.get("SMTP_EN_USER", ""),
        "en_from": cfg.get("en_from", "") or os.environ.get("SMTP_EN_FROM", ""),
        "pt_pass_set": bool(cfg.get("pt_pass") or os.environ.get("SMTP_PT_PASS")),
        "en_pass_set": bool(cfg.get("en_pass") or os.environ.get("SMTP_EN_PASS")),
        "footer_pt": cfg.get("footer_pt", ""),
        "footer_br": cfg.get("footer_br", ""),
        "footer_en": cfg.get("footer_en", ""),
        "using_db_config": bool(cfg),
    }


@api.put("/admin/smtp-config")
async def admin_put_smtp_config(body: SmtpConfigUpdate, request: Request):
    await _ensure_admin(request)
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    # Keep existing secrets when the field is left blank.
    for pw in ("pt_pass", "en_pass", "sendgrid_api_key"):
        if pw in upd and upd[pw] == "":
            upd.pop(pw)
    upd["id"] = "smtp"
    await db.smtp_config.update_one({"id": "smtp"}, {"$set": upd}, upsert=True)
    return await admin_get_smtp_config(request)


@api.post("/admin/smtp-config/test")
async def admin_test_smtp(body: SmtpTestReq, request: Request):
    await _ensure_admin(request)
    smtp_cfg = await db.smtp_config.find_one({"id": "smtp"}, {"_id": 0}) or {}
    subject = "Teste SMTP — NATALMÁTICO" if body.lang != "en" else "SMTP test — X-MATHS Challenge"
    html = ("<div style='font-family:Arial,sans-serif'><h2 style='color:#FF6B6B'>NATALMÁTICO</h2>"
            "<p>Este é um email de teste. Se o recebeu, a configuração SMTP está a funcionar! 🎉</p></div>")
    import brand as _brand
    subject, html = _brand.apply(subject, body.lang), _brand.apply(html, body.lang)
    ok, error = send_email(body.to, subject, html, "Teste de configuração SMTP.", lang=body.lang, config=smtp_cfg)
    try:
        await db.email_logs.insert_one({
            "id": _gen_id(), "to": body.to, "cc": "", "subject": subject,
            "lang": body.lang, "context": "smtp_test", "ok": bool(ok),
            "error": error or "", "created_at": _now_iso(),
        })
    except Exception:
        pass
    return {"ok": bool(ok), "error": error or ""}


