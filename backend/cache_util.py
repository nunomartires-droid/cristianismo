"""Tiny in-process TTL cache for public read-only endpoints.

Why: during peak traffic, every page load hits several configuration endpoints
(/settings, /texts, /home-buttons, /home-fixed-buttons, /side-buttons). Each
of those issues one or more Mongo round-trips. With thousands of concurrent
students on event day, this starves the connection pool and inflates p95.

A 5–10 second process-local cache removes that pressure entirely while keeping
admin edits visible within a few seconds. Cache is coherent per worker; that's
fine because the data is non-transactional and the TTL is short.
"""
from __future__ import annotations

import asyncio
import time
from typing import Any, Awaitable, Callable


_STORE: dict[str, tuple[float, Any]] = {}
_LOCKS: dict[str, asyncio.Lock] = {}


async def ttl_cache(key: str, ttl: float, loader: Callable[[], Awaitable[Any]]) -> Any:
    """Return cached value if fresh, otherwise run ``loader`` under a per-key lock
    so concurrent requests don't dog-pile the backend during a cache miss."""
    now = time.monotonic()
    hit = _STORE.get(key)
    if hit and hit[0] > now:
        return hit[1]
    lock = _LOCKS.setdefault(key, asyncio.Lock())
    async with lock:
        # Another coroutine may have populated the cache while we waited.
        hit = _STORE.get(key)
        if hit and hit[0] > time.monotonic():
            return hit[1]
        value = await loader()
        _STORE[key] = (time.monotonic() + ttl, value)
        return value


def invalidate(*keys: str) -> None:
    """Drop one or more cache entries (call from admin mutation endpoints)."""
    for k in keys:
        _STORE.pop(k, None)


def invalidate_prefix(prefix: str) -> None:
    """Drop every entry whose key starts with ``prefix``."""
    for k in list(_STORE.keys()):
        if k.startswith(prefix):
            _STORE.pop(k, None)
