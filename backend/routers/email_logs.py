"""Email logs (audit)."""
from typing import List
from fastapi import Request, HTTPException
from pydantic import BaseModel
from core import api, db, _ensure_admin, _send_email


@api.get("/admin/email-logs")
async def admin_email_logs(request: Request, limit: int = 200):
    await _ensure_admin(request)
    items = await db.email_logs.find(
        {}, {"_id": 0, "body_html": 0, "body_text": 0}
    ).sort("created_at", -1).to_list(min(max(limit, 1), 1000))
    total = await db.email_logs.count_documents({})
    failed = await db.email_logs.count_documents({"ok": False})
    return {"items": items, "total": total, "failed": failed}


@api.post("/admin/email-logs/{log_id}/resend")
async def admin_email_log_resend(log_id: str, request: Request):
    await _ensure_admin(request)
    log = await db.email_logs.find_one({"id": log_id}, {"_id": 0})
    if not log:
        raise HTTPException(404, "Registo não encontrado")
    if not log.get("body_html") and not log.get("body_text"):
        raise HTTPException(400, "Este registo é antigo e não guardou o conteúdo do email, por isso não pode ser reenviado.")
    ok = await _send_email(
        to=log.get("to", ""),
        subject=log.get("subject", ""),
        body_html=log.get("body_html", ""),
        body_text=log.get("body_text", ""),
        lang=log.get("lang", "pt"),
        cc=log.get("cc", ""),
        context=(log.get("context") or "") + " (reenvio)",
    )
    return {"ok": bool(ok)}


class EmailLogDelete(BaseModel):
    ids: List[str]


@api.post("/admin/email-logs/delete")
async def admin_email_logs_delete(body: EmailLogDelete, request: Request):
    await _ensure_admin(request)
    if not body.ids:
        return {"deleted": 0}
    r = await db.email_logs.delete_many({"id": {"$in": body.ids}})
    return {"deleted": r.deleted_count}


@api.delete("/admin/email-logs/{log_id}")
async def admin_email_log_delete_one(log_id: str, request: Request):
    await _ensure_admin(request)
    r = await db.email_logs.delete_one({"id": log_id})
    return {"deleted": r.deleted_count}


