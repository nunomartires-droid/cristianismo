"""Competition play: login, start (timed) and submit results."""
from fastapi import HTTPException, Request
from pydantic import BaseModel
from core import api, db, _gen_id, _now_iso, _clean
from routers.settings import get_settings
from routers.diplomas import _ranking_and_score
from routers.diplomas_v2 import diplomas_enabled
from rate_limit import rate_limit
from models import CompeteLogin, StartCompetition, SubmitResult


async def _participation_result_payload(part: dict, lang: str = "pt") -> dict:
    """Build the read-only result view shown when a used credential logs in again."""
    settings_doc = await get_settings()
    _, ranking, ranking_total = await _ranking_and_score(part)
    avail = await diplomas_enabled()
    msg = settings_doc.get(f"diploma_unavailable_message_{lang}") or settings_doc.get("diploma_unavailable_message_pt", "")
    return {
        "participation_id": part["id"],
        "name": part.get("participant_name", ""),
        "school": part.get("school", ""),
        "nationality": part.get("nationality", ""),
        "timed_out": bool(part.get("timed_out")),
        "abandoned": bool(part.get("abandoned")),
        # `not_played` = credential was committed (name/school entered) but
        # the quiz never produced a final time. UI shows a "não concluído"
        # message instead of a phantom 0.0s / rank 1.
        "not_played": part.get("final_seconds") is None and not part.get("timed_out"),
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
    # Single-use: ANY existing participation for this credential locks it
    # (even the pre-start "filled name/school but didn't begin" state).
    # Recovery only via admin "Reset Account". This closes the hard-reload
    # replay loophole: once the student has committed to the attempt, the
    # credential is burned.
    existing = await db.participations.find_one(
        {"quiz_id": cred["quiz_id"], "username": body.username},
        sort=[("submitted_at", -1)]
    )
    # Legacy placeholder (old flow created it before the quiz began): never
    # started, no result -> the credential is still free.
    if existing and not existing.get("quiz_started") and existing.get("final_seconds") is None \
            and not existing.get("timed_out"):
        existing = None
    resp = {
        "ok": True,
        "credential_id": cred["id"],
        "email": cred.get("email", ""),
        "quiz_id": cred["quiz_id"],
        "quiz_name_pt": quiz.get("name_pt", "") if quiz else "",
        "quiz_name_en": quiz.get("name_en", "") if quiz else "",
        "quiz_name_br": quiz.get("name_br", "") if quiz else "",
        "already_used": bool(existing),
        # Segunda Vida: play a different quiz, result counts for the original one.
        "play_quiz_id": cred.get("second_life_quiz_id") or cred["quiz_id"],
        "second_life": bool(cred.get("second_life_quiz_id")),
    }
    if existing:
        resp["result"] = await _participation_result_payload(existing, body.lang)
    else:
        # No active result — but a participant row might still exist from a
        # previous attempt that admin reset. Return it so the client can
        # prefill name/school/nationality for a smoother replay.
        prior = await db.participants.find_one(
            {"quiz_id": cred["quiz_id"], "username": body.username},
            {"_id": 0, "name": 1, "school": 1, "nationality": 1},
        )
        if prior:
            resp["prior_participant"] = {
                "name": prior.get("name", ""),
                "school": prior.get("school", ""),
                "nationality": prior.get("nationality", ""),
            }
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
    # Block ONLY if a real participation exists — i.e., the student already
    # clicked "Começar Quiz" and the countdown advanced them into
    # /compete/begin. A `participants` row by itself does NOT block: a
    # student who filled the name/school form and then closed the browser
    # before actually starting the quiz must be able to log in again and
    # keep using the credential.
    existing = await db.participations.find_one({"quiz_id": body.quiz_id, "username": body.username})
    if existing:
        raise HTTPException(409, "Estas credenciais já foram utilizadas")
    nationality = (body.nationality or "").strip().lower()
    now = _now_iso()
    name = body.name.strip()
    school = body.school.strip()
    # Create or reuse the participant row (admin reset keeps it too). No
    # participation record and no credential lock happen here — those move
    # to /compete/begin.
    prior = await db.participants.find_one({"quiz_id": body.quiz_id, "username": body.username})
    if prior:
        participant_id = prior["id"]
        await db.participants.update_one(
            {"id": participant_id},
            {"$set": {
                "name": name or prior.get("name", ""),
                "school": school or prior.get("school", ""),
                "nationality": nationality or prior.get("nationality", ""),
                "started_at": now,
            }},
        )
    else:
        participant_id = _gen_id()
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
    return {"participant_id": participant_id}


class CompeteProfileUpdate(BaseModel):
    username: str
    password: str
    quiz_id: str | None = None
    name: str
    school: str
    nationality: str


@api.post("/play/compete/update-profile")
async def compete_update_profile(body: CompeteProfileUpdate, request: Request):
    """Allow a student who already competed to fix their name / school /
    nationality after the fact. Diploma rendering reads from the participation
    row, so updating it propagates automatically — no re-issue needed.

    Rate-limited to the same bucket as login: a typo-fix flow doesn't need
    more than a handful of calls per minute from the same classroom NAT.
    """
    await rate_limit(request, key="compete-profile", limit=30, window=60)
    query = {"username": body.username, "password": body.password}
    if body.quiz_id:
        query["quiz_id"] = body.quiz_id
    cred = await db.credentials.find_one(query)
    if not cred:
        raise HTTPException(401, "Credenciais inválidas")
    name = (body.name or "").strip()
    school = (body.school or "").strip()
    nationality = (body.nationality or "").strip().lower()
    if not name or not school:
        raise HTTPException(400, "Nome e escola são obrigatórios")
    # Update both collections so the data reads consistently everywhere
    # (participations drives the diploma and the public results; participants
    # drives admin listings and credential status).
    patch_participation = {"participant_name": name, "school": school, "nationality": nationality}
    patch_participant = {"name": name, "school": school, "nationality": nationality}
    r1 = await db.participations.update_many(
        {"quiz_id": cred["quiz_id"], "username": body.username},
        {"$set": patch_participation},
    )
    r2 = await db.participants.update_many(
        {"quiz_id": cred["quiz_id"], "username": body.username},
        {"$set": patch_participant},
    )
    return {"ok": True, "updated": r1.modified_count + r2.modified_count}


class CompeteBegin(BaseModel):
    participant_id: str


@api.post("/play/compete/begin")
async def compete_begin(body: CompeteBegin, request: Request):
    """Student has finished the countdown — the quiz is now actively running.
    THIS is the moment the credential becomes burned: we insert the
    participation row and flip `credentials.used=True`. Any interruption
    from this point counts as a withdrawal (Desistência).

    Idempotent: a mid-quiz hard reload lands here again and just re-affirms
    the state (no duplicate participation created).
    """
    await rate_limit(request, key="play-begin", limit=30, window=60)
    participant = await db.participants.find_one({"id": body.participant_id})
    if not participant:
        raise HTTPException(404, "Participante não encontrado")
    quiz_id = participant["quiz_id"]
    username = participant.get("username", "")
    now = _now_iso()
    existing = await db.participations.find_one({"quiz_id": quiz_id, "username": username})
    if existing:
        # Mid-quiz reload path: keep state coherent, don't create duplicates.
        if not existing.get("quiz_started"):
            await db.participations.update_one(
                {"id": existing["id"]},
                {"$set": {"abandoned": True, "quiz_started": True, "quiz_started_at": now,
                          "participant_id": body.participant_id,
                          "participant_name": participant.get("name", ""),
                          "school": participant.get("school", ""),
                          "nationality": (participant.get("nationality") or "").lower(),
                          "submitted_at": now}},
            )
            await db.credentials.update_one(
                {"quiz_id": quiz_id, "username": username}, {"$set": {"used": True}}
            )
        return {"ok": True, "resumed": True}
    cred = await db.credentials.find_one({"quiz_id": quiz_id, "username": username})
    nationality = (participant.get("nationality") or "").lower()
    await db.participations.insert_one({
        "id": _gen_id(),
        "quiz_id": quiz_id,
        "participant_id": body.participant_id,
        "participant_name": participant.get("name", ""),
        "school": participant.get("school", ""),
        "nationality": nationality,
        "email": participant.get("email", "") or (cred or {}).get("email", ""),
        "username": username,
        "resolution_seconds": None,
        "penalty_seconds": None,
        "wrong_attempts": 0,
        "correct_count": 0,
        "final_seconds": None,
        "timed_out": False,
        "abandoned": True,  # stays True until /play/submit
        "quiz_started": True,
        "played_quiz_id": (cred or {}).get("second_life_quiz_id") or quiz_id,
        "second_life": bool((cred or {}).get("second_life_quiz_id")),
        "started_at": now,
        "quiz_started_at": now,
        "submitted_at": now,
    })
    if cred:
        await db.credentials.update_one(
            {"id": cred["id"]},
            {"$set": {"nationality": nationality, "used": True}},
        )
    return {"ok": True, "resumed": False}


@api.get("/play/compete/status/{participant_id}")
async def compete_status(participant_id: str):
    """Return the lifecycle state of a competition participation.

    Used by QuizPlay on mount: if the user hits Ctrl+Shift+R mid-quiz and
    lands back on /play/competition/:id, we check here.
    - No participant row at all → the session is bogus; bounce to /enroll.
    - Participant row but no participation → form was filled but quiz not
      yet started (countdown not completed). Allow continuation.
    - Participation with quiz_started=True → credential burned; no replay.
    - Participation with final_seconds set → already submitted; show result.
    """
    participant = await db.participants.find_one({"id": participant_id})
    if not participant:
        return {"exists": False}
    p = await db.participations.find_one({"participant_id": participant_id})
    return {
        "exists": True,
        "quiz_started": bool(p and p.get("quiz_started")),
        "has_result": bool(p and p.get("final_seconds") is not None),
        "timed_out": bool(p and p.get("timed_out")),
        "abandoned": bool(p and p.get("abandoned")),
    }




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
                    {"quiz_id": existing["quiz_id"], "username": fields["username"]}, {"$set": {"used": True}}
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
            doc["quiz_id"] = p.get("quiz_id") or body.quiz_id
            if doc["quiz_id"] != body.quiz_id:
                doc["played_quiz_id"] = body.quiz_id
                doc["second_life"] = True
            doc["participant_name"] = p["name"]
            doc["school"] = p.get("school", "")
            doc["nationality"] = p.get("nationality", "")
            doc["email"] = p.get("email", "")
            doc["username"] = p.get("username", "")
    await db.participations.insert_one(doc)
    if doc.get("username"):
        await db.credentials.update_one(
            {"quiz_id": doc["quiz_id"], "username": doc["username"]}, {"$set": {"used": True}}
        )
    return _clean(doc)


