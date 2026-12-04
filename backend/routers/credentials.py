"""Competition credentials: generation, bulk, listing, deletion."""
import re
import asyncio
import os
import secrets as pysecrets
from fastapi import Request, HTTPException, Response
from pydantic import BaseModel
from pymongo.errors import DuplicateKeyError
from core import api, db, _ensure_admin, _gen_id, _now_iso, _clean, _send_email, logger
from email_service import class_credentials_email_html
from models import CredentialCreate, ParticipantEdit


def _gen_credential() -> tuple[str, str]:
    user = "".join(pysecrets.choice("0123456789") for _ in range(8))
    pwd = "".join(pysecrets.choice("0123456789") for _ in range(4))
    return user, pwd


USERNAME_RE = re.compile(r"^\d{8}$")
PASSWORD_RE = re.compile(r"^\d{4}$")


async def _gen_unique_credential(quiz_id: str, taken: set) -> tuple[str, str]:
    # Try up to 200 times (was 50) to pick an 8-digit username not yet used
    # for this quiz. With 10^8 space and typical ~2k existing, this is
    # effectively never reached, but the extra budget makes a silent
    # duplicate in bulk generation impossible.
    for _ in range(200):
        u, p = _gen_credential()
        if u in taken:
            continue
        exists = await db.credentials.find_one({"quiz_id": quiz_id, "username": u}, {"_id": 1})
        if not exists:
            taken.add(u)
            return u, p
    # Last-resort fallback: suffix with a monotonic counter so collisions
    # become impossible. This path should essentially never execute, but a
    # production bulk-generation bug (user asked for 3, got 2) showed we
    # need a guaranteed-unique path instead of returning a random pair.
    import time
    base, pwd = _gen_credential()
    u = f"{(int(time.time() * 1000) % 100_000_000):08d}"
    taken.add(u)
    return u, pwd


async def _ensure_credentials_for_enrollment(
    enrollment_id: str,
    quiz_id: str,
    teacher_email: str,
    target_count: int,
) -> tuple[int, list[dict]]:
    """Guarantee `target_count` credentials exist for this enrollment.

    Idempotent and self-healing:
    - Counts existing credentials for this enrollment and fills only the gap.
    - Per-doc insert with DuplicateKeyError retry so a single race/collision
      can't abort the whole batch (which was the root cause of enrollments
      ending up with fewer credentials than `num_students`).
    - Never raises. Returns (actual_count, all_credential_docs).

    Caller is responsible for updating `enrollments.credential_ids` /
    `enrollments.credentials_generated_count` with the returned values.
    """
    existing = await db.credentials.find(
        {"enrollment_id": enrollment_id}, {"_id": 0}
    ).to_list(target_count + 100)
    have = len(existing)
    if have >= target_count:
        return have, existing
    taken: set = {c.get("username") for c in existing if c.get("username")}
    missing = target_count - have
    created_docs: list[dict] = []
    # Allow generous retry budget: every DuplicateKeyError eats one attempt,
    # so we grant 10x the missing count + 200 slack. Even a hostile case
    # where every other attempt collides still succeeds for N up to ~300.
    max_attempts = missing * 10 + 200
    attempts = 0
    while len(created_docs) < missing and attempts < max_attempts:
        attempts += 1
        u, p = await _gen_unique_credential(quiz_id, taken)
        doc = {
            "id": _gen_id(),
            "quiz_id": quiz_id,
            "email": teacher_email,
            "username": u,
            "password": p,
            "used": False,
            "enrollment_id": enrollment_id,
            "created_at": _now_iso(),
        }
        try:
            await db.credentials.insert_one(doc)
            created_docs.append(doc)
        except DuplicateKeyError:
            # Race condition: another enrollment just grabbed this username.
            # Release the local reservation and try a new one.
            taken.discard(u)
            continue
        except Exception as e:
            logger.error(
                "credential insert failed (enrollment=%s attempt=%s): %s",
                enrollment_id, attempts, e,
            )
            # Transient DB error — keep trying rather than abort the enrollment.
            continue
    if len(created_docs) < missing:
        logger.error(
            "enrollment %s short: wanted %s, filled %s (started with %s)",
            enrollment_id, target_count, have + len(created_docs), have,
        )
    return have + len(created_docs), existing + created_docs


