"""Public rankings + admin results management."""
from typing import List
from fastapi import Request
from pydantic import BaseModel
from core import api, db, _clean, _ensure_admin


@api.get("/rankings/{quiz_id}")
async def get_rankings(quiz_id: str):
    settings = await db.settings.find_one({"id": "global"}) or {}
    quiz = await db.quizzes.find_one({"id": quiz_id}, {"_id": 0}) or {}
    # Per-quiz public ranking: can be disabled and can define how many appear.
    if quiz.get("ranking_enabled") is False:
        return []
    top_n = quiz.get("ranking_top_n")
    if top_n is None:
        top_n = settings.get("ranking_top_n", 10)
    show_school = settings.get("show_school_in_ranking", True)
    top_n = max(0, int(top_n or 0))
    # Hard cap even when admin configured 0 (= "all"): prevents moving MBs of
    # participation docs on every public pageview under peak load.
    hard_cap = 500
    fetch_limit = top_n if top_n > 0 else hard_cap
    completed = await db.participations.find({
        "quiz_id": quiz_id, "timed_out": {"$ne": True}, "abandoned": {"$ne": True},
        "final_seconds": {"$ne": None},
    }).sort("final_seconds", 1).limit(fetch_limit).to_list(fetch_limit)
    # Count completed participants without transferring docs (needed for timed_pos).
    completed_count = await db.participations.count_documents({
        "quiz_id": quiz_id, "timed_out": {"$ne": True}, "abandoned": {"$ne": True},
        "final_seconds": {"$ne": None},
    })
    timed_fetch = top_n if top_n > 0 else hard_cap
    timed = await db.participations.find(
        {"quiz_id": quiz_id, "timed_out": True}
    ).sort("submitted_at", 1).limit(timed_fetch).to_list(timed_fetch)
    # Competition ranking: equal final time => same position; next respects real count (1,1,3).
    ranked = []
    prev_seconds = None
    pos = 0
    for i, d in enumerate(completed):
        fs = float(d.get("final_seconds") or 0)
        if prev_seconds is None or fs != prev_seconds:
            pos = i + 1
            prev_seconds = fs
        ranked.append((pos, d, False))
    timed_pos = completed_count + 1
    for d in timed:
        ranked.append((timed_pos, d, True))
    if top_n > 0:
        ranked = ranked[:top_n]
    out = []
    for position, d, is_timed in ranked:
        item = {
            "position": position,
            "name": d.get("participant_name", ""),
            "nationality": d.get("nationality", ""),
            "timed_out": is_timed,
            "final_seconds": None if is_timed else d.get("final_seconds", 0),
        }
        if show_school:
            item["school"] = d.get("school", "")
        out.append(item)
    return out


@api.get("/admin/quizzes/{quiz_id}/results")
async def admin_results(quiz_id: str, request: Request):
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id}, {"_id": 0})
    qname_pt = quiz.get("name_pt", "") if quiz else ""
    qname_en = quiz.get("name_en", "") if quiz else ""
    # Admin results screen: cap at 5000 per section (10000 total). Beyond that
    # use the CSV export endpoint.
    completed = await db.participations.find(
        {"quiz_id": quiz_id, "timed_out": {"$ne": True}, "abandoned": {"$ne": True},
         "final_seconds": {"$ne": None}}, {"_id": 0}
    ).sort("final_seconds", 1).limit(5000).to_list(5000)
    timed = await db.participations.find(
        {"quiz_id": quiz_id, "timed_out": True}, {"_id": 0}
    ).sort("submitted_at", 1).limit(5000).to_list(5000)
    # Withdrawals go last, by when they played; no position, time or diploma.
    abandoned = await db.participations.find(
        {"quiz_id": quiz_id, "abandoned": True, "quiz_started": True, "timed_out": {"$ne": True}}, {"_id": 0}
    ).sort("quiz_started_at", 1).limit(5000).to_list(5000)
    items = [_clean(d) for d in (completed + timed + abandoned)]
    for it in items:
        it["quiz_name_pt"] = qname_pt
        it["quiz_name_en"] = qname_en
    return items


class DeleteResultsReq(BaseModel):
    ids: List[str]


@api.delete("/admin/results/{participation_id}")
async def admin_delete_result(participation_id: str, request: Request):
    await _ensure_admin(request)
    await db.participations.delete_one({"id": participation_id})
    return {"ok": True}


@api.post("/admin/results/delete-bulk")
async def admin_delete_results_bulk(body: DeleteResultsReq, request: Request):
    await _ensure_admin(request)
    if body.ids:
        await db.participations.delete_many({"id": {"$in": body.ids}})
    return {"ok": True, "deleted": len(body.ids)}


@api.delete("/admin/quizzes/{quiz_id}/results")
async def admin_delete_all_results(quiz_id: str, request: Request):
    await _ensure_admin(request)
    res = await db.participations.delete_many({"quiz_id": quiz_id})
    return {"ok": True, "deleted": res.deleted_count}

