"""Teacher / parent accounts: register, login, social (Google/Facebook), me."""
import os
import jwt
import httpx
from typing import Optional
from fastapi import Request, HTTPException
from pydantic import BaseModel
from core import api, db, _gen_id, _now_iso, _ensure_admin, logger
from auth import hash_password, verify_password, create_access_token, get_current_account
from models import AccountRegister, AccountLogin
from routers.settings import get_settings


def _account_public(acc: dict) -> dict:
    return {
        "id": acc["id"],
        "name": acc.get("name", ""),
        "email": acc.get("email", ""),
        "role": acc.get("role", "teacher"),
        "providers": acc.get("providers", []),
        "created_at": acc.get("created_at"),
    }


@api.post("/account/register")
async def account_register(body: AccountRegister):
    email = body.email.strip().lower()
    if not email or "@" not in email:
        raise HTTPException(status_code=400, detail="Email inválido")
    if len(body.password) < 6:
        raise HTTPException(status_code=400, detail="A palavra-passe deve ter pelo menos 6 caracteres")
    if not body.accept_terms:
        raise HTTPException(status_code=400, detail="É necessário aceitar os termos")
    role = body.role if body.role in ("teacher", "parent") else "teacher"
    existing = await db.accounts.find_one({"email": email})
    if existing:
        raise HTTPException(status_code=409, detail="Já existe uma conta com este email")
    acc = {
        "id": _gen_id(),
        "name": body.name.strip(),
        "email": email,
        "password_hash": hash_password(body.password),
        "role": role,
        "providers": ["password"],
        "accept_terms": True,
        "created_at": _now_iso(),
        "last_login_at": _now_iso(),
    }
    await db.accounts.insert_one(acc)
    token = create_access_token(acc["id"], email, role=role)
    return {"token": token, "account": _account_public(acc)}


@api.post("/account/login")
async def account_login(body: AccountLogin):
    email = body.email.strip().lower()
    acc = await db.accounts.find_one({"email": email})
    if not acc or not acc.get("password_hash") or not verify_password(body.password, acc["password_hash"]):
        raise HTTPException(status_code=401, detail="Credenciais inválidas")
    await db.accounts.update_one({"id": acc["id"]}, {"$set": {"last_login_at": _now_iso()}})
    token = create_access_token(acc["id"], email, role=acc.get("role", "teacher"))
    return {"token": token, "account": _account_public(acc)}


class GoogleAuthReq(BaseModel):
    code: str
    role: Optional[str] = None  # only used when creating a brand-new account


async def _upsert_social_account(provider: str, sub: str, email: str, name: str, role_hint: Optional[str]) -> dict:
    """Find an account by provider-sub or email; link the provider; create if new."""
    email = (email or "").strip().lower()
    acc = await db.accounts.find_one({f"{provider}_sub": sub})
    if not acc and email:
        acc = await db.accounts.find_one({"email": email})
    if acc:
        updates = {"last_login_at": _now_iso()}
        providers = set(acc.get("providers", []))
        if provider not in providers:
            providers.add(provider)
            updates["providers"] = list(providers)
        if not acc.get(f"{provider}_sub"):
            updates[f"{provider}_sub"] = sub
        if not acc.get("name") and name:
            updates["name"] = name
        await db.accounts.update_one({"id": acc["id"]}, {"$set": updates})
        acc.update(updates)
        return acc
    role = role_hint if role_hint in ("teacher", "parent") else "teacher"
    acc = {
        "id": _gen_id(),
        "name": name or email.split("@")[0],
        "email": email,
        "password_hash": None,
        "role": role,
        "providers": [provider],
        f"{provider}_sub": sub,
        "accept_terms": True,
        "created_at": _now_iso(),
        "last_login_at": _now_iso(),
    }
    await db.accounts.insert_one(acc)
    return acc