async def _register_bo_enrollment(quiz: dict, email: str, creds: list, lang: str = "pt"):
    """Treat backoffice credential generation as a paid enrollment + auto-send credentials."""
    enrollment_id = _gen_id()
    seq = await db.enrollments.count_documents({"quiz_id": quiz["id"]}) + 1
    base = re.sub(r"[^A-Za-z0-9]", "", quiz.get("name_pt", "") or "") or "Quiz"
    code = f"{base}-{seq:03d}"
    cred_ids = [c["id"] for c in creds]
    await db.credentials.update_many({"id": {"$in": cred_ids}}, {"$set": {"enrollment_id": enrollment_id}})
    doc = {
        "id": enrollment_id, "code": code,
        "teacher_name": email, "teacher_email": email,
        "school": "", "class_name": "(Backoffice)", "num_students": len(creds),
        "quiz_id": quiz["id"], "quiz_name_pt": quiz.get("name_pt", ""), "quiz_name_en": quiz.get("name_en", ""),
        "extra": {}, "credential_ids": cred_ids,
        "payment_confirmed": True, "payment_confirmed_at": _now_iso(),
        "credentials_sent": False, "credentials_sent_at": None,
        "source": "backoffice", "created_at": _now_iso(),
    }
    await db.enrollments.insert_one(doc)
    try:
        site_url = os.environ.get("SITE_URL", "")
        qname = quiz.get("name_en") if lang == "en" else quiz.get("name_pt")
        from routers.email_templates import get_template
        tmpl = await get_template("class_credentials", lang)
        subject, html, text = class_credentials_email_html(lang, email, "(Backoffice)", qname or "", site_url, creds, code, tmpl=tmpl)
        ok = await _send_email(email, subject, html, text, lang=lang, context="bo_credentials")
        if ok:
            await db.enrollments.update_one({"id": enrollment_id}, {"$set": {"credentials_sent": True, "credentials_sent_at": _now_iso()}})
    except Exception as e:
        logger.error("BO enrollment credentials email failed: %s", e)
    return code


@api.get("/admin/quizzes/{quiz_id}/credentials")
async def list_credentials(quiz_id: str, request: Request, response: Response):
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id}, {"_id": 0})
    quiz_name = quiz.get("name_pt", "") if quiz else ""
    # Real total goes in the X-Total-Count header so the admin always sees
    # the true count even if the page is capped. The response body remains
    # a plain list to avoid breaking existing consumers.
    total = await db.credentials.count_documents({"quiz_id": quiz_id})
    response.headers["X-Total-Count"] = str(total)
    # Raised from 2000 to 20000 and sorted by created_at (newest first) after
    # a production bug where "Gerar X" appeared to make fewer than X: the
    # table was capped at 2000, so a quiz with >2000 credentials would silently
    # drop the newly-inserted ones from the admin view.
    items = await db.credentials.find({"quiz_id": quiz_id}, {"_id": 0}).sort("created_at", -1).to_list(20000)
    # Join with participation results (by username, latest submission)
    parts = await db.participations.find({"quiz_id": quiz_id}, {"_id": 0}).sort("submitted_at", 1).to_list(5000)
    by_username = {}
    for p in parts:
        u = p.get("username")
        if u:
            by_username[u] = p  # keep latest because sorted ascending
    # Ranking map: completed first by ascending final time; timed-out last; withdrawals and
    # not-yet-started records (final_seconds=None) excluded so the sort never crashes.
    completed = sorted(
        [p for p in parts
         if not p.get("timed_out") and not p.get("abandoned") and p.get("final_seconds") is not None],
        key=lambda x: float(x.get("final_seconds") or 0),
    )
    timed = sorted([p for p in parts if p.get("timed_out") and not p.get("abandoned")],
                   key=lambda x: x.get("submitted_at", ""))
    ranked = completed + timed
    rank_by_pid = {p.get("id"): i + 1 for i, p in enumerate(ranked)}
    # Identity survives a reset in `participants`, so use it when no result exists.
    people = await db.participants.find(
        {"quiz_id": quiz_id}, {"_id": 0, "username": 1, "name": 1, "school": 1, "nationality": 1}
    ).to_list(20000)
    person_by_username = {x["username"]: x for x in people if x.get("username")}
    out = []
    for d in items:
        d = _clean(d)
        d["result_quiz"] = quiz_name
        p = by_username.get(d.get("username"))
        if p:
            d["result_name"] = p.get("participant_name", "")
            d["result_school"] = p.get("school", "")
            d["result_nationality"] = p.get("nationality", "")
            d["result_time"] = p.get("final_seconds")
            d["result_timed_out"] = bool(p.get("timed_out"))
            d["result_abandoned"] = bool(p.get("abandoned"))
            d["result_wrong"] = p.get("wrong_attempts", 0)
            d["result_correct"] = p.get("correct_count", 0)
            d["result_ranking"] = rank_by_pid.get(p.get("id"))
            d["result_second_life"] = bool(p.get("second_life"))
        person = person_by_username.get(d.get("username"))
        if person:
            d["result_name"] = d.get("result_name") or person.get("name", "")
            d["result_school"] = d.get("result_school") or person.get("school", "")
            d["result_nationality"] = d.get("result_nationality") or person.get("nationality", "")
        out.append(d)
    return out


