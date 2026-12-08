"""Quizzes CRUD (public + admin)."""
from typing import Optional
from fastapi import Request, HTTPException
from core import api, db, _ensure_admin, _gen_id, _now_iso, _clean
from models import QuizCreate, QuizUpdate


@api.get("/quizzes")
async def list_quizzes(type: Optional[str] = None, only_active: bool = True):
    q = {}
    q["type"] = type if type else {"$ne": "second_life"}
    if only_active:
        q["active"] = True
    items = await db.quizzes.find(q, {"_id": 0}).sort("order", 1).to_list(500)
    return [_clean(d) for d in items]


@api.get("/quizzes/{quiz_id}")
async def get_quiz(quiz_id: str):
    doc = await db.quizzes.find_one({"id": quiz_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Quiz not found")
    return _clean(doc)


@api.get("/admin/quizzes")
async def admin_list_quizzes(request: Request):
    await _ensure_admin(request)
    items = await db.quizzes.find({}, {"_id": 0}).sort("order", 1).to_list(500)
    return [_clean(d) for d in items]


@api.post("/admin/quizzes")
async def admin_create_quiz(body: QuizCreate, request: Request):
    await _ensure_admin(request)
    doc = body.model_dump()
    # No order given → put the new quiz at the end of the list.
    if not doc.get("order"):
        last = await db.quizzes.find({}, {"order": 1}).sort("order", -1).limit(1).to_list(1)
        doc["order"] = int((last[0].get("order") if last else 0) or 0) + 1
    doc["id"] = _gen_id()
    doc["created_at"] = _now_iso()
    await db.quizzes.insert_one(doc)
    return _clean(doc)


@api.put("/admin/quizzes/{quiz_id}")
async def admin_update_quiz(quiz_id: str, body: QuizUpdate, request: Request):
    await _ensure_admin(request)
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    if upd:
        await db.quizzes.update_one({"id": quiz_id}, {"$set": upd})
    doc = await db.quizzes.find_one({"id": quiz_id})
    if not doc:
        raise HTTPException(404, "Not found")
    return _clean(doc)


@api.delete("/admin/quizzes/{quiz_id}")
async def admin_delete_quiz(quiz_id: str, request: Request):
    await _ensure_admin(request)
    pending = await db.credentials.count_documents({"second_life_quiz_id": quiz_id, "used": {"$ne": True}})
    if pending:
        raise HTTPException(400, f"Este quiz Segunda Vida está atribuído a {pending} aluno(s) que ainda não jogaram. Atribua outro quiz antes de eliminar.")
    await db.quizzes.delete_one({"id": quiz_id})
    await db.credentials.delete_many({"quiz_id": quiz_id})
    await db.participations.delete_many({"quiz_id": quiz_id})
    await db.enrollments.delete_many({"quiz_id": quiz_id})
    return {"ok": True}


