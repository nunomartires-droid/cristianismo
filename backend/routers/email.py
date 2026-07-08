"""Sending competition credentials by email (single + bulk)."""
import os
from typing import Optional
from fastapi import Request, HTTPException
from core import api, db, _ensure_admin, _send_email
from email_service import credential_email_html
from routers.email_templates import get_template
from models import SendCredentialReq


@api.post("/admin/send-credential")
async def admin_send_credential(body: SendCredentialReq, request: Request):
    await _ensure_admin(request)
    cred = await db.credentials.find_one({"id": body.credential_id})
    if not cred:
        raise HTTPException(404, "Credential not found")
    quiz = await db.quizzes.find_one({"id": cred["quiz_id"]})
    quiz_name = (quiz.get("name_en") if body.lang == "en" else (quiz.get("name_br") or quiz.get("name_pt"))) if quiz else ""
    site_url = body.site_url or os.environ.get("SITE_URL", "")
    tmpl = await get_template("credential_single", body.lang)
    subject, html, text = credential_email_html(body.lang, cred["username"], cred["password"], quiz_name, site_url, tmpl=tmpl)
    ok = await _send_email(body.email, subject, html, text, lang=body.lang, context="credential_single")
    if ok:
        await db.credentials.update_one({"id": body.credential_id}, {"$set": {"email": body.email}})
    return {"ok": ok}


@api.post("/admin/quizzes/{quiz_id}/send-credentials-bulk")
async def admin_send_credentials_bulk(quiz_id: str, request: Request, lang: str = "pt", site_url: Optional[str] = None):
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    quiz_name = quiz.get("name_en") if lang == "en" else (quiz.get("name_br") or quiz.get("name_pt"))
    target_url = site_url or os.environ.get("SITE_URL", "")
    tmpl = await get_template("credential_single", lang)
    sent, failed, skipped = 0, 0, 0
    cursor = db.credentials.find({"quiz_id": quiz_id}, {"_id": 0}).limit(2000)
    async for c in cursor:
        if not c.get("email"):
            skipped += 1
            continue
        subject, html, text = credential_email_html(lang, c["username"], c["password"], quiz_name, target_url, tmpl=tmpl)
        ok = await _send_email(c["email"], subject, html, text, lang=lang, context="credential_bulk")
        if ok:
            sent += 1
        else:
            failed += 1
    return {"sent": sent, "failed": failed, "skipped_no_email": skipped}


