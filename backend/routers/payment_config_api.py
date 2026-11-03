"""Admin endpoints to view/replace payment-gateway credentials safely.
GET  /admin/payment-config → masked snapshot (never raw)
PUT  /admin/payment-config → store/replace a single secret or flag
POST /admin/payment-config/test → smoke-test a provider connection
"""
import httpx
from fastapi import Request, HTTPException
from pydantic import BaseModel
from core import api, _ensure_admin
import payment_config as PC


class SetField(BaseModel):
    name: str
    value: object  # string or bool


@api.get("/admin/payment-config")
async def admin_payment_config(request: Request):
    await _ensure_admin(request)
    return await PC.admin_view()


@api.put("/admin/payment-config")
async def admin_payment_config_set(body: SetField, request: Request):
    await _ensure_admin(request)
    name = body.name
    if name in PC.SECRET_FIELDS:
        await PC.set_credential(name, str(body.value or ""))
    elif name in PC.FLAG_FIELDS:
        v = body.value
        if name.endswith("_enabled"):
            # Robust bool coercion: strings "false"/"0"/"off"/"" => False.
            if isinstance(v, str):
                v = v.strip().lower() not in ("", "false", "0", "off", "no")
            else:
                v = bool(v)
        elif name == "stripe_mode" and v not in ("test", "live"):
            raise HTTPException(400, "stripe_mode deve ser 'test' ou 'live'")
        elif name == "paypal_mode" and v not in ("sandbox", "live"):
            raise HTTPException(400, "paypal_mode deve ser 'sandbox' ou 'live'")
        await PC.set_flag(name, v)
    else:
        raise HTTPException(400, f"Campo desconhecido: {name}")
    return {"ok": True}


@api.post("/admin/payment-config/test")
async def admin_payment_config_test(request: Request):
    """Smoke test each provider; returns per-provider ok/error without leaking keys."""
    await _ensure_admin(request)
    body = {}
    try:
        body = await request.json()
    except Exception:
        pass
    provider = (body or {}).get("provider", "")
    if provider and provider not in ("stripe", "paypal", "ifthenpay"):
        raise HTTPException(400, f"Provider desconhecido: {provider}")
    out = {}

    if provider in ("stripe", ""):
        try:
            key = await PC.pc("stripe_api_key")
            if not key:
                raise RuntimeError("Sem chave")
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.get("https://api.stripe.com/v1/account", auth=(key, ""))
            out["stripe"] = {"ok": r.status_code == 200,
                             "mode": "live" if key.startswith("sk_live_") else "test",
                             "error": "" if r.status_code == 200 else f"HTTP {r.status_code}"}
        except Exception as e:
            out["stripe"] = {"ok": False, "error": str(e)[:160]}

    if provider in ("paypal", ""):
        try:
            cid = await PC.pc("paypal_client_id")
            sec = await PC.pc("paypal_secret")
            mode = await PC.flag("paypal_mode")
            if not (cid and sec):
                raise RuntimeError("Faltam credenciais")
            base = "https://api-m.paypal.com" if mode == "live" else "https://api-m.sandbox.paypal.com"
            async with httpx.AsyncClient(timeout=15) as client:
                r = await client.post(f"{base}/v1/oauth2/token", auth=(cid, sec),
                                      data={"grant_type": "client_credentials"})
            out["paypal"] = {"ok": r.status_code == 200, "mode": mode,
                             "error": "" if r.status_code == 200 else f"HTTP {r.status_code}"}
        except Exception as e:
            out["paypal"] = {"ok": False, "error": str(e)[:160]}

    if provider in ("ifthenpay", ""):
        try:
            bo = await PC.pc("ifthenpay_backoffice_key")
            if not bo:
                raise RuntimeError("Sem Backoffice Key")
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.post("https://api.ifthenpay.com/v2/payments/read",
                                      json={"boKey": bo, "orderId": "__ping__"})
            text = (r.text or "")[:200].lower()
            # ifthenpay replies 200 even for auth errors; detect them in body.
            looks_auth_err = any(w in text for w in ("invalid", "unauthorized", "forbidden",
                                                     "chave", "key invalid", "key não"))
            ok = r.status_code < 500 and not looks_auth_err
            out["ifthenpay"] = {"ok": ok,
                                "error": "" if ok else (f"HTTP {r.status_code}: {text[:120]}"
                                                        if not looks_auth_err else "Chave inválida")}
        except Exception as e:
            out["ifthenpay"] = {"ok": False, "error": str(e)[:160]}

    return out
