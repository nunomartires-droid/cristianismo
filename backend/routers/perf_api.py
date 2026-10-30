"""Admin performance endpoint: live CPU/memory, request throughput, latency p50/95/99
and recent sustained-overload alerts. Backed by in-process state in `perf.py`."""
from fastapi import Request
from core import api, _ensure_admin, client
from perf import snapshot, recent_alerts, ALERT_CPU_PCT, ALERT_P95_MS


@api.get("/admin/perf")
async def admin_perf(request: Request):
    await _ensure_admin(request)
    snap = snapshot()
    # Best-effort Mongo pool stats (Motor exposes topology counts).
    pool = {}
    try:
        srv = client.delegate._topology.description.server_descriptions()
        pool["servers"] = len(srv)
    except Exception:
        pass
    try:
        # Each pool keeps a counter of in-use sockets.
        pools = []
        for s in client.delegate._topology._servers.values():
            p = getattr(s, "pool", None)
            if p is not None:
                pools.append({
                    "active": getattr(p, "active_sockets", 0) if not callable(getattr(p, "active_sockets", 0)) else p.active_sockets(),
                    "total": getattr(p, "size", 0) if not callable(getattr(p, "size", 0)) else p.size(),
                })
        if pools:
            pool["connections"] = pools
    except Exception:
        pass
    snap["mongo_pool"] = pool
    # Resolve current recipients so the UI can show them even in read-only.
    try:
        from perf import _alert_recipients
        recipients = await _alert_recipients()
    except Exception:
        recipients = []
    snap["alerts"] = {
        "cpu_threshold_pct": ALERT_CPU_PCT,
        "p95_threshold_ms": ALERT_P95_MS,
        "recipients": recipients,
        "recent": await recent_alerts(10),
    }
    return snap
