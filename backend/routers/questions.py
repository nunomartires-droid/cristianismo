"""Questions CRUD (public list + admin)."""
import io
import asyncio
import random
from concurrent.futures import ThreadPoolExecutor
from fastapi import Request, HTTPException, Response
from core import api, db, _ensure_admin, _gen_id, _now_iso, _clean, get_quiz_question_ids
from models import QuestionCreate, QuestionUpdate, QuestionImport, QuizQuestionAdd, QuizQuestionReorder
from storage import get_object
from quiz_sheet import generate_quiz_sheet_pdf
from routers.settings import get_settings


def _load_object_bytes(path: str):
    """Fetch an object and downscale it to keep the PDF small and fast."""
    if not path:
        return None
    try:
        data, _ = get_object(path, timeout=8)
    except Exception:
        return None
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(data))
        if im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        im.thumbnail((1000, 1000))
        out = io.BytesIO()
        im.save(out, format="JPEG", quality=80)
        return out.getvalue()
    except Exception:
        return data


@api.get("/quizzes/{quiz_id}/questions")
async def list_questions(quiz_id: str, active_only: bool = False):
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    ids = await get_quiz_question_ids(quiz)
    docs = await db.questions.find({"id": {"$in": ids}}).to_list(2000)
    by_id = {d["id"]: d for d in docs}
    items = [by_id[i] for i in ids if i in by_id]
    if active_only:
        items = [q for q in items if q.get("active") is not False]
    items = [_clean(d) for d in items]
    limit = int(quiz.get("questions_count") or 0)
    if 0 < limit < len(items):
        items = random.sample(items, limit)
    elif quiz.get("question_order", "created") == "random":
        random.shuffle(items)
    # The internal identification is backoffice-only and must never reach the site.
    for it in items:
        it.pop("identification", None)
    return items


@api.get("/admin/quizzes/{quiz_id}/questions")
async def admin_list_quiz_questions(quiz_id: str, request: Request):
    """Admin listing of a quiz's questions (in order), including the internal
    identification (which is stripped from the public endpoint)."""
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    ids = await get_quiz_question_ids(quiz)
    docs = await db.questions.find({"id": {"$in": ids}}).to_list(2000)
    by_id = {d["id"]: d for d in docs}
    return [_clean(by_id[i]) for i in ids if i in by_id]


@api.post("/admin/quizzes/{quiz_id}/questions")
async def admin_create_question(quiz_id: str, body: QuestionCreate, request: Request):
    """Create a new question (added to the shared archive) and append it to this quiz."""
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    if len(body.options_pt) != len(body.options_en):
        raise HTTPException(400, "PT and EN must have the same number of option slots")
    if len([o for o in body.options_pt if (o or "").strip()]) < 2:
        raise HTTPException(400, "At least 2 options are required")
    if not (body.options_pt[body.correct_index] or "").strip():
        raise HTTPException(400, "The correct option cannot be empty")
    doc = body.model_dump()
    doc.pop("quiz_id", None)
    doc.pop("order", None)
    doc["id"] = _gen_id()
    doc["created_at"] = _now_iso()
    await db.questions.insert_one(doc)
    ids = await get_quiz_question_ids(quiz)
    if doc["id"] not in ids:
        ids = ids + [doc["id"]]
        await db.quizzes.update_one({"id": quiz_id}, {"$set": {"question_ids": ids}})
    return _clean(doc)


@api.post("/admin/questions")
async def admin_create_archive_question(body: QuestionCreate, request: Request):
    """Create a question directly in the archive (not attached to any quiz)."""
    await _ensure_admin(request)
    if len(body.options_pt) != len(body.options_en):
        raise HTTPException(400, "PT and EN must have the same number of option slots")
    if len([o for o in body.options_pt if (o or "").strip()]) < 2:
        raise HTTPException(400, "At least 2 options are required")
    if not (body.options_pt[body.correct_index] or "").strip():
        raise HTTPException(400, "The correct option cannot be empty")
    doc = body.model_dump()
    doc.pop("quiz_id", None)
    doc.pop("order", None)
    doc["id"] = _gen_id()
    doc["created_at"] = _now_iso()
    await db.questions.insert_one(doc)
    return _clean(doc)


async def _questions_usage() -> dict:
    """Map question_id -> list of quiz names that include it."""
    quizzes = await db.quizzes.find({}, {"id": 1, "name_pt": 1, "name_en": 1, "question_ids": 1}).to_list(500)
    usage: dict = {}
    for qz in quizzes:
        ids = await get_quiz_question_ids(qz)
        name = qz.get("name_pt") or qz.get("name_en") or qz["id"]
        for i in ids:
            usage.setdefault(i, []).append(name)
    return usage


