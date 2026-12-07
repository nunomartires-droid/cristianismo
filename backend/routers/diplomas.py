"""Diploma generation: previews, student/teacher PDFs and PNGs, QR codes."""
import os
import re
from typing import Optional
from fastapi import Request, HTTPException, Response
from pydantic import BaseModel
from core import (
    api, db, _ensure_admin, logger,
    DIPLOMA_CATEGORIES, CATEGORY_DEFS,
)
from storage import get_object
from diploma import generate_diploma_pdf, generate_diplomas_pdf
from routers.settings import get_settings


async def _ranking_and_score(part: dict) -> tuple[int, int, int]:
    """Return (correct_count, ranking_position, ranking_total) for a participation.
    Completed participants rank by ascending final time; timed-out AND
    never-played (null final_seconds) ones always rank last so a stale pre-start
    row doesn't show up as "fastest" (RCA 03/12/2026: incomplete row with
    final_seconds=None was being coalesced to 0 and taking rank 1)."""
    quiz_id = part.get("quiz_id")
    # Only count rows that actually represent a played attempt (not abandoned
    # and with a final time) in the denominator — that way "1/22" means
    # "1 out of 22 who finished", never "1 out of 22 including never-played".
    total = await db.participations.count_documents({
        "quiz_id": quiz_id,
        "abandoned": {"$ne": True},
        "$or": [{"timed_out": True}, {"final_seconds": {"$ne": None}}],
    })
    completed_total = await db.participations.count_documents({
        "quiz_id": quiz_id, "timed_out": {"$ne": True}, "abandoned": {"$ne": True},
        "final_seconds": {"$ne": None},
    })
    if part.get("abandoned"):
        return int(part.get("correct_count", 0)), 0, total
    if part.get("timed_out"):
        return int(part.get("correct_count", 0)), completed_total + 1, total
    # Never-played rows (pre-start placeholder, Ctrl+Shift+R race): no final
    # time yet. Treat them as "last" so they don't inflate the ranking.
    if part.get("final_seconds") is None:
        return int(part.get("correct_count", 0)), max(total, 1), total
    final = float(part.get("final_seconds") or 0)
    better = await db.participations.count_documents(
        {"quiz_id": quiz_id, "timed_out": {"$ne": True}, "abandoned": {"$ne": True},
         "final_seconds": {"$lt": final, "$ne": None}}
    )
    return int(part.get("correct_count", 0)), better + 1, total


async def _quiz_avg_seconds(quiz_id: str) -> Optional[float]:
    """Average final time across participants who COMPLETED the quiz (excludes timed-out).
    Uses server-side aggregation to avoid transferring all rows under load."""
    cursor = db.participations.aggregate([
        {"$match": {"quiz_id": quiz_id, "timed_out": {"$ne": True}, "abandoned": {"$ne": True}}},
        {"$group": {"_id": None, "avg": {"$avg": "$final_seconds"}}},
    ])
    rows = await cursor.to_list(1)
    if rows and rows[0].get("avg") is not None:
        return round(float(rows[0]["avg"]), 1)
    return None


# Diploma categories (auto-assigned by classification)
def _diploma_category(part: dict, ranking: int, avg: Optional[float]) -> str:
    if part.get("timed_out"):
        return "timeout"
    if ranking <= 10:
        return "top10"
    if ranking <= 20:
        return "top20"
    if ranking <= 50:
        return "top50"
    final = float(part.get("final_seconds") or 0)
    if avg is not None and final < avg:
        return "above_avg"
    return "below_avg"


async def _diploma_style_for(category: str, settings_doc: dict, lang: str) -> dict:
    """Merge a category's diploma config over the global diploma settings."""
    cfg = await db.diploma_configs.find_one({"id": category}, {"_id": 0}) or {}

    def cat(field):
        return cfg.get(f"{field}_{lang}") or cfg.get(f"{field}_pt") or ""

    def glob(field):
        return settings_doc.get(f"diploma_{field}_{lang}") or settings_doc.get(f"diploma_{field}_pt", "")

    label = CATEGORY_DEFS.get(category, {}).get(lang if lang in ("pt", "en") else "pt", "")
    return {
        "title": cat("title") or glob("title"),
        "subtitle": cat("subtitle") or glob("subtitle") or label,
        "footer": cat("footer") or glob("footer"),
        "message": cat("message") or glob("message"),
        "text_color": cfg.get("text_color") or settings_doc.get("diploma_text_color", "#0B1D3A"),
        "template_path": cfg.get("template_path") or settings_doc.get("diploma_template_path", ""),
        "logo_path": cfg.get("logo_path", ""),
        "active": cfg.get("active", True),
    }


