"""Newsletter subscriptions."""
import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import Request, HTTPException
from pydantic import BaseModel
from core import api, db, _ensure_admin


class NewsletterSubscribe(BaseModel):
    email: str
    consent: bool = True
    source: Optional[str] = "footer"


@api.post("/newsletter/subscribe")
async def newsletter_subscribe(body: NewsletterSubscribe):
    email = (body.email or "").strip().lower()
    if "@" not in email or "." not in email:
        raise HTTPException(400, "Email inválido")
    if not body.consent:
        raise HTTPException(400, "É necessário aceitar para subscrever")
    existing = await db.newsletter_subscribers.find_one({"email": email})
    if existing:
        return {"ok": True, "already": True}
    await db.newsletter_subscribers.insert_one({
        "id": str(uuid.uuid4()),
        "email": email,
        "source": body.source or "footer",
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"ok": True, "already": False}


@api.get("/admin/newsletter")
async def admin_newsletter_list(request: Request):
    await _ensure_admin(request)
    items = await db.newsletter_subscribers.find({}, {"_id": 0}).sort("created_at", -1).to_list(5000)
    return items