@api.post("/account/google")
async def account_google(body: GoogleAuthReq):
    """Phase 1 social login: exchange the auth-code (popup flow) for an ID token, then link/create the account."""
    client_id = os.environ.get("GOOGLE_CLIENT_ID")
    client_secret = os.environ.get("GOOGLE_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise HTTPException(status_code=503, detail="Login Google não está configurado")
    try:
        async with httpx.AsyncClient(timeout=10) as http:
            token_res = await http.post("https://oauth2.googleapis.com/token", data={
                "code": body.code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": "postmessage",
                "grant_type": "authorization_code",
            })
        if token_res.status_code != 200:
            logger.error("Google token exchange failed: %s", token_res.text)
            raise HTTPException(status_code=401, detail="Falha na autenticação Google")
        id_token = token_res.json().get("id_token")
        if not id_token:
            raise HTTPException(status_code=401, detail="Resposta Google inválida")
        # The id_token came directly from Google's token endpoint over TLS; decode its claims.
        claims = jwt.decode(id_token, options={"verify_signature": False, "verify_aud": False})
        if claims.get("aud") != client_id:
            raise HTTPException(status_code=401, detail="Token Google inválido")
        if not claims.get("email_verified", False):
            raise HTTPException(status_code=401, detail="Email Google não verificado")
        sub = claims["sub"]
        email = claims.get("email", "")
        name = claims.get("name") or claims.get("given_name") or ""
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Google login error: %s", e)
        raise HTTPException(status_code=401, detail="Falha na autenticação Google")

    acc = await _upsert_social_account("google", sub, email, name, body.role)
    token = create_access_token(acc["id"], acc["email"], role=acc.get("role", "teacher"))
    return {"token": token, "account": _account_public(acc)}


class FacebookAuthReq(BaseModel):
    code: str
    redirect_uri: str
    role: Optional[str] = None


@api.post("/account/facebook")
async def account_facebook(body: FacebookAuthReq):
    """Phase 2 social login (Facebook/Instagram via Meta). Server-side code exchange + Graph /me."""
    import hmac, hashlib
    app_id = os.environ.get("FACEBOOK_APP_ID")
    app_secret = os.environ.get("FACEBOOK_APP_SECRET")
    gv = os.environ.get("FACEBOOK_GRAPH_VERSION", "v22.0")
    if not app_id or not app_secret:
        raise HTTPException(status_code=503, detail="Login Facebook não está configurado")
    try:
        async with httpx.AsyncClient(timeout=10) as http:
            tok = await http.get(f"https://graph.facebook.com/{gv}/oauth/access_token", params={
                "client_id": app_id,
                "client_secret": app_secret,
                "redirect_uri": body.redirect_uri,
                "code": body.code,
            })
        if tok.status_code != 200:
            logger.error("FB token exchange failed: %s", tok.text)
            raise HTTPException(status_code=401, detail="Falha na autenticação Facebook")
        access_token = tok.json().get("access_token")
        if not access_token:
            raise HTTPException(status_code=401, detail="Resposta Facebook inválida")
        proof = hmac.new(app_secret.encode(), access_token.encode(), hashlib.sha256).hexdigest()
        async with httpx.AsyncClient(timeout=10) as http:
            me = await http.get(f"https://graph.facebook.com/{gv}/me", params={
                "fields": "id,name,email",
                "access_token": access_token,
                "appsecret_proof": proof,
            })
        if me.status_code != 200:
            logger.error("FB /me failed: %s", me.text)
            raise HTTPException(status_code=401, detail="Falha ao obter perfil Facebook")
        prof = me.json()
        sub = prof.get("id")
        name = prof.get("name") or ""
        email = (prof.get("email") or "").strip().lower()
        if email.endswith("@facebook.com"):
            email = ""
        if not sub:
            raise HTTPException(status_code=401, detail="Perfil Facebook inválido")
        if not email:
            raise HTTPException(status_code=400, detail="A sua conta Facebook não partilhou um email. Use email/palavra-passe ou Google.")
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Facebook login error: %s", e)
        raise HTTPException(status_code=401, detail="Falha na autenticação Facebook")

    acc = await _upsert_social_account("facebook", sub, email, name, body.role)
    token = create_access_token(acc["id"], acc["email"], role=acc.get("role", "teacher"))
    return {"token": token, "account": _account_public(acc)}


@api.get("/account/me")
async def account_me(request: Request):
    current = await get_current_account(request)
    acc = await db.accounts.find_one({"id": current["id"]})
    if not acc:
        raise HTTPException(status_code=404, detail="Conta não encontrada")
    return _account_public(acc)


@api.get("/account/enrollments")
async def account_enrollments(request: Request):
    """Classes enrolled by the logged-in teacher/parent (matched by email) + diploma readiness."""
    current = await get_current_account(request)
    email = (current.get("email") or "").strip().lower()
    enrs = await db.enrollments.find({"teacher_email": email}, {"_id": 0}).sort("created_at", -1).to_list(500)
    items = [{
        "id": e.get("id"),
        "code": e.get("code", ""),
        "class_name": e.get("class_name", ""),
        "school": e.get("school", ""),
        "quiz_name_pt": e.get("quiz_name_pt", ""),
        "quiz_name_en": e.get("quiz_name_en", ""),
        "num_students": e.get("num_students", 0),
        "payment_confirmed": bool(e.get("payment_confirmed")),
        "credentials_sent": bool(e.get("credentials_sent")),
        "created_at": e.get("created_at"),
    } for e in enrs]
    # Diploma readiness for this teacher
    settings_doc = await get_settings()
    from routers.diplomas_v2 import diplomas_enabled
    diplomas_available = await diplomas_enabled()
    creds = await db.credentials.find({"email": email}, {"_id": 0, "username": 1}).to_list(5000)
    usernames = list({c.get("username") for c in creds if c.get("username")})
    diploma_count = await db.participations.count_documents(
        {"username": {"$in": usernames}, "timed_out": {"$ne": True}}
    ) if usernames else 0
    return {
        "enrollments": items,
        "diplomas_available": diplomas_available,
        "diploma_count": diploma_count,
    }


@api.get("/auth/me")
async def me(request: Request):
    user = await _ensure_admin(request)
    return user


