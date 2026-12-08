"""Quiz clean-up on delete + bulk actions.

GET    /api/admin/quizzes/{id}/delete-preview   what a "clean delete" would remove
DELETE /api/admin/quizzes/{id}/purge             delete quiz + questions/images only it uses
POST   /api/admin/quizzes/bulk                   {ids, action: activate|deactivate|delete, purge}

"Only this quiz uses it":
- question: not listed in any OTHER quiz's question_ids;
- image/file: referenced only by those questions (or the quiz itself) and by
  nothing else in the site data (other quizzes/questions, settings, texts,
  buttons, diplomas, email templates).
Removed files are marked deleted in db.files (no longer served).
"""
import json
from typing import List

from fastapi import HTTPException, Request
from pydantic import BaseModel

from core import api, db, _ensure_admin, get_quiz_question_ids, _now_iso
from routers.quiz_transfer import _iter_paths
from routers.quizzes import admin_delete_quiz

# Collections whose documents may reference uploaded files.
_REF_COLLECTIONS = ("settings", "site_config", "site_texts", "side_buttons", "home_fixed_buttons",
                    "email_templates", "home_buttons")


class BulkReq(BaseModel):
    ids: List[str]
    action: str  # activate | deactivate | delete
    purge: bool = False


async def _exclusive(quiz_ids: list) -> dict:
    """Questions + files used ONLY by the given quizzes."""
    target = set(quiz_ids)
    quizzes = await db.quizzes.find({}, {"_id": 0}).to_list(2000)
    mine_q, other_q = set(), set()
    mine_quiz_docs, other_quiz_docs = [], []
    for qz in quizzes:
        ids = await get_quiz_question_ids(qz)
        if qz["id"] in target:
            mine_q.update(ids)
            mine_quiz_docs.append(qz)
        else:
            other_q.update(ids)
            other_quiz_docs.append(qz)
    excl_q = mine_q - other_q
    excl_q_docs = await db.questions.find({"id": {"$in": list(excl_q)}}, {"_id": 0}).to_list(10000)

    candidate = set(_iter_paths(excl_q_docs)) | set(_iter_paths(mine_quiz_docs))
    if not candidate:
        return {"question_ids": sorted(excl_q), "files": [], "shared_questions": len(mine_q & other_q)}
    # Everything else that could reference a file.
    others = [json.dumps(other_quiz_docs, default=str, ensure_ascii=False)]
    async for d in db.questions.find({"id": {"$nin": list(excl_q)}}, {"_id": 0}):
        others.append(json.dumps(d, default=str, ensure_ascii=False))
    for col in _REF_COLLECTIONS:
        async for d in db[col].find({}, {"_id": 0}):
            others.append(json.dumps(d, default=str, ensure_ascii=False))
    blob = "\n".join(others)
    files = sorted(p for p in candidate if p not in blob)
    return {"question_ids": sorted(excl_q), "files": files, "shared_questions": len(mine_q & other_q)}


@api.get("/admin/quizzes/{quiz_id}/delete-preview")
async def admin_quiz_delete_preview(quiz_id: str, request: Request):
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id}, {"_id": 0})
    if not quiz:
        raise HTTPException(404, "Quiz não encontrado")
    ex = await _exclusive([quiz_id])
    total = len(await get_quiz_question_ids(quiz))
    return {"questions_total": total, "questions_exclusive": len(ex["question_ids"]),
            "questions_shared": ex["shared_questions"], "files_exclusive": len(ex["files"])}


async def _purge_assets(ex: dict) -> dict:
    qn = 0
    if ex["question_ids"]:
        r = await db.questions.delete_many({"id": {"$in": ex["question_ids"]}})
        qn = r.deleted_count
    fn = 0
    if ex["files"]:
        r = await db.files.update_many({"storage_path": {"$in": ex["files"]}},
                                       {"$set": {"is_deleted": True, "deleted_at": _now_iso()}})
        fn = r.modified_count
        from routers.uploads import cache_evict
        cache_evict(ex["files"])
    return {"questions_deleted": qn, "files_deleted": fn}


@api.delete("/admin/quizzes/{quiz_id}/purge")
async def admin_quiz_purge(quiz_id: str, request: Request):
    """Delete the quiz (same rules as the normal delete) and also the
    questions and images that no other quiz / site content uses."""
    await _ensure_admin(request)
    if not await db.quizzes.find_one({"id": quiz_id}, {"id": 1}):
        raise HTTPException(404, "Quiz não encontrado")
    ex = await _exclusive([quiz_id])
    await admin_delete_quiz(quiz_id, request)  # raises 400 if blocked (Segunda Vida)
    res = await _purge_assets(ex)
    return {"ok": True, **res}


@api.post("/admin/quizzes/bulk")
async def admin_quizzes_bulk(body: BulkReq, request: Request):
    await _ensure_admin(request)
    ids = [i for i in dict.fromkeys(body.ids or []) if i]
    if not ids:
        raise HTTPException(400, "Nenhum quiz selecionado")
    if body.action in ("activate", "deactivate"):
        r = await db.quizzes.update_many({"id": {"$in": ids}}, {"$set": {"active": body.action == "activate"}})
        return {"ok": True, "updated": r.matched_count}
    if body.action != "delete":
        raise HTTPException(400, "Ação inválida")
    # Find blocked quizzes first (Segunda Vida still assigned to students),
    # so the clean-up is computed only for the quizzes really deleted.
    deletable, skipped = [], []
    for qid in ids:
        doc = await db.quizzes.find_one({"id": qid}, {"name_pt": 1})
        if not doc:
            continue
        pending = await db.credentials.count_documents({"second_life_quiz_id": qid, "used": {"$ne": True}})
        if pending:
            skipped.append({"id": qid, "name_pt": doc.get("name_pt", ""),
                            "reason": f"Segunda Vida atribuída a {pending} aluno(s) que ainda não jogaram"})
        else:
            deletable.append(qid)
    ex = await _exclusive(deletable) if (body.purge and deletable) else None
    deleted = []
    for qid in deletable:
        try:
            await admin_delete_quiz(qid, request)
            deleted.append(qid)
        except HTTPException as e:
            skipped.append({"id": qid, "reason": e.detail})
    res = {"questions_deleted": 0, "files_deleted": 0}
    if ex and len(deleted) == len(deletable):
        res = await _purge_assets(ex)
    return {"ok": True, "deleted": len(deleted), "skipped": skipped, **res}


class ReorderReq(BaseModel):
    ids: List[str]


# Not /admin/quizzes/reorder: that would clash with PUT /admin/quizzes/{quiz_id}.
@api.put("/admin/quizzes-order")
async def admin_quizzes_reorder(body: ReorderReq, request: Request):
    """Save the list order (drag & drop in Admin → Quizzes): order = position.
    Quizzes missing from `ids` keep their relative order after the listed ones."""
    await _ensure_admin(request)
    ids = [i for i in dict.fromkeys(body.ids or []) if i]
    if not ids:
        raise HTTPException(400, "Lista vazia")
    rest = [d["id"] async for d in db.quizzes.find({"id": {"$nin": ids}}, {"id": 1}).sort("order", 1)]
    for pos, qid in enumerate(ids + rest, start=1):
        await db.quizzes.update_one({"id": qid}, {"$set": {"order": pos}})
    return {"ok": True, "count": len(ids) + len(rest)}
