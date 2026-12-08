"""Quiz export / import (full copy: quiz settings + questions + images).

Export  GET  /api/admin/quizzes/export?ids=a,b   (no ids = all quizzes)
        GET  /api/admin/quizzes/{quiz_id}/export
Import  POST /api/admin/quizzes/import            (multipart `file`, the JSON)

The file is self-contained: every uploaded file referenced by the quiz or its
questions (images, PDF…) is embedded as base64, so it can be moved between
sites (preview → published) whose storage/database are different.
Import ALWAYS creates new copies (new ids, new file paths); nothing existing
is changed. Imported quizzes start inactive so they don't appear on the site
before being reviewed.
"""
import asyncio
import base64
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import File, HTTPException, Request, UploadFile
from fastapi.responses import Response

from core import api, db, _ensure_admin, _gen_id, _now_iso, _clean, get_quiz_question_ids, logger
from storage import APP_NAME, MIME_TYPES, get_object, put_object

FORMAT = "olimpiada-quiz-export"
VERSION = 1
_PATH_RE = re.compile(r"^[\w\-]+/(?:[\w\-]+/)*[\w\-]+\.[A-Za-z0-9]{2,5}$")
# Per-site links that must not travel with the quiz.
_DROP_QUIZ_KEYS = {"_id", "id", "question_ids", "created_at", "updated_at"}
_DROP_Q_KEYS = {"_id", "id", "created_at", "updated_at", "quiz_id"}


async def _retry(fn, *args, tries: int = 4):
    """Object storage sometimes answers a passing 503 — retry with backoff."""
    last = None
    for i in range(tries):
        try:
            return await asyncio.to_thread(fn, *args)
        except Exception as e:
            last = e
            await asyncio.sleep(0.6 * (2 ** i))
    raise last


def _iter_paths(obj):
    """Yield every string that looks like a storage path of this app."""
    if isinstance(obj, str):
        if obj.startswith(APP_NAME + "/") and _PATH_RE.match(obj):
            yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _iter_paths(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _iter_paths(v)


def _rewrite(obj, mapping: dict):
    if isinstance(obj, str):
        return mapping.get(obj, obj)
    if isinstance(obj, dict):
        return {k: _rewrite(v, mapping) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_rewrite(v, mapping) for v in obj]
    return obj


async def _build_export(quiz_ids: Optional[list]) -> dict:
    q = {"id": {"$in": quiz_ids}} if quiz_ids else {}
    quizzes = await db.quizzes.find(q, {"_id": 0}).sort("order", 1).to_list(500)
    if quiz_ids and not quizzes:
        raise HTTPException(404, "Quiz não encontrado")
    out_quizzes, paths = [], set()
    for quiz in quizzes:
        ids = await get_quiz_question_ids(quiz)
        docs = await db.questions.find({"id": {"$in": ids}}, {"_id": 0}).to_list(5000)
        by_id = {d["id"]: d for d in docs}
        questions = [_clean(by_id[i]) for i in ids if i in by_id]
        qz = {k: v for k, v in _clean(quiz).items() if k not in _DROP_QUIZ_KEYS}
        qs = [{k: v for k, v in d.items() if k not in _DROP_Q_KEYS} for d in questions]
        paths.update(_iter_paths(qz))
        paths.update(_iter_paths(qs))
        out_quizzes.append({"quiz": qz, "questions": qs})

    files, missing = {}, []
    for p in sorted(paths):
        try:
            data, ct = await _retry(get_object, p)
            files[p] = {"content_type": ct, "original_filename": p.rsplit("/", 1)[-1],
                        "data_b64": base64.b64encode(data).decode()}
        except Exception as e:  # keep going; the reference just won't resolve
            logger.warning(f"quiz export: file {p} unavailable: {e}")
            missing.append(p)
    return {
        # `kind` makes the file readable by the original NATALMÁTICO site's
        # importer too (same structure: quizzes[{quiz, questions}] + files).
        "format": FORMAT, "kind": "quizzes", "version": VERSION,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "quiz_count": len(out_quizzes),
        "question_count": sum(len(x["questions"]) for x in out_quizzes),
        "quizzes": out_quizzes, "files": files, "missing_files": missing,
    }


def _download(payload: dict, name: str) -> Response:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return Response(content=body, media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="{name}"',
                             "X-Missing-Files": str(len(payload.get("missing_files") or [])),
                             "Access-Control-Expose-Headers": "Content-Disposition, X-Missing-Files"})


