"""Resolver + storage for payment-gateway credentials.

Design goals:
- Secrets live in **either** `backend/.env` (bootstrap) **or** a dedicated Mongo
  collection `payment_credentials` with id="main" (admin-managed).
- Admin PUT overwrites the Mongo value; the resolver prefers DB when present
  and falls back to ENV. GETs never return the raw value — only a mask + source.
- Secrets never leave the backend verbatim; UI gets `{configured, source, last4}`.

Fields handled (names used in db/UI):
  STRIPE: stripe_enabled (bool), stripe_mode ("test"/"live"),
          stripe_api_key, stripe_publishable_key, stripe_webhook_secret
  PAYPAL: paypal_enabled, paypal_mode ("sandbox"/"live"),
          paypal_client_id, paypal_secret
  IFTHENPAY: ifthenpay_enabled, ifthenpay_mbway_key, ifthenpay_mb_key,
             ifthenpay_pix_key, ifthenpay_antiphishing_key,
             ifthenpay_backoffice_key
"""
import os
from typing import Optional
from core import db

SECRET_FIELDS = {
    "stripe_api_key": "STRIPE_API_KEY",
    "stripe_publishable_key": "STRIPE_PUBLISHABLE_KEY",
    "stripe_webhook_secret": "STRIPE_WEBHOOK_SECRET",
    "paypal_client_id": "PAYPAL_CLIENT_ID",
    "paypal_secret": "PAYPAL_SECRET",
    "ifthenpay_mbway_key": "IFTHENPAY_MBWAY_KEY",
    "ifthenpay_mb_key": "IFTHENPAY_MB_KEY",
    "ifthenpay_pix_key": "IFTHENPAY_PIX_KEY",
    "ifthenpay_antiphishing_key": "IFTHENPAY_ANTIPHISHING_KEY",
    "ifthenpay_backoffice_key": "IFTHENPAY_BACKOFFICE_KEY",
}
FLAG_FIELDS = {
    "stripe_enabled": True, "paypal_enabled": True, "ifthenpay_enabled": True,
    "stripe_mode": "live",   # test | live
    "paypal_mode": "live",   # sandbox | live
}


async def _doc() -> dict:
    """Fetch (and briefly cache) the payment-credentials settings document.

    Hot checkout paths call ``pc()`` and ``flag()`` several times per request;
    without a cache that burns one Mongo roundtrip per call. A 5-second TTL
    is short enough to pick up admin edits almost immediately while cutting
    DB calls to one every few seconds under load.
    """
    import time as _t
    now = _t.time()
    doc = _doc_cache.get("doc")
    exp = _doc_cache.get("exp", 0)
    if doc is not None and now < exp:
        return doc
    fresh = await db.payment_credentials.find_one({"id": "main"}, {"_id": 0}) or {}
    _doc_cache["doc"] = fresh
    _doc_cache["exp"] = now + 5
    return fresh


_doc_cache: dict = {}


def _invalidate_cache() -> None:
    _doc_cache.pop("doc", None)
    _doc_cache.pop("exp", None)


async def pc(name: str) -> str:
    """Resolve a credential: DB value wins, falls back to the env var."""
    doc = await _doc()
    v = (doc.get(name) or "").strip()
    if v:
        return v
    envkey = SECRET_FIELDS.get(name) or name.upper()
    return os.environ.get(envkey, "")


async def flag(name: str, default=None):
    doc = await _doc()
    if name in doc:
        return doc[name]
    envkey = name.upper()
    if envkey in os.environ:
        return os.environ[envkey]
    return default if default is not None else FLAG_FIELDS.get(name)


async def set_credential(name: str, value: str) -> None:
    await db.payment_credentials.update_one(
        {"id": "main"},
        {"$set": {name: (value or "").strip()}},
        upsert=True,
    )
    _invalidate_cache()


async def set_flag(name: str, value) -> None:
    await db.payment_credentials.update_one(
        {"id": "main"}, {"$set": {name: value}}, upsert=True,
    )
    _invalidate_cache()


def _mask(v: str) -> str:
    if not v:
        return ""
    tail = v[-4:]
    return "•" * max(8, min(14, len(v) - 4)) + tail


async def admin_view() -> dict:
    """Build the masked payload the admin UI consumes."""
    doc = await _doc()
    out = {}
    for name, envkey in SECRET_FIELDS.items():
        db_val = (doc.get(name) or "").strip()
        env_val = os.environ.get(envkey, "").strip()
        used = db_val or env_val
        out[name] = {
            "configured": bool(used),
            "source": "db" if db_val else ("env" if env_val else "none"),
            "mask": _mask(used),
        }
    for name, default in FLAG_FIELDS.items():
        envkey = name.upper()
        if name in doc:
            val, source = doc[name], "db"
        elif envkey in os.environ:
            val, source = os.environ[envkey], "env"
        else:
            val, source = default, "default"
        out[name] = {"value": val, "source": source}
    return out
