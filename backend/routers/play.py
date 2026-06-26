"""Competition play: login, start (timed) and submit results."""
from fastapi import Request, HTTPException
from core import api, db, _gen_id, _now_iso, _clean
from routers.settings import get_settings
from routers.diplomas import _ranking_and_score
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
        "final_seconds": None if part.get("timed_out") else part.get("final_seconds"),
        "ranking": ranking,
        "ranking_total": ranking_total,
        "diplomas_available": avail,
        "diploma_unavailable_message": msg,
    }


@api.post("/play/compete/login")
async def compete_login(body: CompeteLogin):
    query = {"username": body.username, "password": body.password}
    if body.quiz_id:
        query["quiz_id"] = body.quiz_id
    cred = await db.credentials.find_one(query)
    if not cred:
        raise HTTPException(401, "Credenciais inválidas")
    quiz = await db.quizzes.find_one({"id": cred["quiz_id"]}, {"_id": 0})
    # Single-use: if this credential already has a result, return it (no replay).
    existing = await db.participations.find_one(
        {"quiz_id": cred["quiz_id"], "username": body.username}, sort=[("submitted_at", -1)]
    )
    resp = {
        "ok": True,
        "credential_id": cred["id"],
        "email": cred.get("email", ""),
        "quiz_id": cred["quiz_id"],
        "quiz_name_pt": quiz.get("name_pt", "") if quiz else "",
        "quiz_name_en": quiz.get("name_en", "") if quiz else "",
        "already_used": bool(existing),
    }
    if existing:
        resp["result"] = await _participation_result_payload(existing, body.lang)
    return resp


@api.post("/play/compete/start")
async def compete_start(body: StartCompetition):
    query = {"quiz_id": body.quiz_id, "username": body.username}
    if body.password:
        query["password"] = body.password
    cred = await db.credentials.find_one(query)
    if not cred:
        raise HTTPException(401, "Credenciais inválidas")
    # Single-use: block replay if a result already exists for this credential.
    existing = await db.participations.find_one({"quiz_id": body.quiz_id, "username": body.username})
    if existing:
        raise HTTPException(409, "Estas credenciais já foram utilizadas")
    participant_id = _gen_id()
    await db.participants.insert_one({
        "id": participant_id,
        "credential_id": cred["id"],
        "quiz_id": body.quiz_id,
        "name": body.name.strip(),
        "school": body.school.strip(),
        "nationality": (body.nationality or "").strip().lower(),
        "email": cred.get("email", ""),
        "username": body.username,
        "started_at": _now_iso(),
    })
    await db.credentials.update_one(
        {"id": cred["id"]},
        {"$set": {"nationality": (body.nationality or "").strip().lower()}},
    )
    return {"participant_id": participant_id}


@api.post("/play/submit")
async def submit_result(body: SubmitResult):
    final_time = float(body.resolution_seconds) + float(body.penalty_seconds)
    doc = {
        "id": _gen_id(),
        "quiz_id": body.quiz_id,
        "participant_id": body.participant_id,
        "participant_name": body.participant_name or "",
        "resolution_seconds": body.resolution_seconds,
        "penalty_seconds": body.penalty_seconds,
        "wrong_attempts": body.wrong_attempts,
        "correct_count": body.correct_count,
        "final_seconds": final_time,
        "timed_out": bool(body.timed_out),
        "submitted_at": _now_iso(),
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