def _slug(s: str) -> str:
    s = re.sub(r"[^\w\-]+", "-", (s or "quiz").lower(), flags=re.UNICODE).strip("-")
    return s[:40] or "quiz"


@api.get("/admin/quizzes/export")
async def admin_export_quizzes(request: Request, ids: str = ""):
    await _ensure_admin(request)
    id_list = [i for i in (ids or "").split(",") if i.strip()]
    payload = await _build_export(id_list or None)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return _download(payload, f"quizzes-{day}.json")


@api.get("/admin/quizzes/{quiz_id}/export")
async def admin_export_quiz(quiz_id: str, request: Request):
    await _ensure_admin(request)
    payload = await _build_export([quiz_id])
    name = payload["quizzes"][0]["quiz"].get("name_pt") or "quiz"
    return _download(payload, f"quiz-{_slug(name)}.json")


def _normalize_payload(payload):
    """Accept this site's export and the compatible export of the original
    NATALMÁTICO site ({"kind": "quizzes"|"quiz", "version": 1, "quizzes":
    [{"quiz", "questions"}], "files": {path: {content_type, data_b64}}}),
    including a single-quiz file with top-level "quiz"/"questions"."""
    if not isinstance(payload, dict):
        return None
    ok_tag = payload.get("format") == FORMAT or payload.get("kind") in ("quizzes", "quiz")
    if not ok_tag:
        return None
    if not isinstance(payload.get("quizzes"), list) and isinstance(payload.get("quiz"), dict):
        payload = {**payload, "quizzes": [{"quiz": payload["quiz"], "questions": payload.get("questions") or []}]}
    if not isinstance(payload.get("quizzes"), list):
        return None
    if not isinstance(payload.get("files"), dict):
        payload["files"] = {}
    return payload


@api.post("/admin/quizzes/import")
async def admin_import_quizzes(request: Request, file: UploadFile = File(...)):
    await _ensure_admin(request)
    raw = await file.read()
    try:
        payload = json.loads(raw.decode("utf-8-sig"))
    except Exception:
        raise HTTPException(400, "Ficheiro inválido: não é um ficheiro de quizzes exportado")
    payload = _normalize_payload(payload)
    if payload is None:
        raise HTTPException(400, "Ficheiro inválido: não é um ficheiro de quizzes exportado")
    if not payload["quizzes"]:
        raise HTTPException(400, "O ficheiro não tem quizzes")

    # 1) Files → new paths (never overwrite anything existing).
    mapping, file_errors = {}, []
    for old, f in (payload.get("files") or {}).items():
        try:
            data = base64.b64decode(f.get("data_b64") or "")
            ext = old.rsplit(".", 1)[-1].lower() if "." in old else "bin"
            ct = f.get("content_type") or MIME_TYPES.get(ext, "application/octet-stream")
            new = f"{APP_NAME}/images/{uuid.uuid4()}.{ext}"
            res = await _retry(put_object, new, data, ct)
            new = res.get("path", new)
            await db.files.insert_one({
                "id": _gen_id(), "storage_path": new, "original_filename": old.rsplit("/", 1)[-1],
                "content_type": ct, "size": len(data), "is_deleted": False, "created_at": _now_iso(),
            })
            mapping[old] = new
        except Exception as e:
            logger.warning(f"quiz import: file {old} failed: {e}")
            file_errors.append(old)

    # 2) Quizzes + questions as new copies.
    existing_names = {(d.get("name_pt") or "").strip().lower()
                      async for d in db.quizzes.find({}, {"name_pt": 1})}
    max_order = 0
    async for d in db.quizzes.find({}, {"order": 1}).sort("order", -1).limit(1):
        max_order = int(d.get("order") or 0)
    created = []
    for i, item in enumerate(payload["quizzes"]):
        qz = _rewrite(dict(item.get("quiz") or {}), mapping)
        if not (qz.get("name_pt") or qz.get("name_en")):
            continue
        for k in _DROP_QUIZ_KEYS:
            qz.pop(k, None)
        qz.setdefault("name_pt", qz.get("name_en", ""))
        qz.setdefault("name_en", qz.get("name_pt", ""))
        qz.setdefault("type", "training")
        if qz["name_pt"].strip().lower() in existing_names:
            base_pt, base_en, n = qz["name_pt"], qz["name_en"], 1
            while True:
                sfx_pt = " (importado)" if n == 1 else f" (importado {n})"
                if (base_pt + sfx_pt).strip().lower() not in existing_names:
                    break
                n += 1
            qz["name_pt"] = base_pt + sfx_pt
            qz["name_en"] = base_en + (" (imported)" if n == 1 else f" (imported {n})")
        q_ids = []
        for qd in item.get("questions") or []:
            qd = _rewrite(dict(qd), mapping)
            for k in _DROP_Q_KEYS:
                qd.pop(k, None)
            qd["id"] = _gen_id()
            qd["created_at"] = _now_iso()
            await db.questions.insert_one(qd)
            q_ids.append(qd["id"])
        qz["id"] = _gen_id()
        qz["question_ids"] = q_ids
        qz["active"] = False  # review before publishing
        qz["order"] = max_order + i + 1
        qz["created_at"] = _now_iso()
        qz["imported_at"] = _now_iso()
        await db.quizzes.insert_one(qz)
        existing_names.add(qz["name_pt"].strip().lower())
        created.append({"id": qz["id"], "name_pt": qz["name_pt"], "questions": len(q_ids)})
    if not created:
        raise HTTPException(400, "O ficheiro não tem quizzes válidos")
    return {"ok": True, "created": created, "files_copied": len(mapping),
            "files_failed": file_errors + list(payload.get("missing_files") or [])}


