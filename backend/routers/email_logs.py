"""Email logs (audit)."""
from typing import List
from fastapi import Request
from pydantic import BaseModel
from core import api, db, _ensure_admin


@api.get("/admin/email-logs")
async def admin_email_logs(request: Request, limit: int = 200):
    await _ensure_admin(request)
    items = await db.email_logs.find({}, {"_id": 0}).sort("created_at", -1).to_list(min(max(limit, 1), 1000))
    total = await db.email_logs.count_documents({})
    failed = await db.email_logs.count_documents({"ok": False})
    return {"items": items, "total": total, "failed": failed}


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