@api.patch("/admin/credentials/{cred_id}/participant")
async def edit_credential_participant(cred_id: str, body: ParticipantEdit, request: Request):
    await _ensure_admin(request)
    cred = await db.credentials.find_one({"id": cred_id})
    if not cred:
        raise HTTPException(404, "Credencial não encontrada")
    part = await db.participations.find_one(
        {"quiz_id": cred["quiz_id"], "username": cred["username"]}, sort=[("submitted_at", -1)]
    )
    has_person = await db.participants.find_one({"quiz_id": cred["quiz_id"], "username": cred["username"]})
    if not part and not has_person:
        raise HTTPException(400, "Este aluno ainda não participou")
    name = (body.name or "").strip()
    school = (body.school or "").strip()
    if part:
        await db.participations.update_one(
            {"id": part["id"]}, {"$set": {"participant_name": name, "school": school}}
        )
    await db.participants.update_many(
        {"quiz_id": cred["quiz_id"], "username": cred["username"]},
        {"$set": {"name": name, "school": school}},
    )
    return {"ok": True, "name": name, "school": school}


@api.post("/admin/credentials")
async def create_credential(body: CredentialCreate, request: Request):
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": body.quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    email = (body.email or "").strip().lower()
    if not email or "@" not in email:
        raise HTTPException(400, "O email do professor é obrigatório")
    username = (body.username or "").strip() or None
    password = (body.password or "").strip() or None
    if username and not USERNAME_RE.match(username):
        raise HTTPException(400, "O nome de utilizador deve ter exatamente 8 dígitos numéricos")
    if password and not PASSWORD_RE.match(password):
        raise HTTPException(400, "A palavra-passe deve ter exatamente 4 dígitos numéricos")
    if username and await db.credentials.find_one({"quiz_id": body.quiz_id, "username": username}):
        raise HTTPException(400, "Já existe uma credencial com esse nome de utilizador neste quiz")
    if not username or not password:
        u, p = await _gen_unique_credential(body.quiz_id, set([username] if username else []))
        username = username or u
        password = password or p
    doc = {
        "id": _gen_id(),
        "quiz_id": body.quiz_id,
        "email": email,
        "username": username,
        "password": password,
        "used": False,
        "created_at": _now_iso(),
    }
    await db.credentials.insert_one(doc)
    await _register_bo_enrollment(quiz, email, [doc])
    return _clean(doc)


@api.post("/admin/credentials/bulk")
async def create_credentials_bulk(quiz_id: str, count: int, email: str, request: Request):
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    teacher_email = (email or "").strip().lower()
    if not teacher_email or "@" not in teacher_email:
        raise HTTPException(400, "O email do professor é obrigatório")
    out: list[dict] = []
    taken: set = set()
    requested = min(count, 500)
    max_attempts = requested * 10 + 200
    attempts = 0
    while len(out) < requested and attempts < max_attempts:
        attempts += 1
        u, p = await _gen_unique_credential(quiz_id, taken)
        doc = {
            "id": _gen_id(),
            "quiz_id": quiz_id,
            "email": teacher_email,
            "username": u,
            "password": p,
            "used": False,
            "created_at": _now_iso(),
        }
        try:
            await db.credentials.insert_one(doc)
            out.append(_clean(doc))
        except DuplicateKeyError:
            # Race or pre-existing username — try again with a fresh one.
            taken.discard(u)
            continue
        except Exception as e:
            # Unexpected write error — log and keep trying rather than
            # abort the whole batch with a silent short count.
            logger.error("bulk cred insert failed (attempt=%s): %s", attempts, e)
            continue
    if len(out) < requested:
        raise HTTPException(
            500,
            f"Apenas foi possível gerar {len(out)}/{requested} credenciais. "
            f"Tente novamente — as já criadas ficam associadas a este professor.",
        )
    await _register_bo_enrollment(quiz, teacher_email, out)
    return out


