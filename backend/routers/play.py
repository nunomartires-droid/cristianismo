"""Competition play: login, start (timed) and submit results."""
from fastapi import HTTPException, Request
from pydantic import BaseModel
from core import api, db, _gen_id, _now_iso, _clean
from routers.settings import get_settings
from routers.diplomas import _ranking_and_score
from rate_limit import rate_limit
from models import CompeteLogin, StartCompetition, SubmitResult


async def _participation_result_payload(part: dict, lang: str = "pt") -> dict:
    """Build the read-only result view shown when a used credential logs in again."""
    settings_doc = await get_settings()
    _, ranking, ranking_total = await _ranking_and_score(part)
    avail = bool(settings_doc.get("diplomas_available", True))
    msg = settings_doc.get(f"diploma_unavailable_message_{lang}") or settings_doc.get("diploma_unavailable_message_pt", "")
    return {
        "participation_id": part["id"],
        "name": part.get("participant_name", ""),
        "school": part.get("school", ""),
        "nationality": part.get("nationality", ""),
        "timed_out": bool(part.get("timed_out")),
        "abandoned": bool(part.get("abandoned")),
        "final_seconds": None if part.get("timed_out") else part.get("final_seconds"),
        "ranking": ranking,
        "ranking_total": ranking_total,
        "diplomas_available": avail,
        "diploma_unavailable_message": msg,
    }


@api.post("/play/compete/login")
async def compete_login(body: CompeteLogin, request: Request):
    # Per-IP throttle: typical login takes <1s. 30/min is generous for a
    # classroom NAT; abusers get a short 429.
    await rate_limit(request, key="compete-login", limit=30, window=60)
    query = {"username": body.username, "password": body.password}
    if body.quiz_id:
        query["quiz_id"] = body.quiz_id
    cred = await db.credentials.find_one(query)
    if not cred:
        raise HTTPException(401, "Credenciais inválidas")
    quiz = await db.quizzes.find_one({"id": cred["quiz_id"]}, {"_id": 0})
    # Single-use: if this credential already has a REAL result, return it (no replay).
    # We intentionally ignore stale pre-start records (filled name/school but
    # never actually started the quiz) — those are cleaned up on next
    # /play/compete/start so interrupted sessions can retry.
    existing = await db.participations.find_one(
        {"quiz_id": cred["quiz_id"], "username": body.username,
         "$or": [
             {"quiz_started": True},
             {"final_seconds": {"$ne": None}},
             {"timed_out": True},
         ]},
        sort=[("submitted_at", -1)]
    )
    resp = {
        "ok": True,
        "credential_id": cred["id"],
        "email": cred.get("email", ""),
        "quiz_id": cred["quiz_id"],
        "quiz_name_pt": quiz.get("name_pt", "") if quiz else "",
        "quiz_name_en": quiz.get("name_en", "") if quiz else "",
        "quiz_name_br": quiz.get("name_br", "") if quiz else "",
        "already_used": bool(existing),
    }
    if existing:
        resp["result"] = await _participation_result_payload(existing, body.lang)
    return resp