def _load_object_bytes(path: str):
    if not path:
        return None
    try:
        data, _ = get_object(path)
        return data
    except Exception:
        return None



def _diploma_qr(quiz_id: str, settings_doc: dict, lang: str) -> tuple[str, str]:
    """Public-ranking QR target URL + localized caption for the diploma."""
    site = (os.environ.get("SITE_URL", "") or "").rstrip("/")
    url = f"{site}/results?quiz={quiz_id}" if (site and quiz_id) else ""
    default_cap = "Vê o ranking" if lang != "en" else "See the ranking"
    cap = settings_doc.get(f"diploma_qr_caption_{lang}") or settings_doc.get("diploma_qr_caption_pt") or default_cap
    return url, cap


async def _build_diploma(participation_id: str, lang: str = "pt") -> tuple[bytes, str, str]:
    part = await db.participations.find_one({"id": participation_id})
    if not part:
        raise HTTPException(404, "Participation not found")
    quiz = await db.quizzes.find_one({"id": part["quiz_id"]})
    settings_doc = await get_settings()
    quiz_name = (quiz.get("name_en") if lang == "en" else (quiz.get("name_br") or quiz.get("name_pt"))) if quiz else ""
    score, ranking, ranking_total = await _ranking_and_score(part)
    avg = await _quiz_avg_seconds(part["quiz_id"])
    category = _diploma_category(part, ranking, avg)
    style = await _diploma_style_for(category, settings_doc, lang)
    tpl_bytes = _load_object_bytes(style["template_path"])
    logo_bytes = _load_object_bytes(style["logo_path"])
    is_timeout = bool(part.get("timed_out"))
    qr_url, qr_caption = _diploma_qr(part["quiz_id"], settings_doc, lang)
    pdf = generate_diploma_pdf(
        tpl_bytes,
        name=part.get("participant_name", ""),
        final_seconds=None if is_timeout else float(part.get("final_seconds", 0)),
        school=part.get("school", ""),
        quiz_name=quiz_name,
        lang=lang,
        text_color=style["text_color"],
        title=style["title"],
        subtitle=style["subtitle"],
        footer=style["footer"],
        ranking=None if is_timeout else ranking,
        ranking_total=ranking_total,
        custom_text=style["message"],
        layout=settings_doc.get("diploma_layout") or {},
        avg_seconds=avg,
        logo_bytes=logo_bytes,
        qr_url=qr_url,
        qr_caption=qr_caption,
    )
    return pdf, part.get("participant_name", "diploma"), part.get("email", "")


@api.get("/diploma/preview")
async def preview_diploma(lang: str = "pt", category: str = "top10"):
    """Generate a sample diploma for a given category with current settings."""
    settings_doc = await get_settings()
    if category not in DIPLOMA_CATEGORIES:
        category = "top10"
    style = await _diploma_style_for(category, settings_doc, lang)
    tpl_bytes = _load_object_bytes(style["template_path"])
    logo_bytes = _load_object_bytes(style["logo_path"])
    sample_name = "Maria João Silva" if lang != "en" else "Mary Jane Smith"
    sample_school = "EB1 de Exemplo" if lang != "en" else "Sample School"
    sample_quiz = "Concurso de Natal 2026" if lang != "en" else "Xmas Contest 2026"
    is_timeout = category == "timeout"
    sample_rank = {"top10": 3, "top20": 15, "top50": 33, "above_avg": 60, "below_avg": 75, "timeout": 88}.get(category, 3)
    qr_url, qr_caption = _diploma_qr("preview", settings_doc, lang)
    pdf = generate_diploma_pdf(
        tpl_bytes,
        name=sample_name,
        final_seconds=None if is_timeout else 42.5,
        school=sample_school,
        quiz_name=sample_quiz,
        lang=lang,
        text_color=style["text_color"],
        title=style["title"],
        subtitle=style["subtitle"],
        footer=style["footer"],
        ranking=None if is_timeout else sample_rank,
        ranking_total=120,
        custom_text=style["message"],
        layout=settings_doc.get("diploma_layout") or {},
        avg_seconds=48.0,
        logo_bytes=logo_bytes,
        qr_url=qr_url,
        qr_caption=qr_caption,
    )
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": 'inline; filename="diploma-preview.pdf"'})