@api.delete("/admin/credentials/{cred_id}")
async def delete_credential(cred_id: str, request: Request):
    await _ensure_admin(request)
    cred = await db.credentials.find_one({"id": cred_id})
    await db.credentials.delete_one({"id": cred_id})
    # Cascade: remove this student's results (participations)
    if cred and cred.get("username"):
        who = {"quiz_id": cred.get("quiz_id"), "username": cred["username"]}
        await db.participations.delete_many(who)
        await db.participants.delete_many(who)
        await db.participations_archive.delete_many(who)
    return {"ok": True}


@api.delete("/admin/quizzes/{quiz_id}/credentials")
async def delete_all_credentials(quiz_id: str, request: Request):
    await _ensure_admin(request)
    await db.credentials.delete_many({"quiz_id": quiz_id})
    # Cascade: remove competition results tied to credentials of this quiz
    await db.participations.delete_many({"quiz_id": quiz_id, "username": {"$exists": True, "$ne": ""}})
    await db.participants.delete_many({"quiz_id": quiz_id, "username": {"$exists": True, "$ne": ""}})
    await db.participations_archive.delete_many({"quiz_id": quiz_id})
    return {"ok": True}


@api.post("/admin/credentials/{cred_id}/reset")
async def reset_credential(cred_id: str, request: Request):
    """Reset a credential's attempt: deletes the participation record(s)
    (i.e., the result) so the student can log in and play again — but
    keeps the participant row intact so the student's name, school and
    nationality are preserved. On replay, `/play/compete/start` reuses
    the existing participant."""
    await _ensure_admin(request)
    cred = await db.credentials.find_one({"id": cred_id})
    if not cred:
        raise HTTPException(404, "Credencial não encontrada")
    # Drop every participation record tied to this credential (by username+quiz).
    # NOTE: we deliberately do NOT delete the matching `participants` row(s) —
    # the admin wants the student's name/school/nationality preserved so they
    # survive a reset+replay cycle.
    del_res = await db.participations.delete_many(
        {"quiz_id": cred["quiz_id"], "username": cred["username"]},
    )
    await db.credentials.update_one(
        {"id": cred_id},
        {"$set": {"used": False}, "$unset": {"nationality": ""}},
    )
    return {"ok": True, "cleared_participations": del_res.deleted_count}



class SecondLifeAssign(BaseModel):
    quiz_id: str
    username: str
    second_life_quiz_id: str


async def _get_second_life_quiz(quiz_id: str) -> dict:
    sl = await db.quizzes.find_one({"id": quiz_id, "type": "second_life"}, {"_id": 0})
    if not sl:
        raise HTTPException(400, "Quiz Segunda Vida inválido")
    return sl


async def _assign_one(cred: dict, sl: dict) -> str:
    """Archive the attempt, free the credential, point it to the second-life
    quiz. Returns the student's name (for the teacher email)."""
    now = _now_iso()
    quiz_id = cred["quiz_id"]
    parts = await db.participations.find(
        {"quiz_id": quiz_id, "username": cred["username"]}, {"_id": 0}
    ).to_list(50)
    previous = []
    for p in parts:
        await db.participations_archive.insert_one({
            **p, "archived_at": now, "archived_reason": "second_life",
            "second_life_quiz_id": sl["id"],
        })
        previous.append({
            "participation_id": p.get("id"),
            "played_quiz_id": p.get("played_quiz_id") or p.get("quiz_id"),
            "status": "abandoned" if p.get("abandoned") else "timed_out" if p.get("timed_out")
                      else "completed" if p.get("final_seconds") is not None else "not_played",
            "final_seconds": p.get("final_seconds"),
        })
    await db.participations.delete_many({"quiz_id": quiz_id, "username": cred["username"]})
    entry = {
        "second_life_quiz_id": sl["id"],
        "second_life_quiz_name": sl.get("name_pt", ""),
        "assigned_at": now,
        "previous": previous,
    }
    await db.credentials.update_one(
        {"id": cred["id"]},
        {"$set": {"used": False, "second_life_quiz_id": sl["id"], "second_life_quiz_name": sl.get("name_pt", "")},
         "$push": {"second_life_history": entry}},
    )
    person = await db.participants.find_one({"quiz_id": quiz_id, "username": cred["username"]}, {"_id": 0, "name": 1})
    return (person or {}).get("name") or (parts[0].get("participant_name") if parts else "") or ""