@api.post("/play/compete/start")
async def compete_start(body: StartCompetition, request: Request):
    await rate_limit(request, key="compete-start", limit=20, window=60)
    query = {"quiz_id": body.quiz_id, "username": body.username}
    if body.password:
        query["password"] = body.password
    cred = await db.credentials.find_one(query)
    if not cred:
        raise HTTPException(401, "Credenciais inválidas")
    # Single-use: block replay if the credential was already started OR has a result.
    # BUT: if the previous attempt never actually started the quiz
    # (quiz_started=False, no final_seconds) — i.e. the student filled their
    # name/school but closed the tab, lost connection, or hit "back" before the
    # countdown finished — we clear those stale pre-start records and let them
    # proceed. This avoids locking out paying users on an interrupted session
    # while still preventing a genuine replay (quiz_started=True, or a
    # submitted result).
    existing = await db.participations.find_one({"quiz_id": body.quiz_id, "username": body.username})
    started = await db.participants.find_one({"quiz_id": body.quiz_id, "username": body.username})
    stale = (
        existing is not None
        and not existing.get("quiz_started")
        and existing.get("final_seconds") is None
        and not existing.get("timed_out")
    )
    if stale:
        await db.participations.delete_many({
            "quiz_id": body.quiz_id, "username": body.username,
            "quiz_started": {"$ne": True}, "final_seconds": None, "timed_out": {"$ne": True},
        })
        await db.participants.delete_many({"quiz_id": body.quiz_id, "username": body.username})
        existing = None
        started = None
    if existing or started:
        raise HTTPException(409, "Estas credenciais já foram utilizadas")
    participant_id = _gen_id()
    nationality = (body.nationality or "").strip().lower()
    now = _now_iso()
    name = body.name.strip()
    school = body.school.strip()
    await db.participants.insert_one({
        "id": participant_id,
        "credential_id": cred["id"],
        "quiz_id": body.quiz_id,
        "name": name,
        "school": school,
        "nationality": nationality,
        "email": cred.get("email", ""),
        "username": body.username,
        "started_at": now,
    })
    # Record the participation up-front with `abandoned=False, quiz_started=False`.
    # The record locks the credential (can't be reused). The `abandoned` flag only
    # flips to True once the student actually begins the quiz (POST /play/compete/begin
    # after countdown), so students who log in and register their name but never
    # start aren't wrongly shown as "Desistência". On submit this record is
    # updated with the real result.
    await db.participations.insert_one({
        "id": _gen_id(),
        "quiz_id": body.quiz_id,
        "participant_id": participant_id,
        "participant_name": name,
        "school": school,
        "nationality": nationality,
        "email": cred.get("email", ""),
        "username": body.username,
        "resolution_seconds": None,
        "penalty_seconds": None,
        "wrong_attempts": 0,
        "correct_count": 0,
        "final_seconds": None,
        "timed_out": False,
        "abandoned": False,
        "quiz_started": False,
        "started_at": now,
        "submitted_at": now,
    })
    await db.credentials.update_one(
        {"id": cred["id"]},
        {"$set": {"nationality": nationality, "used": True}},
    )
    return {"participant_id": participant_id}


class CompeteBegin(BaseModel):
    participant_id: str


@api.post("/play/compete/begin")
async def compete_begin(body: CompeteBegin, request: Request):
    """Mark the participation as actually started: from now on, leaving without
    submitting counts as a withdrawal ("Desistência"). Called by the frontend
    the moment the countdown ends and the timer starts ticking."""
    await rate_limit(request, key="play-begin", limit=30, window=60)
    now = _now_iso()
    r = await db.participations.update_one(
        {"participant_id": body.participant_id, "quiz_started": {"$ne": True}},
        {"$set": {"abandoned": True, "quiz_started": True, "quiz_started_at": now}},
    )
    return {"ok": True, "updated": r.modified_count}




@api.post("/play/submit")
async def submit_result(body: SubmitResult, request: Request):
    await rate_limit(request, key="play-submit", limit=60, window=60)
    final_time = float(body.resolution_seconds) + float(body.penalty_seconds)
    fields = {
        "resolution_seconds": body.resolution_seconds,
        "penalty_seconds": body.penalty_seconds,
        "wrong_attempts": body.wrong_attempts,
        "correct_count": body.correct_count,
        "final_seconds": final_time,
        "timed_out": bool(body.timed_out),
        "abandoned": False,
        "submitted_at": _now_iso(),
    }
    # Competition: update the provisional (withdrawal) record created at start.
    if body.participant_id:
        existing = await db.participations.find_one({"participant_id": body.participant_id})
        p = await db.participants.find_one({"id": body.participant_id})
        if existing:
            if p:
                fields["participant_name"] = p["name"]
                fields["school"] = p.get("school", "")
                fields["nationality"] = p.get("nationality", "")
                fields["email"] = p.get("email", "")
                fields["username"] = p.get("username", "")
            await db.participations.update_one({"id": existing["id"]}, {"$set": fields})
            if fields.get("username"):
                await db.credentials.update_one(
                    {"quiz_id": body.quiz_id, "username": fields["username"]}, {"$set": {"used": True}}
                )
            return _clean({**existing, **fields})
    # Training (or no provisional record): insert a fresh result.
    doc = {
        "id": _gen_id(),
        "quiz_id": body.quiz_id,
        "participant_id": body.participant_id,
        "participant_name": body.participant_name or "",
        **fields,
    }
    if body.participant_id:
        p = await db.participants.find_one({"id": body.participant_id})
        if p:
            doc["participant_name"] = p["name"]
            doc["school"] = p.get("school", "")
            doc["nationality"] = p.get("nationality", "")
            doc["email"] = p.get("email", "")
            doc["username"] = p.get("username", "")
    await db.participations.insert_one(doc)
    if doc.get("username"):
        await db.credentials.update_one(
            {"quiz_id": body.quiz_id, "username": doc["username"]}, {"$set": {"used": True}}
        )
    return _clean(doc)


