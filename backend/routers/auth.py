"""Admin authentication (login/logout)."""
from fastapi import Response, Request, HTTPException
from core import api, db
from auth import verify_password, create_access_token
from models import LoginReq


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


