"""Health check + admin metrics (root endpoint)."""
from datetime import datetime, timezone, timedelta
from fastapi import Request
from core import api, db, _ensure_admin
from routers.diplomas import _quiz_avg_seconds


@api.get("/")
async def root():
    return {"name": "NATALMATICO API", "ok": True}


@api.get("/admin/metrics")
async def admin_metrics(request: Request):
    """Live health & metrics dashboard data (admin-only)."""
    await _ensure_admin(request)
    import time as _time

    # DB ping latency
    db_ok = True
    t0 = _time.perf_counter()
    try:
        await db.command("ping")
    except Exception:
        db_ok = False
    ping_ms = round((_time.perf_counter() - t0) * 1000, 1)

    now = datetime.now(timezone.utc)
    iso_1h = (now - timedelta(hours=1)).isoformat()
    iso_24h = (now - timedelta(hours=24)).isoformat()
    iso_5m = (now - timedelta(minutes=5)).isoformat()
    iso_1m = (now - timedelta(minutes=1)).isoformat()

    totals = {
        "participations": await db.participations.count_documents({}),
        "credentials": await db.credentials.count_documents({}),
        "enrollments": await db.enrollments.count_documents({}),
        "quizzes": await db.quizzes.count_documents({}),
    }
    activity = {
        "last_1m": await db.participations.count_documents({"submitted_at": {"$gte": iso_1m}}),
        "last_5m": await db.participations.count_documents({"submitted_at": {"$gte": iso_5m}}),
        "last_1h": await db.participations.count_documents({"submitted_at": {"$gte": iso_1h}}),
        "last_24h": await db.participations.count_documents({"submitted_at": {"$gte": iso_24h}}),
    }

    # Hourly submission histogram for the last 24h (always 24 buckets, zero-filled)
    hour_now = now.replace(minute=0, second=0, microsecond=0)
    pipeline = [
        {"$match": {"submitted_at": {"$gte": iso_24h}}},
        {"$addFields": {"_dt": {"$toDate": "$submitted_at"}}},
        {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%dT%H", "date": "$_dt"}}, "count": {"$sum": 1}}},
    ]
    raw = {}
    try:
        async for row in db.participations.aggregate(pipeline):
            raw[row["_id"]] = row["count"]
    except Exception:
        raw = {}
    timeline = []
    for i in range(24):
        bucket = hour_now - timedelta(hours=23 - i)
        key = bucket.strftime("%Y-%m-%dT%H")
        timeline.append({"hour": bucket.strftime("%H:00"), "count": raw.get(key, 0)})

    quizzes = await db.quizzes.find(
        {}, {"_id": 0, "id": 1, "name_pt": 1, "name_en": 1, "type": 1, "active": 1}
    ).sort("order", 1).to_list(500)
    per_quiz = []
    for q in quizzes:
        qid = q["id"]
        total = await db.participations.count_documents({"quiz_id": qid})
        completed = await db.participations.count_documents({"quiz_id": qid, "timed_out": {"$ne": True}})
        timed_out = await db.participations.count_documents({"quiz_id": qid, "timed_out": True})
        creds = await db.credentials.count_documents({"quiz_id": qid})
        avg = await _quiz_avg_seconds(qid)
        per_quiz.append({
            "quiz_id": qid,
            "name_pt": q.get("name_pt", ""),
            "name_en": q.get("name_en", ""),
            "type": q.get("type", ""),
            "active": bool(q.get("active")),
            "credentials": creds,
            "participations": total,
            "completed": completed,
            "timed_out": timed_out,
            "avg_seconds": avg,
        })

    return {
        "ok": db_ok,
        "server_time": now.isoformat(),
        "db": {"ok": db_ok, "ping_ms": ping_ms},
        "totals": totals,
        "activity": activity,
        "timeline": timeline,
        "per_quiz": per_quiz,
    }


