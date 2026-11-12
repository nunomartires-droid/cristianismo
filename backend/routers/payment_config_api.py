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
    validate: bool = True  # when True (default), validate credentials with a real API ping before saving


async def _validate_ifthenpay_backoffice(key: str) -> tuple[bool, str]:
    """Ping the Ifthenpay API with the provided Backoffice Key.
    Returns (is_valid, error_message). An unknown order_id is expected and
    treated as a success signal — it proves the key is accepted by the API."""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post("https://api.ifthenpay.com/v2/payments/read",
                                  json={"boKey": key, "orderId": "__ping_validate__"})
    except httpx.TimeoutException:
        return False, "Tempo esgotado ao contactar a Ifthenpay — tenta novamente."
    except Exception as e:
        return False, f"Não foi possível contactar a Ifthenpay: {str(e)[:120]}"
    text = (r.text or "")[:400].lower()
    if r.status_code >= 500:
        return False, f"Ifthenpay devolveu erro {r.status_code} — tenta novamente mais tarde."
    # Ifthenpay replies 200 for valid keys / unknown orderId, and 401/403 for
    # bad auth. Many endpoints also return 200 with an auth-error body, so we
    # sniff both signals to be safe.
    if r.status_code in (401, 403):
        return False, "Backoffice Key inválida — rejeitada pela Ifthenpay."
    if any(w in text for w in (
        "invalid", "unauthorized", "not authorized", "forbidden",
        "chave", "key invalid", "key não", "key not",
    )):
        return False, "Backoffice Key inválida — rejeitada pela Ifthenpay."
    return True, ""


_IFTHENPAY_GUID_KEYS = {
    "ifthenpay_mbway_key", "ifthenpay_mb_key", "ifthenpay_pix_key",
    "ifthenpay_antiphishing_key",
}


def _looks_like_ifthenpay_key(value: str) -> bool:
    """Sanity check for MBWAY/MB/PIX/antiphishing keys. Ifthenpay keys are
    short alphanumeric tokens (typically GUID-style like AAA-999-9999 or raw
    hex). We require at least 6 characters with only safe token chars."""
    v = (value or "").strip()
    if len(v) < 6:
        return False
    import re
    return bool(re.fullmatch(r"[A-Za-z0-9\-_.]{6,64}", v))


@api.get("/admin/payment-config")
async def admin_payment_config(request: Request):
    await _ensure_admin(request)
    return await PC.admin_view()


@api.put("/admin/payment-config")
async def admin_payment_config_set(body: SetField, request: Request):
    await _ensure_admin(request)
    name = body.name
    if name in PC.SECRET_FIELDS:
        value = str(body.value or "").strip()
        # Clearing a key is always accepted (admin may want to disable a provider).
        if value and body.validate:
            if name == "ifthenpay_backoffice_key":
                ok, err = await _validate_ifthenpay_backoffice(value)
                if not ok:
                    raise HTTPException(400, err)
            elif name in _IFTHENPAY_GUID_KEYS:
                if not _looks_like_ifthenpay_key(value):
                    raise HTTPException(400, "Formato inválido para esta chave Ifthenpay.")
        await PC.set_credential(name, value)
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
