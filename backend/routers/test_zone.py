"""Admin test zone: generate/delete dummy competitors for a quiz."""
import random
from fastapi import Request, HTTPException
from core import api, db, _ensure_admin, _gen_id, _now_iso, get_quiz_question_ids
from countries import COUNTRY_CODES
from pydantic import BaseModel
from routers.credentials import _gen_unique_credential


class TestUsersGenerate(BaseModel):
    quiz_id: str
    count: int = 10
    min_seconds: float = 40.0
    max_seconds: float = 60.0
    nationality: str = "random"  # ISO alpha-2 code or "random"


@api.get("/admin/test-users/count")
async def test_users_count(quiz_id: str, request: Request):
    await _ensure_admin(request)
    count = await db.credentials.count_documents({"quiz_id": quiz_id, "is_test": True})
    return {"count": count}


@api.post("/admin/test-users/generate")
async def test_users_generate(body: TestUsersGenerate, request: Request):
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": body.quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz não encontrado")
    count = max(1, min(int(body.count), 500))
    lo = float(min(body.min_seconds, body.max_seconds))
    hi = float(max(body.min_seconds, body.max_seconds))
    nat = (body.nationality or "random").strip().lower()
    nq = len(await get_quiz_question_ids(quiz))
    if int(quiz.get("questions_count") or 0) > 0:
        nq = min(nq, int(quiz["questions_count"]))
    # Continue numbering after existing test users for this quiz.
    start_idx = await db.credentials.count_documents({"quiz_id": body.quiz_id, "is_test": True})
    taken: set = set()
    created = 0
    for i in range(count):
        n = start_idx + i + 1
        u, p = await _gen_unique_credential(body.quiz_id, taken)
        chosen_nat = random.choice(COUNTRY_CODES) if nat in ("", "random") else nat
        final_time = round(random.uniform(lo, hi), 1)
        cred_id = _gen_id()
        name = f"TESTE{n}"
        school = f"ESCOLA{n}"
        await db.credentials.insert_one({
            "id": cred_id, "quiz_id": body.quiz_id, "email": "teste@teste.local",
            "username": u, "password": p, "used": True, "is_test": True,
            "nationality": chosen_nat, "created_at": _now_iso(),
        })
        part_id = _gen_id()
        await db.participants.insert_one({
            "id": part_id, "credential_id": cred_id, "quiz_id": body.quiz_id,
            "name": name, "school": school, "nationality": chosen_nat,
            "email": "teste@teste.local", "username": u, "is_test": True,
            "started_at": _now_iso(),
        })
        await db.participations.insert_one({
            "id": _gen_id(), "quiz_id": body.quiz_id, "participant_id": part_id,
            "participant_name": name, "school": school, "nationality": chosen_nat,
            "email": "teste@teste.local", "username": u, "is_test": True,
            "resolution_seconds": final_time, "penalty_seconds": 0.0,
            "wrong_attempts": random.randint(0, 3), "correct_count": nq,
            "final_seconds": final_time, "timed_out": False, "submitted_at": _now_iso(),
        })
        created += 1
    return {"created": created}


@api.delete("/admin/test-users")
async def test_users_delete(quiz_id: str, request: Request):
    await _ensure_admin(request)
    r1 = await db.participations.delete_many({"quiz_id": quiz_id, "is_test": True})
    await db.participants.delete_many({"quiz_id": quiz_id, "is_test": True})
    r2 = await db.credentials.delete_many({"quiz_id": quiz_id, "is_test": True})
    return {"deleted_results": r1.deleted_count, "deleted_credentials": r2.deleted_count}