@api.get("/admin/questions")
async def admin_list_all_questions(request: Request):
    """The shared question archive: every question, sorted alphabetically by
    identification (empty last), with the quizzes each one is used in."""
    await _ensure_admin(request)
    usage = await _questions_usage()
    docs = await db.questions.find({}).to_list(5000)
    for d in docs:
        d["used_in"] = usage.get(d["id"], [])
    def _key(d):
        ident = (d.get("identification") or "").strip()
        return (ident == "", ident.lower(), (d.get("question_pt") or "").lower())
    docs.sort(key=_key)
    return [_clean(d) for d in docs]


@api.put("/admin/questions/{q_id}")
async def admin_update_question(q_id: str, body: QuestionUpdate, request: Request):
    await _ensure_admin(request)
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    if upd:
        await db.questions.update_one({"id": q_id}, {"$set": upd})
    doc = await db.questions.find_one({"id": q_id})
    if not doc:
        raise HTTPException(404, "Not found")
    return _clean(doc)


@api.delete("/admin/questions/{q_id}")
async def admin_delete_question(q_id: str, request: Request):
    """Delete a question from the archive AND remove it from every quiz."""
    await _ensure_admin(request)
    await db.questions.delete_one({"id": q_id})
    await db.quizzes.update_many({"question_ids": q_id}, {"$pull": {"question_ids": q_id}})
    return {"ok": True}


@api.post("/admin/quizzes/{quiz_id}/questions/add-existing")
async def admin_add_existing_question(quiz_id: str, body: QuizQuestionAdd, request: Request):
    """Add an existing archive question to a quiz by reference (shared)."""
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    q = await db.questions.find_one({"id": body.question_id}, {"id": 1})
    if not q:
        raise HTTPException(404, "Question not found")
    ids = await get_quiz_question_ids(quiz)
    if body.question_id in ids:
        raise HTTPException(400, "A pergunta já está neste quiz")
    ids = ids + [body.question_id]
    await db.quizzes.update_one({"id": quiz_id}, {"$set": {"question_ids": ids}})
    return {"ok": True}


@api.post("/admin/quizzes/{quiz_id}/questions/{q_id}/remove")
async def admin_remove_question_from_quiz(quiz_id: str, q_id: str, request: Request):
    """Remove a question from THIS quiz only. It stays in the archive."""
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    ids = [i for i in await get_quiz_question_ids(quiz) if i != q_id]
    await db.quizzes.update_one({"id": quiz_id}, {"$set": {"question_ids": ids}})
    return {"ok": True}


@api.put("/admin/quizzes/{quiz_id}/questions/reorder")
async def admin_reorder_questions(quiz_id: str, body: QuizQuestionReorder, request: Request):
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    current = set(await get_quiz_question_ids(quiz))
    new_ids = [i for i in body.ids if i in current]
    await db.quizzes.update_one({"id": quiz_id}, {"$set": {"question_ids": new_ids}})
    return {"ok": True}


@api.get("/admin/quizzes/{quiz_id}/questions-pdf")
async def admin_questions_pdf(quiz_id: str, request: Request, lang: str = "pt"):
    """Printable PDF with all ACTIVE questions of a quiz (image + question + options).
    Mirrors the in-game 3-zone layout; time and penalties show no value."""
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    ids = await get_quiz_question_ids(quiz)
    docs = await db.questions.find({"id": {"$in": ids}}).to_list(2000)
    by_id = {d["id"]: d for d in docs}
    items = [by_id[i] for i in ids if i in by_id and by_id[i].get("active") is not False]
    if not items:
        raise HTTPException(404, "No active questions")
    # Fetch + downscale images concurrently with a HARD overall cap. We collect
    # whatever finished in time and skip the rest (the PDF still renders without
    # those images) so the request never hangs past the gateway timeout.
    paths = [q.get("image_path", "") for q in items]
    results = [None] * len(items)
    if any(paths):
        loop = asyncio.get_event_loop()
        ex = ThreadPoolExecutor(max_workers=8)
        try:
            tasks = [loop.run_in_executor(ex, _load_object_bytes, p) for p in paths]
            done, pending = await asyncio.wait(tasks, timeout=20)
            for i, t in enumerate(tasks):
                if t in done:
                    try:
                        results[i] = t.result()
                    except Exception:
                        results[i] = None
            for t in pending:
                t.cancel()
        finally:
            ex.shutdown(wait=False, cancel_futures=True)
    for q, b in zip(items, results):
        q["image_bytes"] = b
    settings_doc = await get_settings()
    if lang == "en":
        quiz_name = quiz.get("name_en") or ""
    elif lang == "br":
        quiz_name = quiz.get("name_br") or quiz.get("name_pt") or ""
    else:
        quiz_name = quiz.get("name_pt") or ""
    pdf = generate_quiz_sheet_pdf(
        items, quiz_name, lang,
        col_left=settings_doc.get("quiz_col_left", 2),
        col_center=settings_doc.get("quiz_col_center", 11),
        col_right=settings_doc.get("quiz_col_right", 5),
    )
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="prova-{quiz_id}-{lang}.pdf"'})