class StudentDiplomaReq(BaseModel):
    username: str
    password: str


class TeacherDiplomaReq(BaseModel):
    email: str


@api.get("/diploma/{participation_id}")
async def get_diploma(participation_id: str, lang: str = "pt"):
    # Legacy URL kept alive so shared / emailed links continue to work.
    # The old diploma engine was retired — always serve the v2 diploma.
    from routers.diplomas_v2 import user_download  # local import to avoid cycle
    return await user_download(participation_id, lang=lang)


def _pdf_first_page_to_png(pdf_bytes: bytes, zoom: float = 2.0) -> bytes:
    """Render the first page of a PDF to PNG bytes using PyMuPDF."""
    import fitz  # PyMuPDF
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page = doc.load_page(0)
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
    png = pix.tobytes("png")
    doc.close()
    return png


@api.get("/diploma/{participation_id}/image")
async def get_diploma_image(participation_id: str, lang: str = "pt"):
    """Shareable PNG version of a diploma (for WhatsApp / social)."""
    pdf, name, _ = await _build_diploma(participation_id, lang)
    png = _pdf_first_page_to_png(pdf)
    return Response(content=png, media_type="image/png",
                    headers={"Content-Disposition": f'inline; filename="diploma-{name}.png"'})


@api.get("/diploma/{participation_id}/info")
async def get_diploma_info(participation_id: str, lang: str = "pt"):
    """Public meta for the diploma share/view page."""
    part = await db.participations.find_one({"id": participation_id})
    if not part:
        raise HTTPException(404, "Not found")
    quiz = await db.quizzes.find_one({"id": part["quiz_id"]})
    quiz_name = (quiz.get("name_en") if lang == "en" else (quiz.get("name_br") or quiz.get("name_pt"))) if quiz else ""
    score, ranking, ranking_total = await _ranking_and_score(part)
    return {
        "name": part.get("participant_name", ""),
        "school": part.get("school", ""),
        "quiz_name": quiz_name,
        "final_seconds": float(part.get("final_seconds", 0)),
        "score": score,
        "ranking": ranking,
        "ranking_total": ranking_total,
    }


async def _ensure_diplomas_available(lang: str = "pt"):
    from routers.diplomas_v2 import diplomas_enabled
    s = await get_settings()
    if not await diplomas_enabled():
        msg = s.get(f"diploma_unavailable_message_{lang}") or s.get("diploma_unavailable_message_pt", "") \
            or ("Diploma indisponível. Volta mais tarde!" if lang != "en" else "Diploma unavailable. Come back later!")
        raise HTTPException(403, msg)


@api.post("/diploma/student/lookup")
async def student_diploma_lookup(body: StudentDiplomaReq, lang: str = "pt"):
    """Validate student credentials and return their participation id for sharing."""
    await _ensure_diplomas_available(lang)
    username = (body.username or "").strip()
    password = (body.password or "").strip()
    cred = await db.credentials.find_one({"username": username, "password": password})
    if not cred:
        raise HTTPException(401, "Credenciais inválidas" if lang != "en" else "Invalid credentials")
    part = await db.participations.find_one({"username": username}, sort=[("submitted_at", -1)])
    if not part:
        raise HTTPException(404, "Ainda não concluíste nenhum concurso." if lang != "en"
                            else "You have not completed any contest yet.")
    return {"participation_id": part["id"], "name": part.get("participant_name", "")}


