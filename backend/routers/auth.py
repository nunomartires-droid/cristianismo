"""Admin authentication (login/logout) + admin's own access (email/password)."""
import re
from typing import Optional
from fastapi import Response, HTTPException, Request
from pydantic import BaseModel
from core import api, db, _ensure_admin, _now_iso
from auth import verify_password, create_access_token, hash_password
from models import LoginReq

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AdminAccessUpdate(BaseModel):
    current_password: str
    new_email: Optional[str] = None
    new_password: Optional[str] = None


@api.post("/auth/login")
async def login(body: LoginReq, response: Response):
    email = body.email.strip().lower()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Credenciais inválidas")
    token = create_access_token(user["id"], email)
    response.set_cookie(
        key="access_token", value=token, httponly=True,
        secure=False, samesite="lax", max_age=43200, path="/",
    )
    return {"id": user["id"], "email": email, "token": token}


@api.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie("access_token", path="/")
    return {"ok": True}




@api.get("/admin/access")
async def admin_get_access(request: Request):
    adm = await _ensure_admin(request)
    user = await db.users.find_one({"id": adm["id"]}, {"_id": 0, "password_hash": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Conta não encontrada")
    return {"email": user.get("email"), "managed_in_app": bool(user.get("credentials_managed_in_app")),
            "updated_at": user.get("credentials_updated_at")}


@api.put("/admin/access")
async def admin_update_access(body: AdminAccessUpdate, request: Request, response: Response):
    """Let the logged-in admin change their own login email and/or password.
    Once changed here, the startup seed stops resetting the admin from env vars."""
    adm = await _ensure_admin(request)
    user = await db.users.find_one({"id": adm["id"]})
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=404, detail="Conta não encontrada")
    if not verify_password(body.current_password or "", user["password_hash"]):
        raise HTTPException(status_code=400, detail="A palavra-passe atual está errada")
    upd = {}
    new_email = (body.new_email or "").strip().lower()
    if new_email and new_email != user["email"]:
        if not _EMAIL_RE.match(new_email):
            raise HTTPException(status_code=400, detail="Email inválido")
        if await db.users.find_one({"email": new_email, "id": {"$ne": user["id"]}}):
            raise HTTPException(status_code=400, detail="Esse email já está a ser usado")
        upd["email"] = new_email
    if body.new_password:
        pw = body.new_password
        if len(pw) < 8 or not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
            raise HTTPException(status_code=400, detail="A nova palavra-passe precisa de pelo menos 8 caracteres, com letras e números")
        upd["password_hash"] = hash_password(pw)
    if not upd:
        raise HTTPException(status_code=400, detail="Nada para alterar")
    upd["credentials_managed_in_app"] = True
    upd["credentials_updated_at"] = _now_iso()
    await db.users.update_one({"id": user["id"]}, {"$set": upd})
    email = upd.get("email", user["email"])
    token = create_access_token(user["id"], email)
    response.set_cookie(key="access_token", value=token, httponly=True,
                        secure=False, samesite="lax", max_age=43200, path="/")
    return {"ok": True, "email": email, "token": token}
