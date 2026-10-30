"""Lightweight per-process in-memory rate limiter.

Protects abuse-prone endpoints (login, submit) from a single IP hammering the
server during peak load. Each worker keeps its own counters, so the real limit
is per-worker × workers — perfectly fine as a safety net against bots.

Usage:
    from rate_limit import rate_limit
    await rate_limit(request, key="play-submit", limit=120, window=60)
"""
from collections import deque
from fastapi import HTTPException, Request
import time
from typing import Dict, Deque, Tuple

_buckets: Dict[Tuple[str, str], Deque[float]] = {}


def _client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def rate_limit(request: Request, *, key: str, limit: int, window: int) -> None:
    """Allow at most `limit` requests per IP for `key` within `window` seconds.
    Raises 429 when exceeded."""
    ip = _client_ip(request)
    now = time.monotonic()
    bucket_key = (ip, key)
    q = _buckets.get(bucket_key)
    if q is None:
        q = deque()
        _buckets[bucket_key] = q
    cutoff = now - window
    while q and q[0] < cutoff:
        q.popleft()
    if len(q) >= limit:
        retry_after = max(1, int(window - (now - q[0])))
        raise HTTPException(
            status_code=429,
            detail="Demasiados pedidos. Tenta novamente dentro de alguns segundos.",
            headers={"Retry-After": str(retry_after)},
        )
    q.append(now)
    # Opportunistic cleanup to keep memory bounded under long-running workers.
    if len(_buckets) > 10000:
        dead = [k for k, dq in _buckets.items() if not dq or dq[-1] < cutoff]
        for k in dead[:5000]:
            _buckets.pop(k, None)
