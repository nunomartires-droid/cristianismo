"""Questions CRUD (public list + admin)."""
import io
import asyncio
import random
from concurrent.futures import ThreadPoolExecutor
from fastapi import Request, HTTPException, Response
from core import api, db, _ensure_admin, _gen_id, _now_iso, _clean
from models import QuestionCreate, QuestionUpdate, QuestionImport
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
    query = {"quiz_id": quiz_id}
    if active_only:
        # Treat questions without the field as active (legacy data).
        query["active"] = {"$ne": False}
    items = await db.questions.find(query).sort("created_at", 1).to_list(500)
    items = [_clean(d) for d in items]
    if quiz.get("question_order", "created") == "random":
        random.shuffle(items)
    return items


@api.post("/admin/quizzes/{quiz_id}/questions")
async def admin_create_question(quiz_id: str, body: QuestionCreate, request: Request):
    await _ensure_admin(request)
    if len(body.options_pt) != len(body.options_en):
        raise HTTPException(400, "PT and EN must have the same number of option slots")
    if len([o for o in body.options_pt if (o or "").strip()]) < 2:
        raise HTTPException(400, "At least 2 options are required")
    if not (body.options_pt[body.correct_index] or "").strip():
        raise HTTPException(400, "The correct option cannot be empty")
    doc = body.model_dump()
    doc["id"] = _gen_id()
    doc["quiz_id"] = quiz_id
    doc["created_at"] = _now_iso()
    await db.questions.insert_one(doc)
    return _clean(doc)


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
    await _ensure_admin(request)
    await db.questions.delete_one({"id": q_id})
    return {"ok": True}


@api.get("/admin/quizzes/{quiz_id}/questions-pdf")
async def admin_questions_pdf(quiz_id: str, request: Request, lang: str = "pt"):
    """Printable PDF with all ACTIVE questions of a quiz (image + question + options).
    Mirrors the in-game 3-zone layout; time and penalties show no value."""
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    items = await db.questions.find(
        {"quiz_id": quiz_id, "active": {"$ne": False}}
    ).sort("created_at", 1).to_list(500)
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
    quiz_name = (quiz.get("name_en") if lang == "en" else quiz.get("name_pt")) or ""
    pdf = generate_quiz_sheet_pdf(
        items, quiz_name, lang,
        col_left=settings_doc.get("quiz_col_left", 2),
        col_center=settings_doc.get("quiz_col_center", 11),
        col_right=settings_doc.get("quiz_col_right", 5),
    )
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="prova-{quiz_id}-{lang}.pdf"'})


@api.post("/admin/quizzes/{quiz_id}/questions/import")
async def admin_import_question(quiz_id: str, body: QuestionImport, request: Request):
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    src = await db.questions.find_one({"id": body.source_question_id})
    if not src:
        raise HTTPException(404, "Source question not found")
    doc = {k: v for k, v in src.items() if k not in ("_id", "id", "quiz_id", "created_at")}
    doc["id"] = _gen_id()
    doc["quiz_id"] = quiz_id
    doc["created_at"] = _now_iso()
    doc.setdefault("active", True)
    await db.questions.insert_one(doc)
    return _clean(doc)