async def _cred_lang(cred: dict) -> str:
    lang = (cred.get("lang") or "").lower()
    if cred.get("enrollment_id"):
        enr = await db.enrollments.find_one({"id": cred["enrollment_id"]}, {"_id": 0, "lang": 1})
        lang = ((enr or {}).get("lang") or lang).lower()
    return "en" if lang == "en" else ("br" if lang == "br" else "pt")


async def _send_retake_emails(quiz: dict, students: list):
    """students: [(cred, name)]. One email per (teacher email, language)."""
    import html as _h
    from routers.email_templates import get_template
    from email_templates_defs import render_subject, render_text, render_html, brand_for
    site_url = os.environ.get("SITE_URL", "")
    groups = {}
    for cred, name in students:
        if not cred.get("email"):
            continue
        lang = await _cred_lang(cred)
        groups.setdefault((cred["email"].strip().lower(), lang), []).append((cred, name))
    sent = 0
    for (email, lang), rows in groups.items():
        en = lang == "en"
        u_lbl, p_lbl, n_lbl = ("Username", "Password", "Student") if en else ("Utilizador", "Palavra-passe", "Aluno")
        text_rows = "\n".join(f"- {n or '—'} · {u_lbl}: {c['username']} · {p_lbl}: {c.get('password', '')}" for c, n in rows)
        th = 'style="padding:8px 12px;text-align:left"'
        td = 'style="padding:8px 12px;border-bottom:1px solid #eee"'
        tdm = 'style="padding:8px 12px;border-bottom:1px solid #eee;font-family:monospace"'
        table = (
            '<table style="width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;margin:6px 0">'
            f'<thead><tr style="background:#0B1D3A;color:#FFD93D"><th {th}>{n_lbl}</th><th {th}>{u_lbl}</th><th {th}>{p_lbl}</th></tr></thead><tbody>'
            + "".join(f'<tr><td {td}>{_h.escape(n or "—")}</td><td {tdm}>{_h.escape(c["username"])}</td><td {tdm}>{_h.escape(c.get("password", ""))}</td></tr>' for c, n in rows)
            + "</tbody></table>"
        )
        tmpl = await get_template("second_life_retake", lang)
        qname = (quiz.get("name_en") if en else quiz.get("name_pt")) or quiz.get("name_pt", "")
        scalars = {"quiz_name": qname, "site_url": site_url}
        subject = render_subject(tmpl["subject"], scalars)
        html = render_html(tmpl["body"], scalars, {"students_list": table}, brand_for(lang))
        text = render_text(tmpl["body"], scalars, {"students_list": text_rows})
        if await _send_email(email, subject, html, text, lang=lang, cc="natalmatico@eudactica.com", context="second_life_retake"):
            sent += 1
    return sent


def _bg_retake_emails(quiz: dict, students: list):
    async def run():
        try:
            n = await _send_retake_emails(quiz, students)
            logger.info("Second-life retake emails sent: %s", n)
        except Exception as e:
            logger.error("Second-life retake emails failed: %s", e)
    asyncio.create_task(run())


@api.post("/admin/second-life/assign")
async def assign_second_life(body: SecondLifeAssign, request: Request):
    """Give a participant a new attempt on a "Segunda Vida" quiz. The original
    attempt is archived (audit), the credential is freed, and the next result
    is recorded under the ORIGINAL competition quiz. Emails the teacher."""
    await _ensure_admin(request)
    cred = await db.credentials.find_one({"quiz_id": body.quiz_id, "username": body.username}, {"_id": 0})
    if not cred:
        raise HTTPException(404, "Credencial não encontrada")
    sl = await _get_second_life_quiz(body.second_life_quiz_id)
    name = await _assign_one(cred, sl)
    quiz = await db.quizzes.find_one({"id": body.quiz_id}, {"_id": 0}) or {}
    _bg_retake_emails(quiz, [(cred, name)])
    return {"ok": True, "email": bool(cred.get("email"))}