def _unique_name(base_pt: str, base_en: str, existing: set, word_pt: str, word_en: str) -> tuple:
    n = 1
    while True:
        sfx_pt = f" ({word_pt})" if n == 1 else f" ({word_pt} {n})"
        if (base_pt + sfx_pt).strip().lower() not in existing:
            return base_pt + sfx_pt, base_en + (f" ({word_en})" if n == 1 else f" ({word_en} {n})")
        n += 1


@api.post("/admin/quizzes/{quiz_id}/duplicate")
async def admin_duplicate_quiz(quiz_id: str, request: Request):
    """Copy a quiz and all its questions on this site. Questions are copied
    (new ids) so editing the copy never changes the original; images are
    shared (same files). The copy starts inactive, placed right after the
    original."""
    await _ensure_admin(request)
    src = await db.quizzes.find_one({"id": quiz_id}, {"_id": 0})
    if not src:
        raise HTTPException(404, "Quiz não encontrado")
    ids = await get_quiz_question_ids(src)
    docs = await db.questions.find({"id": {"$in": ids}}, {"_id": 0}).to_list(5000)
    by_id = {d["id"]: d for d in docs}
    new_q_ids = []
    for qid in ids:
        if qid not in by_id:
            continue
        qd = {k: v for k, v in by_id[qid].items() if k not in _DROP_Q_KEYS}
        qd["id"] = _gen_id()
        qd["created_at"] = _now_iso()
        await db.questions.insert_one(qd)
        new_q_ids.append(qd["id"])
    existing = {(d.get("name_pt") or "").strip().lower() async for d in db.quizzes.find({}, {"name_pt": 1})}
    qz = {k: v for k, v in src.items() if k not in _DROP_QUIZ_KEYS}
    qz["name_pt"], qz["name_en"] = _unique_name(src.get("name_pt", ""), src.get("name_en", ""), existing, "cópia", "copy")
    qz["id"] = _gen_id()
    qz["question_ids"] = new_q_ids
    qz["active"] = False
    qz["order"] = (src.get("order") or 0)
    qz["created_at"] = _now_iso()
    qz["duplicated_from"] = quiz_id
    await db.quizzes.insert_one(qz)
    return {"ok": True, "id": qz["id"], "name_pt": qz["name_pt"], "questions": len(new_q_ids)}