@api.post("/diploma/student")
async def student_diploma(body: StudentDiplomaReq, lang: str = "pt"):
    """Req 26: a student fetches their own diploma with username + password."""
    await _ensure_diplomas_available(lang)
    username = (body.username or "").strip()
    password = (body.password or "").strip()
    cred = await db.credentials.find_one({"username": username, "password": password})
    if not cred:
        raise HTTPException(401, "Credenciais inválidas" if lang != "en" else "Invalid credentials")
    part = await db.participations.find_one(
        {"username": username}, sort=[("submitted_at", -1)]
    )
    if not part:
        raise HTTPException(404, "Ainda não concluíste nenhum concurso." if lang != "en"
                            else "You have not completed any contest yet.")
    pdf, name, _ = await _build_diploma(part["id"], lang)
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="diploma-{name}.pdf"'})


async def _teacher_v2_pdf_bytes(email: str, lang: str) -> tuple[bytes, list[dict]]:
    """Render ALL of a teacher's students using the **v2** diploma pipeline and
    merge them into a single multi-page PDF. Keeps bulk downloads identical to
    the single-student `/diploma-v2/{id}` download (same template, overlay,
    OFFICIAL seal, Eudactica footer and admin-configured fields).

    Returns `(pdf_bytes, per_page_meta)` where `per_page_meta` carries the
    per-page name/tier so the PNG-ZIP endpoint can name files consistently.
    """
    from routers.diplomas_v2 import render_participation_pdf
    import fitz  # PyMuPDF
    teacher_email = (email or "").strip().lower()
    if not teacher_email or "@" not in teacher_email:
        raise HTTPException(400, "Email inválido" if lang != "en" else "Invalid email")
    creds = await db.credentials.find({"email": teacher_email}, {"_id": 0}).to_list(5000)
    if not creds:
        raise HTTPException(404, "Nenhuma turma encontrada para este email." if lang != "en"
                            else "No class found for this email.")
    usernames = list({c.get("username") for c in creds if c.get("username")})
    parts = await db.participations.find(
        {"username": {"$in": usernames}}, {"_id": 0}
    ).sort("submitted_at", -1).to_list(5000)
    # Keep latest participation per student so a retry doesn't duplicate pages.
    latest: dict = {}
    for p in parts:
        u = p.get("username")
        if u and u not in latest:
            latest[u] = p
    if not latest:
        raise HTTPException(404, "Ainda não há diplomas (nenhum aluno concluiu o concurso)." if lang != "en"
                            else "No diplomas yet (no student has completed the contest).")
    # Order: fastest first, then timed-out at the bottom (same order teachers
    # already expect from the legacy endpoint).
    completed = sorted(
        [p for p in latest.values() if not p.get("timed_out") and p.get("final_seconds") is not None],
        key=lambda x: float(x.get("final_seconds") or 0),
    )
    timed = [p for p in latest.values() if p.get("timed_out") and not p.get("abandoned")]
    ordered = completed + timed
    merged = fitz.open()
    meta: list[dict] = []
    for p in ordered:
        try:
            pdf, safe_name, tier = await render_participation_pdf(p, lang, force=True)
        except HTTPException:
            # A single bad participation shouldn't fail the whole batch.
            continue
        try:
            one = fitz.open(stream=pdf, filetype="pdf")
            merged.insert_pdf(one)
            one.close()
        except Exception as e:
            logger.warning("skip merge for participation %s: %s", p.get("id"), e)
            continue
        meta.append({"name": safe_name, "tier": tier})
    if merged.page_count == 0:
        merged.close()
        raise HTTPException(500, "Não foi possível gerar diplomas para esta turma.")
    out = merged.tobytes(garbage=3, deflate=True)
    merged.close()
    return out, meta


@api.post("/diploma/teacher")
async def teacher_diplomas(body: TeacherDiplomaReq, lang: str = "pt"):
    """Req 27: a teacher fetches a single merged PDF with all their students' diplomas."""
    pdf, _ = await _teacher_v2_pdf_bytes(body.email, lang)
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": 'inline; filename="diplomas-turma.pdf"'})


@api.get("/diploma/teacher/pdf")
async def teacher_diplomas_pdf(email: str, lang: str = "pt"):
    """Direct-download merged PDF (used by an <a download> link, avoids popup blockers)."""
    pdf, _ = await _teacher_v2_pdf_bytes(email, lang)
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="diplomas-turma.pdf"'})