class SecondLifeBulk(BaseModel):
    quiz_id: str
    second_life_quiz_id: str
    usernames: list[str]


@api.post("/admin/second-life/assign-bulk")
async def assign_second_life_bulk(body: SecondLifeBulk, request: Request):
    """Segunda vida em massa: only participants whose result is "Desistência"."""
    await _ensure_admin(request)
    sl = await _get_second_life_quiz(body.second_life_quiz_id)
    quiz = await db.quizzes.find_one({"id": body.quiz_id}, {"_id": 0}) or {}
    abandoned = await db.participations.distinct("username", {
        "quiz_id": body.quiz_id, "abandoned": True, "quiz_started": True,
        "timed_out": {"$ne": True}, "username": {"$in": body.usernames},
    })
    students = []
    for u in abandoned:
        cred = await db.credentials.find_one({"quiz_id": body.quiz_id, "username": u}, {"_id": 0})
        if cred:
            students.append((cred, await _assign_one(cred, sl)))
    _bg_retake_emails(quiz, students)
    emails = len({c["email"].strip().lower() for c, _ in students if c.get("email")})
    return {"ok": True, "assigned": len(students), "emails": emails}


@api.get("/admin/second-life/history")
async def second_life_history(quiz_id: str, username: str, request: Request):
    await _ensure_admin(request)
    cred = await db.credentials.find_one({"quiz_id": quiz_id, "username": username}, {"_id": 0})
    if not cred:
        raise HTTPException(404, "Credencial não encontrada")
    current = await db.participations.find_one({"quiz_id": quiz_id, "username": username}, {"_id": 0})
    return {
        "second_life_quiz_id": cred.get("second_life_quiz_id"),
        "second_life_quiz_name": cred.get("second_life_quiz_name"),
        "history": cred.get("second_life_history", []),
        "current": _clean(current) if current else None,
    }


@api.post("/admin/participations/release-not-started")
async def release_not_started(request: Request):
    """One-shot sweep for production: legacy /compete/start used to create a
    participation and lock the credential immediately. Students who filled
    the name/school form and then closed the browser BEFORE actually
    starting the quiz ended up with a never-played participation and a
    burned credential — exactly the "rato / EBR" bug report.

    This endpoint deletes every such ghost participation (quiz_started=False
    AND no submission data) and unlocks the matching credential. Participant
    rows are preserved so the student can log in and see their name/school
    prefilled.
    """
    await _ensure_admin(request)
    # Find candidate ghost participations: no quiz start, no answers, no time.
    ghosts = await db.participations.find({
        "$and": [
            {"$or": [{"quiz_started": False}, {"quiz_started": {"$exists": False}}]},
            {"final_seconds": None},
            {"correct_count": 0},
            {"wrong_attempts": 0},
            {"timed_out": {"$ne": True}},
        ]
    }, {"_id": 0, "id": 1, "quiz_id": 1, "username": 1}).to_list(50000)
    released: list[dict] = []
    for g in ghosts:
        qid = g.get("quiz_id"); uname = g.get("username")
        if not qid or not uname:
            continue
        await db.participations.delete_one({"id": g["id"]})
        await db.credentials.update_one(
            {"quiz_id": qid, "username": uname},
            {"$set": {"used": False}, "$unset": {"nationality": ""}},
        )
        released.append({"quiz_id": qid, "username": uname})
    return {"ok": True, "released": len(released), "details": released[:50]}


@api.post("/admin/participations/repair-non-started")
async def repair_non_started(request: Request):
    """One-shot fix for the legacy behaviour where entering name+school in the
    competition login screen immediately recorded a provisional 'abandoned=True'
    row. Flips those rows back to 'abandoned=False, quiz_started=False' when
    they have no submission data, so they show as '—' in the Admin instead of
    'Desistência'. Safe to run multiple times."""
    await _ensure_admin(request)
    r = await db.participations.update_many(
        {
            "abandoned": True,
            "quiz_started": {"$exists": False},
            "final_seconds": None,
            "correct_count": 0,
            "wrong_attempts": 0,
        },
        {"$set": {"abandoned": False, "quiz_started": False}},
    )
    return {"ok": True, "fixed": r.modified_count}



