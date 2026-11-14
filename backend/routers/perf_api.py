"""Admin performance endpoint: live CPU/memory, request throughput, latency p50/95/99
and recent sustained-overload alerts. Backed by in-process state in `perf.py`."""
from fastapi import Request
from core import api, _ensure_admin, client, db
from perf import snapshot, recent_alerts, recent_slow, ALERT_CPU_PCT, ALERT_P95_MS, _thresholds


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
    cpu_th, p95_th, hold = await _thresholds()
    try:
        s = await db.settings.find_one({"id": "global"}, {"_id": 0, "alert_mem_pct": 1}) or {}
        mem_th = float(s.get("alert_mem_pct") or 92.0)
    except Exception:
        mem_th = 92.0
    snap["alerts"] = {
        "cpu_threshold_pct": cpu_th,
        "p95_threshold_ms": p95_th,
        "mem_threshold_pct": mem_th,
        "hold_sec": hold,
        "recipients": recipients,
        "recent": await recent_alerts(10),
    }
    snap["slow_requests"] = recent_slow(50)
    return snap


@api.put("/admin/perf/thresholds")
async def admin_perf_thresholds(request: Request):
    """Admin-tunable overload thresholds. Stored in db.settings and read by
    perf.alerts_loop() + admin UI on next tick."""
    await _ensure_admin(request)
    body = await request.json()
    allowed = {"alert_cpu_pct", "alert_p95_ms", "alert_mem_pct", "alert_hold_sec"}
    patch = {}
    for k in allowed:
        if k not in body:
            continue
        try:
            patch[k] = float(body[k]) if k != "alert_hold_sec" else int(body[k])
        except (TypeError, ValueError):
            continue
    if not patch:
        return {"ok": True, "updated": 0}
    await db.settings.update_one({"id": "global"}, {"$set": patch}, upsert=True)
    return {"ok": True, "updated": len(patch), "values": patch}