@api.get("/diploma/teacher/png")
async def teacher_diplomas_png(email: str, lang: str = "pt"):
    """All diplomas as PNGs, bundled in a ZIP (one image per student)."""
    import io, zipfile
    import fitz  # PyMuPDF
    pdf, meta = await _teacher_v2_pdf_bytes(email, lang)
    doc = fitz.open(stream=pdf, filetype="pdf")
    buf = io.BytesIO()
    used = set()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for i in range(doc.page_count):
            pix = doc.load_page(i).get_pixmap(matrix=fitz.Matrix(2.0, 2.0))
            raw = (meta[i]["name"] if i < len(meta) else f"diploma-{i+1}")
            safe = re.sub(r"[^A-Za-z0-9_-]+", "_", (raw or f"diploma-{i+1}")).strip("_") or f"diploma-{i+1}"
            fname = f"{i+1:02d}-{safe}.png"
            if fname in used:
                fname = f"{i+1:02d}-{safe}-{i}.png"
            used.add(fname)
            z.writestr(fname, pix.tobytes("png"))
    doc.close()
    return Response(content=buf.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="diplomas-turma-png.zip"'})


@api.post("/diploma/teacher/check")
async def teacher_diplomas_check(body: TeacherDiplomaReq, lang: str = "pt"):
    """Lightweight JSON validation before the binary PDF download (availability + email + has diplomas)."""
    await _ensure_diplomas_available(lang)
    teacher_email = (body.email or "").strip().lower()
    if not teacher_email or "@" not in teacher_email:
        raise HTTPException(400, "Email inválido" if lang != "en" else "Invalid email")
    creds = await db.credentials.find({"email": teacher_email}, {"_id": 0}).to_list(5000)
    if not creds:
        raise HTTPException(404, "Nenhuma turma encontrada para este email." if lang != "en"
                            else "No class found for this email.")
    usernames = list({c.get("username") for c in creds if c.get("username")})
    count = await db.participations.count_documents({"username": {"$in": usernames}}) if usernames else 0
    if not count:
        raise HTTPException(404, "Ainda não há diplomas (nenhum aluno concluiu o concurso)." if lang != "en"
                            else "No diplomas yet (no student has completed the contest).")
    return {"ok": True}



@api.post("/admin/quizzes/{quiz_id}/send-diplomas")
async def admin_send_diplomas(quiz_id: str, request: Request, lang: str = "pt"):
    await _ensure_admin(request)
    sent, failed, skipped = 0, 0, 0
    cursor = db.participations.find({"quiz_id": quiz_id}, {"_id": 0}).limit(2000)
    async for p in cursor:
        if not p.get("email"):
            skipped += 1
            continue
        try:
            pdf, name, email = await _build_diploma(p["id"], lang)
        except Exception:
            failed += 1
            continue
        # Send via SMTP with attachment
        from email.message import EmailMessage
        import smtplib, ssl, os
        cfg_user = os.environ.get("SMTP_EN_USER" if lang == "en" else "SMTP_PT_USER")
        cfg_pass = os.environ.get("SMTP_EN_PASS" if lang == "en" else "SMTP_PT_PASS")
        cfg_from = os.environ.get("SMTP_EN_FROM" if lang == "en" else "SMTP_PT_FROM")
        host = os.environ.get("SMTP_HOST")
        port = int(os.environ.get("SMTP_PORT", "465"))
        import brand as _brand
        subject = ("Your " + _brand.brand("en") + " diploma" if lang == "en" else _brand.apply("O teu diploma NATALMÁTICO", lang))
        body = ("Congratulations! Your diploma is attached." if lang == "en" else "Parabéns! O teu diploma está em anexo.")
        msg = EmailMessage()
        msg["From"] = cfg_from or cfg_user
        msg["To"] = email
        msg["Subject"] = subject
        msg.set_content(body)
        msg.add_attachment(pdf, maintype="application", subtype="pdf", filename=f"diploma-{name}.pdf")
        try:
            with smtplib.SMTP_SSL(host, port, context=ssl.create_default_context(), timeout=30) as s:
                s.login(cfg_user, cfg_pass)
                s.send_message(msg)
            sent += 1
        except Exception as e:
            logger.error(f"Diploma send failed: {e}")
            failed += 1
    return {"sent": sent, "failed": failed, "skipped_no_email": skipped}


