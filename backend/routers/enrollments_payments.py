"""Class enrollments + online payments (Stripe, PayPal, Ifthenpay).

Enrollments and payments are kept together because they are mutually
dependent (pricing helpers + credential fulfilment).
"""
import os
import asyncio
import re
import uuid
from typing import Optional, Dict
from fastapi import Request, HTTPException, Response, BackgroundTasks
from payment_config import pc, flag
from pydantic import BaseModel
from core import api, db, _ensure_admin, _gen_id, _now_iso, _clean, _send_email, logger
from email_service import enrollment_confirmation_email_html, class_credentials_email_html
from models import EnrollmentConfigUpdate, EnrollmentSubmit, FormConfigUpdate
from routers.settings import get_settings
from routers.credentials import _gen_unique_credential, _ensure_credentials_for_enrollment, list_credentials


import brand as _brand
CONFIRMATION_CC = os.environ.get("ENROLLMENT_CC_EMAIL", "natalmatico@eudactica.com")


async def _active_competition_quiz() -> Optional[dict]:
    return await db.quizzes.find_one(
        {"type": "competition", "active": True}, {"_id": 0}, sort=[("order", 1)]
    )


# ---- Configurable forms (enrollment, and future forms) -----------------------
FORM_DEFAULTS = {
    "enrollment": {
        "title_pt": "Inscrever a Minha Turma",
        "title_en": "Enroll My Class",
        "title_br": "Inscrever a Minha Turma",
        "subtitle_pt": "Este formulário apenas deve ser preenchido por professores.",
        "subtitle_en": "This registration form must be completed by a teacher.",
        "subtitle_br": "Este formulário apenas deve ser preenchido por professores.",
        "success_pt": "Inscrição enviada! Verifique a sua caixa de correio.",
        "success_en": "Enrollment sent! Please check your inbox.",
        "success_br": "Inscrição enviada! Verifique a sua caixa de correio.",
        "fields": [],
    },
}


async def _get_form(key: str) -> dict:
    """Return a form config, seeding defaults (and migrating legacy extra_fields) on first use."""
    doc = await db.forms.find_one({"key": key}, {"_id": 0})
    if doc:
        return doc
    base = {"key": key, **FORM_DEFAULTS.get(key, {
        "title_pt": "", "title_en": "", "title_br": "",
        "subtitle_pt": "", "subtitle_en": "", "subtitle_br": "",
        "success_pt": "", "success_en": "", "success_br": "", "fields": [],
    })}
    if key == "enrollment":
        legacy = await db.enrollment_config.find_one({"id": "global"}, {"_id": 0})
        if legacy and legacy.get("extra_fields"):
            base["fields"] = legacy["extra_fields"]
    await db.forms.update_one({"key": key}, {"$set": base}, upsert=True)
    return base


@api.get("/admin/forms/{key}")
async def admin_get_form(key: str, request: Request):
    await _ensure_admin(request)
    return await _get_form(key)


@api.put("/admin/forms/{key}")
async def admin_update_form(key: str, body: FormConfigUpdate, request: Request):
    await _ensure_admin(request)
    data = body.model_dump()
    data["key"] = key
    await db.forms.update_one({"key": key}, {"$set": data}, upsert=True)
    return data


@api.get("/enrollment/config")
async def enrollment_config_public(lang: str = "pt"):
    form = await _get_form("enrollment")
    extra_fields = form.get("fields", [])
    lg = (lang or "pt").lower()
    suf = "en" if lg == "en" else ("br" if lg == "br" else "pt")

    def loc(base):
        return form.get(f"{base}_{suf}") or form.get(f"{base}_pt") or ""
    quizzes = await db.quizzes.find(
        {"type": "competition", "active": True}, {"_id": 0}
    ).sort("order", 1).to_list(200)
    settings_doc = await get_settings()
    quiz_opts = []
    for q in quizzes:
        price, currency = _effective_price(q, lang, settings_doc)
        quiz_opts.append({
            "id": q["id"], "name_pt": q.get("name_pt", ""),
            "name_en": q.get("name_en", ""), "name_br": q.get("name_br", ""),
            "price": price, "currency": currency,
            "currency_symbol": CURRENCY_SYMBOLS.get(currency, currency.upper()),
        })
    return {
        "extra_fields": extra_fields,
        "title": loc("title"),
        "subtitle": loc("subtitle"),
        "success_message": loc("success"),
        "open": len(quiz_opts) > 0,
        "quizzes": quiz_opts,
    }


@api.post("/enrollment/submit")
async def enrollment_submit(body: EnrollmentSubmit):
    raw = [(it.quiz_id, it.num_students) for it in body.items if int(it.num_students or 0) > 0]
    if not raw and not body.items:
        q = (await db.quizzes.find_one({"id": body.quiz_id, "type": "competition", "active": True}, {"_id": 0})
             if body.quiz_id else await _active_competition_quiz())
        if not q:
            raise HTTPException(400, "As inscrições não estão abertas de momento")
        raw = [(q["id"], body.num_students or 1)]
    if not raw:
        raise HTTPException(400, "Indique o número de alunos em pelo menos uma categoria")
    if not body.teacher_name.strip() or not body.teacher_email.strip() or not body.school.strip():
        raise HTTPException(400, "Campos obrigatórios em falta")
    items, seen = [], set()
    for qid, n in raw:
        if qid in seen:
            continue
        seen.add(qid)
        quiz = await db.quizzes.find_one({"id": qid, "type": "competition", "active": True}, {"_id": 0})
        if not quiz:
            raise HTTPException(400, "Uma das categorias escolhidas já não está disponível")
        items.append((quiz, max(1, min(int(n), 300))))
    teacher_email = body.teacher_email.strip().lower()
    class_name = body.class_name.strip() or body.school.strip()
    group_id = _gen_id() if len(items) > 1 else None
    created = []
    # Enrollment docs are inserted BEFORE credential generation so a submission
    # is never lost; any credential shortfall can be repaired by the admin.
    for quiz, n in items:
        enrollment_id = _gen_id()
        seq = await db.enrollments.count_documents({"quiz_id": quiz["id"]}) + 1
        base = re.sub(r"[^A-Za-z0-9]", "", quiz.get("name_pt", "") or "") or "Quiz"
        doc = {
            "id": enrollment_id,
            "code": f"{base}-{seq:03d}",
            "group_id": group_id,
            "teacher_name": body.teacher_name.strip(),
            "teacher_email": teacher_email,
            "school": body.school.strip(),
            "class_name": class_name,
            "country": (body.country or "Portugal").strip(),
            "num_students": n,
            "quiz_id": quiz["id"],
            "quiz_name_pt": quiz.get("name_pt", ""),
            "quiz_name_en": quiz.get("name_en", ""),
            "quiz_name_br": quiz.get("name_br", ""),
            "extra": body.extra or {},
            "credential_ids": [],
            "credentials_generated_count": 0,
            "lang": (body.lang or "pt").lower(),
            "payment_confirmed": False,
            "payment_confirmed_at": None,
            "credentials_sent": False,
            "credentials_sent_at": None,
            "created_at": _now_iso(),
        }
        await db.enrollments.insert_one(doc)
        actual_count, cred_docs = await _ensure_credentials_for_enrollment(enrollment_id, quiz["id"], teacher_email, n)
        await db.enrollments.update_one(
            {"id": enrollment_id},
            {"$set": {"credential_ids": [c["id"] for c in cred_docs], "credentials_generated_count": actual_count}},
        )
        if actual_count < n:
            logger.error("Enrollment %s (code=%s) created with %s/%s credentials — needs repair.",
                         enrollment_id, doc["code"], actual_count, n)
        created.append((doc, quiz))
    primary = created[0][0]

    async def _bg_send_confirmation():
        try:
            lang = "en" if (body.lang or "pt").lower() == "en" else "pt"
            pay_lang = (body.lang or "pt").lower()
            site_url = os.environ.get("SITE_URL", "")
            settings_doc = await get_settings()
            total_n, total_amount, currency, names = 0, 0.0, "eur", []
            for d, q in created:
                price, currency = _effective_price(q, pay_lang, settings_doc)
                total_n += d["num_students"]
                total_amount += price * d["num_students"]
                nm = q.get("name_en") if lang == "en" else (q.get("name_br") if pay_lang == "br" and q.get("name_br") else q.get("name_pt"))
                names.append(f"{nm} ({d['num_students']})" if len(created) > 1 else (nm or ""))
            unit_price = round(total_amount / total_n, 2) if total_n else 0
            payment_url = f"{site_url.rstrip('/')}/enroll/payment/{primary['id']}" if site_url else ""
            code = " · ".join(d["code"] for d, _ in created)
            from routers.email_templates import get_template
            tmpl = await get_template("enrollment_confirmation", lang)
            subject, html, text = enrollment_confirmation_email_html(
                lang, primary["teacher_name"], class_name, " · ".join(names), code, total_n, site_url,
                price=unit_price, currency=currency,
                payment_instructions=settings_doc.get(f"payment_instructions_{pay_lang}", "") or settings_doc.get("payment_instructions_pt", ""),
                payment_url=payment_url, tmpl=tmpl,
            )
            await _send_email(primary["teacher_email"], subject, html, text, lang=lang, cc=(tmpl or {}).get("cc", ""), context="enrollment_confirmation")
        except Exception as e:
            logger.error("Enrollment confirmation email failed: %s", e)
    asyncio.create_task(_bg_send_confirmation())
    return {
        "ok": True,
        "id": primary["id"],
        "code": primary["code"],
        "group_id": group_id,
        "enrollments": [{"id": d["id"], "code": d["code"], "quiz_id": d["quiz_id"], "num_students": d["num_students"]} for d, _ in created],
    }


@api.get("/admin/enrollment/config")
async def admin_enrollment_config(request: Request):
    await _ensure_admin(request)
    cfg = await db.enrollment_config.find_one({"id": "global"}, {"_id": 0})
    return {"extra_fields": cfg.get("extra_fields", []) if cfg else []}


@api.put("/admin/enrollment/config")
async def admin_update_enrollment_config(body: EnrollmentConfigUpdate, request: Request):
    await _ensure_admin(request)
    fields = [f.model_dump() for f in body.extra_fields]
    await db.enrollment_config.update_one(
        {"id": "global"}, {"$set": {"id": "global", "extra_fields": fields}}, upsert=True
    )
    return {"extra_fields": fields}


@api.get("/admin/enrollments")
async def admin_list_enrollments(request: Request):
    await _ensure_admin(request)
    items = await db.enrollments.find({}, {"_id": 0}).sort("created_at", -1).to_list(5000)
    cleaned = [_clean(d) for d in items]
    # Attach latest payment transaction per enrollment (one row per enrollment)
    enr_ids = [e.get("id") for e in cleaned if e.get("id")]
    txs = await db.payment_transactions.find(
        {"enrollment_id": {"$in": enr_ids}}, {"_id": 0}
    ).sort("created_at", -1).to_list(5000)
    latest_by_enr: Dict[str, dict] = {}
    paid_by_enr: Dict[str, dict] = {}
    for t in txs:
        eid = t.get("enrollment_id")
        if not eid:
            continue
        latest_by_enr.setdefault(eid, t)
        if t.get("payment_status") == "paid":
            paid_by_enr.setdefault(eid, t)
    # Real-time credential counts so any shortfall (needs repair) is visible.
    # One aggregation vs 5000 find_one's.
    pipeline = [
        {"$match": {"enrollment_id": {"$in": enr_ids}}},
        {"$group": {"_id": "$enrollment_id", "n": {"$sum": 1}}},
    ]
    counts = {d["_id"]: d["n"] async for d in db.credentials.aggregate(pipeline)}
    for e in cleaned:
        eid = e.get("id")
        # Prefer a paid tx so the admin sees the real amount/method/doc_ref
        tx = paid_by_enr.get(eid) or latest_by_enr.get(eid)
        if tx:
            e["latest_payment"] = {
                "id": tx.get("id"),
                "provider": tx.get("provider"),
                "payment_status": tx.get("payment_status"),
                "amount": tx.get("amount"),
                "currency": tx.get("currency"),
                "doc_ref": tx.get("doc_ref", ""),
                "reference": tx.get("reference", ""),
                "entity": tx.get("entity", ""),
                "terminal": tx.get("terminal", ""),
                "transaction_id": tx.get("transaction_id", ""),
                "created_at": tx.get("created_at"),
            }
        else:
            e["latest_payment"] = None
        actual = int(counts.get(eid, 0) or 0)
        target = int(e.get("num_students", 0) or 0)
        e["credentials_actual_count"] = actual
        e["credentials_needs_repair"] = bool(target > 0 and actual < target)
    return cleaned


@api.post("/admin/enrollments/{enrollment_id}/confirm-payment")
async def admin_confirm_payment(enrollment_id: str, request: Request):
    await _ensure_admin(request)
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    await db.enrollments.update_many(
        {"id": {"$in": [e["id"] for e in await _group_enrollments(enr)]}},
        {"$set": {
            "payment_confirmed": True,
            "payment_confirmed_at": _now_iso(),
            "payment_method": enr.get("payment_method") or "manual",
        }},
    )
    # Credentials are intentionally NOT sent automatically — the admin uses
    # the "Enviar credenciais" action to deliver them manually.
    return {"ok": True, "credentials_sent": bool(enr.get("credentials_sent"))}


async def _do_send_enrollment_credentials(enrollment_id: str, lang: str = "pt", site_url: Optional[str] = None) -> dict:
    """Send the class credentials email for an enrollment. Shared by admin + payment flows."""
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    creds = await db.credentials.find({"enrollment_id": enrollment_id}, {"_id": 0}).to_list(2000)
    if not creds:
        raise HTTPException(400, "Sem credenciais associadas a esta inscrição")
    quiz_name = enr.get("quiz_name_en") if lang == "en" else (enr.get("quiz_name_br") or enr.get("quiz_name_pt"))
    target_url = site_url or os.environ.get("SITE_URL", "")
    from routers.email_templates import get_template
    tmpl = await get_template("class_credentials", lang)
    subject, html, text = class_credentials_email_html(
        lang, enr.get("teacher_name", ""), enr.get("class_name", ""), quiz_name or "", target_url, creds, enr.get("code", ""), tmpl=tmpl
    )
    ok = await _send_email(enr["teacher_email"], subject, html, text, lang=lang, context="enrollment_credentials")
    if ok:
        await db.enrollments.update_one(
            {"id": enrollment_id},
            {"$set": {"credentials_sent": True, "credentials_sent_at": _now_iso()}},
        )
    else:
        # Rollback the optimistic flag set by the admin endpoint so the UI
        # shows the enrollment as NOT sent again (and can be retried).
        await db.enrollments.update_one(
            {"id": enrollment_id},
            {"$set": {"credentials_sent": False},
             "$unset": {"credentials_sent_at": ""}},
        )
    return {"ok": ok, "count": len(creds)}


@api.post("/admin/enrollments/{enrollment_id}/send-credentials")
async def admin_send_enrollment_credentials(
    enrollment_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    lang: str = "pt",
    site_url: Optional[str] = None,
):
    await _ensure_admin(request)
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    if not enr.get("payment_confirmed"):
        raise HTTPException(400, "Confirme o pagamento antes de enviar as credenciais")
    cred_count = await db.credentials.count_documents({"enrollment_id": enrollment_id})
    if cred_count == 0:
        raise HTTPException(400, "Sem credenciais associadas a esta inscrição")
    # Optimistically mark as sent BEFORE scheduling the background task so the
    # admin UI reflects the action immediately. If the SMTP delivery later
    # fails completely, the background handler flips the flag back to False.
    await db.enrollments.update_one(
        {"id": enrollment_id},
        {"$set": {"credentials_sent": True, "credentials_sent_at": _now_iso()}},
    )
    background_tasks.add_task(_do_send_enrollment_credentials, enrollment_id, lang, site_url)
    return {"ok": True, "queued": True, "count": cred_count}


@api.delete("/admin/enrollments")
async def admin_delete_all_enrollments(request: Request):
    await _ensure_admin(request)
    creds = await db.credentials.find(
        {"enrollment_id": {"$ne": None}}, {"_id": 0, "username": 1, "quiz_id": 1}
    ).to_list(100000)
    by_quiz: dict = {}
    for c in creds:
        if c.get("username"):
            by_quiz.setdefault(c.get("quiz_id"), []).append(c["username"])
    for qid, users in by_quiz.items():
        await db.participations.delete_many({"quiz_id": qid, "username": {"$in": users}})
    await db.credentials.delete_many({"enrollment_id": {"$ne": None}})
    res = await db.enrollments.delete_many({})
    return {"ok": True, "deleted": res.deleted_count}


@api.delete("/admin/enrollments/{enrollment_id}")
async def admin_delete_enrollment(enrollment_id: str, request: Request):
    await _ensure_admin(request)
    enr = await db.enrollments.find_one({"id": enrollment_id}, {"_id": 0})
    creds = await db.credentials.find(
        {"enrollment_id": enrollment_id}, {"_id": 0, "username": 1}
    ).to_list(5000)
    usernames = [c.get("username") for c in creds if c.get("username")]
    await db.credentials.delete_many({"enrollment_id": enrollment_id})
    # Cascade: remove results of this class' students
    if enr and usernames:
        await db.participations.delete_many(
            {"quiz_id": enr.get("quiz_id"), "username": {"$in": usernames}}
        )
    await db.enrollments.delete_one({"id": enrollment_id})
    return {"ok": True}


class IdsReq(BaseModel):
    ids: list[str] = []


@api.post("/admin/enrollments/delete-bulk")
async def admin_delete_enrollments_bulk(body: IdsReq, request: Request):
    await _ensure_admin(request)
    if not body.ids:
        return {"ok": True, "deleted": 0}
    enrs = await db.enrollments.find({"id": {"$in": body.ids}}, {"_id": 0}).to_list(100000)
    creds = await db.credentials.find(
        {"enrollment_id": {"$in": body.ids}}, {"_id": 0, "username": 1, "quiz_id": 1}
    ).to_list(100000)
    by_quiz: dict = {}
    for c in creds:
        if c.get("username"):
            by_quiz.setdefault(c.get("quiz_id"), []).append(c["username"])
    for qid, users in by_quiz.items():
        await db.participations.delete_many({"quiz_id": qid, "username": {"$in": users}})
    await db.credentials.delete_many({"enrollment_id": {"$in": body.ids}})
    res = await db.enrollments.delete_many({"id": {"$in": body.ids}})
    return {"ok": True, "deleted": res.deleted_count}


@api.post("/admin/enrollments/{enrollment_id}/regenerate-credentials")
async def admin_regenerate_credentials(enrollment_id: str, request: Request):
    """Self-healing: ensure this enrollment has exactly `num_students`
    credentials. Only creates the missing ones; existing credentials and
    their usage/results are preserved."""
    await _ensure_admin(request)
    enr = await db.enrollments.find_one({"id": enrollment_id}, {"_id": 0})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    n = int(enr.get("num_students", 0) or 0)
    if n <= 0:
        return {"ok": True, "generated": 0, "target": 0}
    actual, cred_docs = await _ensure_credentials_for_enrollment(
        enrollment_id, enr["quiz_id"], enr.get("teacher_email", ""), n
    )
    cred_ids = [c["id"] for c in cred_docs]
    await db.enrollments.update_one(
        {"id": enrollment_id},
        {"$set": {"credential_ids": cred_ids, "credentials_generated_count": actual}},
    )
    return {"ok": True, "generated": actual, "target": n, "added": actual - (n - len(cred_docs))}


@api.post("/admin/enrollments/repair-credentials")
async def admin_repair_credentials_bulk(request: Request):
    """Scan ALL enrollments and top up any whose actual credential count is
    below `num_students`. Returns a per-enrollment report. Safe to re-run."""
    await _ensure_admin(request)
    enrs = await db.enrollments.find({}, {"_id": 0}).to_list(10000)
    report: list[dict] = []
    fixed = 0
    for e in enrs:
        n = int(e.get("num_students", 0) or 0)
        if n <= 0:
            continue
        have = await db.credentials.count_documents({"enrollment_id": e["id"]})
        if have >= n:
            continue
        actual, cred_docs = await _ensure_credentials_for_enrollment(
            e["id"], e["quiz_id"], e.get("teacher_email", ""), n
        )
        cred_ids = [c["id"] for c in cred_docs]
        await db.enrollments.update_one(
            {"id": e["id"]},
            {"$set": {"credential_ids": cred_ids, "credentials_generated_count": actual}},
        )
        report.append({
            "id": e["id"],
            "code": e.get("code", ""),
            "teacher_email": e.get("teacher_email", ""),
            "num_students": n,
            "before": have,
            "after": actual,
        })
        if actual > have:
            fixed += 1
    return {"ok": True, "repaired_enrollments": fixed, "details": report}



@api.get("/admin/enrollments/export")
async def admin_export_enrollments(request: Request):
    await _ensure_admin(request)
    import io
    from openpyxl import Workbook
    items = await db.enrollments.find({}, {"_id": 0}).sort("created_at", -1).to_list(5000)
    wb = Workbook()
    ws = wb.active
    ws.title = "Inscrições"
    headers = ["Código", "Data", "Professor", "Email", "Escola", "Turma", "Nº Alunos", "Concurso", "Pagamento", "Envio"]
    ws.append(headers)
    for e in items:
        ws.append([
            e.get("code", ""),
            (e.get("created_at") or "")[:19].replace("T", " "),
            e.get("teacher_name", ""),
            e.get("teacher_email", ""),
            e.get("school", ""),
            e.get("class_name", ""),
            e.get("num_students", 0),
            e.get("quiz_name_pt", ""),
            "Confirmado" if e.get("payment_confirmed") else "Pendente",
            "Enviado" if e.get("credentials_sent") else "Não enviado",
        ])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return Response(
        content=buf.read(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="inscricoes.xlsx"'},
    )


# ============= PAYMENTS (Stripe) =============

from emergentintegrations.payments.stripe.checkout import (
    StripeCheckout, CheckoutSessionRequest,
)


CURRENCY_SYMBOLS = {"eur": "€", "brl": "R$", "gbp": "£", "usd": "$"}


def _lang_price_currency(lang: str, settings_doc: dict) -> tuple[float, str]:
    """Per-student global price + currency configured for a given site language.
    Falls back to legacy eur/gbp fields when the new per-language fields are unset."""
    s = settings_doc or {}
    lg = (lang or "pt").lower()
    if lg == "br":
        cur = (s.get("enrollment_currency_br") or "brl").lower()
        price = s.get("enrollment_price_br")
    elif lg == "en":
        cur = (s.get("enrollment_currency_en") or "gbp").lower()
        price = s.get("enrollment_price_en")
        if price is None:
            price = s.get("enrollment_price_gbp")
    else:
        cur = (s.get("enrollment_currency_pt") or "eur").lower()
        price = s.get("enrollment_price_pt")
        if price is None:
            price = s.get("enrollment_price_eur")
    return round(float(price or 0), 2), cur


def _effective_price(quiz: dict, lang: str, settings_doc: dict) -> tuple[float, str]:
    """Per-student price + currency for a language. A per-quiz price (legacy EUR/GBP)
    overrides the global default only when it matches the language's currency."""
    price, cur = _lang_price_currency(lang, settings_doc)
    qkey = {"eur": "price_eur", "gbp": "price_gbp"}.get(cur)
    if qkey:
        qp = float((quiz or {}).get(qkey, 0) or 0)
        if qp > 0:
            price = qp
    return round(price, 2), cur


async def _enrollment_amount(quiz: dict, num_students: int, lang: str) -> tuple[float, str]:
    """Server-side amount + currency = per-student price × students (never trusted from frontend)."""
    settings_doc = await get_settings()
    price, cur = _effective_price(quiz, lang, settings_doc)
    return round(price * max(1, int(num_students or 0)), 2), cur


async def _group_enrollments(enr: dict) -> list:
    if enr.get("group_id"):
        docs = await db.enrollments.find({"group_id": enr["group_id"]}, {"_id": 0}).sort("created_at", 1).to_list(100)
        if docs:
            return docs
    return [enr]


async def _group_amount(enr: dict, lang: str) -> tuple[float, str]:
    """Total to pay for an enrollment and every enrollment submitted with it."""
    total, cur = 0.0, "eur"
    for e in await _group_enrollments(enr):
        quiz = await db.quizzes.find_one({"id": e.get("quiz_id")}, {"_id": 0}) or {}
        amount, cur = await _enrollment_amount(quiz, e.get("num_students", 0), lang)
        total += amount
    return round(total, 2), cur


@api.get("/enrollment/{enrollment_id}/payment-info")
async def enrollment_payment_info(enrollment_id: str, lang: str = "pt"):
    enr = await db.enrollments.find_one({"id": enrollment_id}, {"_id": 0})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    settings_doc = await get_settings()
    group = await _group_enrollments(enr)
    items, total, n, price, currency = [], 0.0, 0, 0.0, "eur"
    for e in group:
        quiz = await db.quizzes.find_one({"id": e.get("quiz_id")}, {"_id": 0}) or {}
        price, currency = _effective_price(quiz, lang, settings_doc)
        en = int(e.get("num_students", 0))
        n += en
        total += price * en
        items.append({"id": e["id"], "code": e.get("code", ""), "num_students": en, "price": price,
                      "quiz_name_pt": e.get("quiz_name_pt", ""), "quiz_name_en": e.get("quiz_name_en", ""),
                      "quiz_name_br": e.get("quiz_name_br", "")})
    lg = (lang or "pt").lower()
    instr_key = {"br": "payment_instructions_br", "en": "payment_instructions_en"}.get(lg, "payment_instructions_pt")
    instructions = settings_doc.get(instr_key) or settings_doc.get("payment_instructions_pt", "")
    return {
        "id": enr["id"],
        "code": " · ".join(i["code"] for i in items),
        "teacher_name": enr.get("teacher_name", ""),
        "class_name": enr.get("class_name", ""),
        "school": enr.get("school", ""),
        "country": enr.get("country", ""),
        "quiz_name_pt": " · ".join(i["quiz_name_pt"] for i in items),
        "quiz_name_en": " · ".join(i["quiz_name_en"] for i in items),
        "quiz_name_br": " · ".join(i["quiz_name_br"] or i["quiz_name_pt"] for i in items),
        "items": items,
        "num_students": n,
        "price": round(total / n, 2) if n else price,
        "currency": currency,
        "currency_symbol": CURRENCY_SYMBOLS.get(currency, currency.upper()),
        "amount": round(total, 2),
        "payment_confirmed": all(bool(e.get("payment_confirmed")) for e in group),
        "credentials_sent": bool(enr.get("credentials_sent")),
        "payment_method": enr.get("payment_method", ""),
        "payment_instructions": instructions,
    }


class CheckoutReq(BaseModel):
    origin_url: str
    currency: str = "eur"
    lang: str = "pt"


def _safe_origin(origin_url: str) -> str:
    """Only allow the configured site origin or emergent preview domains; else fall back to SITE_URL.
    Prevents open-redirect via attacker-supplied origin_url on the Stripe success/cancel URLs."""
    from urllib.parse import urlparse
    site = os.environ.get("SITE_URL", "")
    try:
        oh = urlparse(origin_url)
        sh = urlparse(site)
        if oh.scheme in ("http", "https") and oh.netloc and (
            oh.netloc == sh.netloc
            or oh.netloc.endswith(".emergentagent.com")
            or oh.netloc.endswith(".emergent.host")
        ):
            return f"{oh.scheme}://{oh.netloc}"
    except Exception:
        pass
    return site.rstrip("/")


@api.post("/payments/enrollment/{enrollment_id}/checkout")
async def create_enrollment_checkout(enrollment_id: str, body: CheckoutReq, request: Request):
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    if enr.get("payment_confirmed"):
        raise HTTPException(400, "Esta inscrição já foi paga.")
    amount, currency = await _group_amount(enr, body.lang)
    if amount <= 0:
        raise HTTPException(400, "Este concurso não tem preço definido para este idioma.")
    host_url = str(request.base_url)
    webhook_url = f"{host_url.rstrip('/')}/api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=await pc("stripe_api_key"), webhook_url=webhook_url)
    origin = _safe_origin(body.origin_url)
    success_url = f"{origin}/enroll/payment/{enrollment_id}?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{origin}/enroll/payment/{enrollment_id}"
    metadata = {"enrollment_id": enrollment_id, "type": "enrollment", "lang": body.lang}
    req = CheckoutSessionRequest(
        amount=float(amount), currency=currency,
        success_url=success_url, cancel_url=cancel_url, metadata=metadata,
    )
    session = await stripe_checkout.create_checkout_session(req)
    await db.payment_transactions.insert_one({
        "id": _gen_id(),
        "enrollment_id": enrollment_id,
        "provider": "stripe",
        "session_id": session.session_id,
        "amount": float(amount),
        "currency": currency,
        "metadata": metadata,
        "status": "initiated",
        "payment_status": "pending",
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
    })
    return {"url": session.url, "session_id": session.session_id}


async def _fulfil_enrollment_payment(enrollment_id: str, provider: str, lang: str = "pt"):
    """Idempotently mark an enrollment paid. Credentials are NO LONGER sent automatically —
    the admin must click "Enviar credenciais" after reviewing the payment."""
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr:
        return
    ids = [e["id"] for e in await _group_enrollments(enr) if not e.get("payment_confirmed")]
    if ids:
        await db.enrollments.update_many(
            {"id": {"$in": ids}},
            {"$set": {"payment_confirmed": True, "payment_confirmed_at": _now_iso(), "payment_method": provider}},
        )


async def _process_paid_session(session_id: str, payment_status: str, status: str):
    """Idempotently mark a Stripe transaction paid and trigger enrollment fulfilment."""
    tx = await db.payment_transactions.find_one({"session_id": session_id})
    if not tx:
        return
    already_paid = tx.get("payment_status") == "paid"
    await db.payment_transactions.update_one(
        {"session_id": session_id},
        {"$set": {"status": status, "payment_status": payment_status, "updated_at": _now_iso()}},
    )
    if payment_status == "paid" and not already_paid:
        lang = (tx.get("metadata") or {}).get("lang", "pt")
        await _fulfil_enrollment_payment(tx.get("enrollment_id"), tx.get("provider", "stripe"), lang)


@api.get("/payments/status/{session_id}")
async def payment_status(session_id: str, request: Request):
    host_url = str(request.base_url)
    webhook_url = f"{host_url.rstrip('/')}/api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=await pc("stripe_api_key"), webhook_url=webhook_url)
    cs = await stripe_checkout.get_checkout_status(session_id)
    await _process_paid_session(session_id, cs.payment_status, cs.status)
    return {"status": cs.status, "payment_status": cs.payment_status,
            "amount_total": cs.amount_total, "currency": cs.currency}


@api.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    body = await request.body()
    sig = request.headers.get("Stripe-Signature")
    stripe_checkout = StripeCheckout(api_key=await pc("stripe_api_key"), webhook_url="")
    try:
        event = await stripe_checkout.handle_webhook(body, sig)
    except Exception as e:
        logger.error("Stripe webhook error: %s", e)
        raise HTTPException(400, "Invalid webhook")
    if event.session_id:
        await _process_paid_session(event.session_id, event.payment_status, "complete")
    return {"received": True}


# ============= PAYMENTS (PayPal) =============

import httpx


async def _paypal_base() -> str:
    return "https://api-m.paypal.com" if await flag("paypal_mode") == "live" else "https://api-m.sandbox.paypal.com"


async def _paypal_token() -> str:
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(
            f"{await _paypal_base()}/v1/oauth2/token",
            auth=(await pc("paypal_client_id"), await pc("paypal_secret")),
            data={"grant_type": "client_credentials"},
            headers={"Accept": "application/json"},
        )
        r.raise_for_status()
        return r.json()["access_token"]


class PaypalCreateReq(BaseModel):
    origin_url: str
    currency: str = "eur"
    lang: str = "pt"


@api.post("/payments/enrollment/{enrollment_id}/paypal/create-order")
async def paypal_create_order(enrollment_id: str, body: PaypalCreateReq):
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    if enr.get("payment_confirmed"):
        raise HTTPException(400, "Esta inscrição já foi paga.")
    amount, cur = await _group_amount(enr, body.lang)
    currency = cur.upper()
    if amount <= 0:
        raise HTTPException(400, "Este concurso não tem preço definido para este idioma.")
    origin = _safe_origin(body.origin_url)
    token = await _paypal_token()
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(
            f"{await _paypal_base()}/v2/checkout/orders",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json={
                "intent": "CAPTURE",
                "purchase_units": [{
                    "reference_id": enrollment_id,
                    "amount": {"currency_code": currency, "value": f"{amount:.2f}"},
                    "description": f"{enr.get('quiz_name_pt', 'Concurso')} - {enr.get('class_name', '')}",
                }],
                "application_context": {
                    "brand_name": _brand.ascii_brand()[:127],
                    "user_action": "PAY_NOW",
                    "return_url": f"{origin}/enroll/payment/{enrollment_id}",
                    "cancel_url": f"{origin}/enroll/payment/{enrollment_id}",
                },
            },
        )
    if r.status_code not in (200, 201):
        logger.error("PayPal create order failed: %s %s", r.status_code, r.text)
        raise HTTPException(502, "Não foi possível iniciar o pagamento PayPal.")
    data = r.json()
    approve = next((l["href"] for l in data.get("links", []) if l.get("rel") == "approve"), None)
    await db.payment_transactions.insert_one({
        "id": _gen_id(), "enrollment_id": enrollment_id, "provider": "paypal",
        "session_id": data["id"], "amount": float(amount), "currency": currency.lower(),
        "metadata": {"lang": body.lang}, "status": "initiated", "payment_status": "pending",
        "created_at": _now_iso(), "updated_at": _now_iso(),
    })
    return {"order_id": data["id"], "approve_url": approve}


@api.post("/payments/enrollment/{enrollment_id}/paypal/capture/{order_id}")
async def paypal_capture(enrollment_id: str, order_id: str):
    tx = await db.payment_transactions.find_one({"session_id": order_id, "enrollment_id": enrollment_id})
    if not tx:
        raise HTTPException(404, "Transação não encontrada")
    token = await _paypal_token()
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(
            f"{await _paypal_base()}/v2/checkout/orders/{order_id}/capture",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
    data = r.json() if r.content else {}
    completed = data.get("status") == "COMPLETED"
    await db.payment_transactions.update_one(
        {"session_id": order_id},
        {"$set": {"status": data.get("status", "unknown"),
                  "payment_status": "paid" if completed else "failed", "updated_at": _now_iso()}},
    )
    if completed and tx.get("payment_status") != "paid":
        await _fulfil_enrollment_payment(enrollment_id, "paypal", (tx.get("metadata") or {}).get("lang", "pt"))
    return {"status": data.get("status", "unknown"), "paid": completed}


# ============= PAYMENTS (Ifthenpay: MB WAY, Multibanco) =============

def _ifthenpay_order_id() -> str:
    """Short numeric order id (<=15 chars) required by Ifthenpay."""
    return str(uuid.uuid4().int)[:12]


class MbwayReq(BaseModel):
    mobile: str
    lang: str = "pt"


@api.post("/payments/enrollment/{enrollment_id}/ifthenpay/mbway")
async def ifthenpay_mbway_create(enrollment_id: str, body: MbwayReq):
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    if (enr.get("country") or "").strip().lower() != "portugal":
        raise HTTPException(400, "MB WAY apenas disponível para inscrições de Portugal.")
    if enr.get("payment_confirmed"):
        raise HTTPException(400, "Esta inscrição já foi paga.")
    amount, cur = await _group_amount(enr, "pt")
    if cur != "eur":
        raise HTTPException(400, "MB WAY só está disponível em EUR.")
    if amount <= 0:
        raise HTTPException(400, "Este concurso não tem preço definido em EUR.")
    order_id = _ifthenpay_order_id()
    # Strict 3s outbound budget. The RCA of the 27/11 16:40 p95 alert (p95
    # 2213ms) showed this exact POST averaging ~2.2s because the Ifthenpay
    # SPG endpoint is intermittently slow. If we can't open the payment in
    # 3s we fail fast — the user can retry — rather than hold the worker.
    async with httpx.AsyncClient(timeout=3.0) as client:
        try:
            r = await client.post(
                "https://api.ifthenpay.com/spg/payment/mbway",
                json={
                    "mbWayKey": await pc("ifthenpay_mbway_key"),
                    "orderId": order_id,
                    "amount": f"{amount:.2f}",
                    "mobileNumber": body.mobile.strip(),
                    "email": enr.get("teacher_email", ""),
                    "description": f"{_brand.ascii_brand()} {enr.get('class_name', '')}"[:100],
                },
            )
        except (httpx.TimeoutException, httpx.HTTPError) as e:
            logger.warning("ifthenpay mbway create timeout/error: %s", e)
            raise HTTPException(504, "O operador MB WAY demorou a responder. Tente novamente dentro de alguns segundos.")
    data = r.json() if r.content else {}
    request_id = data.get("RequestId")
    if not request_id or str(data.get("Status")) not in ("000", "0"):
        logger.error("Ifthenpay MBWAY failed: %s %s", r.status_code, r.text)
        raise HTTPException(502, data.get("Message") or "Não foi possível iniciar o MB WAY.")
    await db.payment_transactions.insert_one({
        "id": _gen_id(), "enrollment_id": enrollment_id, "provider": "mbway",
        "session_id": request_id, "ifthenpay_order_id": order_id,
        "amount": float(amount), "currency": "eur",
        "metadata": {"lang": body.lang}, "status": "pending", "payment_status": "pending",
        "created_at": _now_iso(), "updated_at": _now_iso(),
    })
    return {"request_id": request_id, "message": data.get("Message", "Pending")}


_MBWAY_STATUS_CACHE: dict = {}   # request_id -> (ts, {paid, status, message})
# Raised from 2.0s to 5.0s after RCA of the 30/11 15:54 p95 alert: the frontend
# polls MB WAY every ~2s, which with a 2s cache meant one upstream Ifthenpay
# hit per poll and a steady-state 1–1.4s per call dragging p95 above 1200ms.
# The payment is finalised through the `/webhook/ifthenpay` callback (DB path
# below), so we can safely poll upstream less aggressively.
_MBWAY_STATUS_TTL = 5.0
_PIX_STATUS_CACHE: dict = {}
_PIX_STATUS_TTL = 5.0


@api.get("/payments/ifthenpay/mbway/status/{request_id}")
async def ifthenpay_mbway_status(request_id: str):
    tx = await db.payment_transactions.find_one({"session_id": request_id, "provider": "mbway"})
    if not tx:
        raise HTTPException(404, "Transação não encontrada")
    # DB-first short-circuit: once the Ifthenpay callback (`/webhook/ifthenpay`)
    # has flagged this transaction as paid, every subsequent poll can be served
    # straight from Mongo without hitting the upstream API. This is what breaks
    # the ~1–1.4s per-poll floor that was keeping the p95 above the alert line.
    if tx.get("payment_status") == "paid":
        cached = {"paid": True, "status": "000", "message": "paid"}
        _MBWAY_STATUS_CACHE[request_id] = (0.0, cached)
        return cached
    # Short-TTL cache so the frontend's aggressive polling (every ~2s) does
    # not hit the external Ifthenpay API more than once per TTL window.
    # Once we've seen `paid=True` we cache it forever (payment is final).
    import time as _t
    hit = _MBWAY_STATUS_CACHE.get(request_id)
    if hit and (hit[1].get("paid") or (_t.monotonic() - hit[0] < _MBWAY_STATUS_TTL)):
        return hit[1]
    # Tight 3s timeout: ifthenpay normally answers in <500ms. 3s tolerates a
    # hiccup without blocking a worker for several seconds under load.
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            r = await client.get(
                "https://api.ifthenpay.com/spg/payment/mbway/status",
                params={"mbWayKey": await pc("ifthenpay_mbway_key"), "requestId": request_id},
            )
        data = r.json() if r.content else {}
    except (httpx.TimeoutException, httpx.HTTPError) as e:
        # If ifthenpay is slow, degrade gracefully: tell the frontend "still
        # pending" without raising, so its poll loop simply tries again.
        logger.warning("ifthenpay mbway status upstream slow/error (%s): %s", request_id, e)
        return {"paid": False, "status": "", "message": "pending"}
    status_code = str(data.get("Status", ""))
    paid = status_code == "000"
    await db.payment_transactions.update_one(
        {"session_id": request_id}, {"$set": {"payment_status": "paid" if paid else "pending", "updated_at": _now_iso()}}
    )
    if paid and tx.get("payment_status") != "paid":
        await _fulfil_enrollment_payment(tx["enrollment_id"], "mbway", (tx.get("metadata") or {}).get("lang", "pt"))
    result = {"paid": paid, "status": status_code, "message": data.get("Message", "")}
    _MBWAY_STATUS_CACHE[request_id] = (_t.monotonic(), result)
    return result


@api.post("/payments/enrollment/{enrollment_id}/ifthenpay/multibanco")
async def ifthenpay_multibanco_create(enrollment_id: str, lang: str = "pt"):
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    if (enr.get("country") or "").strip().lower() != "portugal":
        raise HTTPException(400, "Multibanco apenas disponível para inscrições de Portugal.")
    if enr.get("payment_confirmed"):
        raise HTTPException(400, "Esta inscrição já foi paga.")
    amount, cur = await _group_amount(enr, "pt")
    if cur != "eur":
        raise HTTPException(400, "Multibanco só está disponível em EUR.")
    if amount <= 0:
        raise HTTPException(400, "Este concurso não tem preço definido em EUR.")
    order_id = _ifthenpay_order_id()
    # Strict 3s outbound budget — see MB WAY create for rationale.
    async with httpx.AsyncClient(timeout=3.0) as client:
        try:
            r = await client.post(
                "https://ifthenpay.com/api/multibanco/reference/init",
                json={
                    "mbKey": await pc("ifthenpay_mb_key"),
                    "orderId": order_id,
                    "amount": f"{amount:.2f}",
                    "description": f"{_brand.ascii_brand()} {enr.get('class_name', '')}"[:100],
                    "expiryDays": 5,
                },
            )
        except (httpx.TimeoutException, httpx.HTTPError) as e:
            logger.warning("ifthenpay multibanco create timeout/error: %s", e)
            raise HTTPException(504, "O gateway Multibanco demorou a responder. Tente novamente.")
    data = r.json() if r.content else {}
    entity, reference = data.get("Entity"), data.get("Reference")
    if not (entity and reference):
        logger.error("Ifthenpay Multibanco failed: %s %s", r.status_code, r.text)
        raise HTTPException(502, data.get("Message") or "Não foi possível gerar a referência Multibanco.")
    await db.payment_transactions.insert_one({
        "id": _gen_id(), "enrollment_id": enrollment_id, "provider": "multibanco",
        "session_id": data.get("RequestId", order_id), "ifthenpay_order_id": order_id,
        "entity": entity, "reference": reference, "amount": float(amount), "currency": "eur",
        "metadata": {"lang": lang}, "status": "pending", "payment_status": "pending",
        "created_at": _now_iso(), "updated_at": _now_iso(),
    })
    return {"entity": entity, "reference": reference, "amount": f"{amount:.2f}"}


# ============= PAYMENTS (Ifthenpay: PIX — Brazil / BRL) =============

class PixReq(BaseModel):
    cpf: str
    mobile: str = ""
    name: str = ""
    email: str = ""
    lang: str = "br"


@api.post("/payments/enrollment/{enrollment_id}/ifthenpay/pix")
async def ifthenpay_pix_create(enrollment_id: str, body: PixReq):
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    if enr.get("payment_confirmed"):
        raise HTTPException(400, "Esta inscrição já foi paga.")
    if not (body.cpf or "").strip():
        raise HTTPException(400, "Indique o CPF do pagador.")
    amount, cur = await _group_amount(enr, body.lang)
    if cur != "brl":
        raise HTTPException(400, "PIX só está disponível em BRL (versão Brasil).")
    if amount <= 0:
        raise HTTPException(400, "Este concurso não tem preço definido em BRL.")
    order_id = _ifthenpay_order_id()
    key = await pc("ifthenpay_pix_key")
    site = os.environ.get("SITE_URL", "").rstrip("/")
    redirect = f"{site}/enroll/payment/{enrollment_id}" if site else "https://natalmatico.pt/status"
    payload = {
        "orderId": order_id,
        "amount": f"{amount:.2f}",
        "redirectUrl": redirect,
        "description": f"{_brand.ascii_brand()} {enr.get('class_name', '')}"[:100],
        "customerName": (body.name or enr.get("teacher_name", "") or "Cliente")[:150],
        "customerCpf": body.cpf.strip()[:20],
        "customerEmail": (body.email or enr.get("teacher_email", "") or "sem@email.com")[:250],
        "customerPhone": (body.mobile or "").strip()[:20],
    }
    async with httpx.AsyncClient(timeout=3.0) as client:
        try:
            r = await client.post(
                f"https://api.ifthenpay.com/pix/init/{key}",
                json=payload, headers={"accept": "application/json"},
            )
        except (httpx.TimeoutException, httpx.HTTPError) as e:
            logger.warning("ifthenpay pix init timeout/error: %s", e)
            raise HTTPException(504, "O gateway PIX demorou a responder. Tente novamente.")
    data = r.json() if r.content else {}
    if str(data.get("status")) != "0" or not data.get("qrCodeValue"):
        logger.error("Ifthenpay PIX init failed: %s %s", r.status_code, r.text)
        raise HTTPException(400, (data.get("message") or "Não foi possível gerar o PIX.") + " (Verifique a PIX KEY da Ifthenpay.)")
    await db.payment_transactions.insert_one({
        "id": _gen_id(), "enrollment_id": enrollment_id, "provider": "pix",
        "session_id": data.get("requestId", order_id), "ifthenpay_order_id": order_id,
        "qr_code_value": data.get("qrCodeValue", ""), "payment_url": data.get("paymentUrl", ""),
        "amount": float(amount), "currency": "brl",
        "metadata": {"lang": body.lang}, "status": "pending", "payment_status": "pending",
        "created_at": _now_iso(), "updated_at": _now_iso(),
    })
    return {
        "order_id": order_id,
        "qr_code_value": data.get("qrCodeValue", ""),
        "payment_url": data.get("paymentUrl", ""),
        "amount": f"{amount:.2f}",
    }


@api.get("/payments/ifthenpay/pix/status/{order_id}")
async def ifthenpay_pix_status(order_id: str):
    tx = await db.payment_transactions.find_one({"ifthenpay_order_id": order_id, "provider": "pix"})
    if not tx:
        raise HTTPException(404, "Transação não encontrada")
    # DB-first: serve "paid" instantly if the Ifthenpay callback already set it.
    if tx.get("payment_status") == "paid":
        result = {"paid": True}
        _PIX_STATUS_CACHE[order_id] = (0.0, result)
        return result
    # Short-TTL cache so aggressive polling doesn't hammer ifthenpay.
    import time as _t
    hit = _PIX_STATUS_CACHE.get(order_id)
    if hit and (hit[1].get("paid") or (_t.monotonic() - hit[0] < _PIX_STATUS_TTL)):
        return hit[1]
    # Primary confirmation: the read-only 'List of Payments' (backoffice) used for all
    # Ifthenpay methods. Also try the dedicated PIX status endpoint as a best-effort.
    paid = await _ifthenpay_is_paid(tx)
    if not paid:
        try:
            key = await pc("ifthenpay_pix_key")
            async with httpx.AsyncClient(timeout=3.0) as client:
                r = await client.get(
                    "https://api.ifthenpay.com/pix/payment/status/",
                    params={"pix_key": key, "order_id": order_id}, headers={"accept": "application/json"},
                )
            data = r.json() if r.content else {}
            msg = str(data.get("Message", data.get("message", ""))).lower()
            if (data.get("PaymentDate") or data.get("paymentDate")) or ("paid" in msg) or ("success" in msg):
                paid = True
        except (httpx.TimeoutException, httpx.HTTPError) as e:
            # Treat upstream slowness as "still pending"; the frontend will poll again.
            logger.warning("ifthenpay pix status upstream slow/error (%s): %s", order_id, e)
    if paid and tx.get("payment_status") != "paid":
        await db.payment_transactions.update_one(
            {"id": tx["id"]}, {"$set": {"payment_status": "paid", "status": "complete", "updated_at": _now_iso()}}
        )
        await _fulfil_enrollment_payment(tx["enrollment_id"], "pix", (tx.get("metadata") or {}).get("lang", "br"))
    result = {"paid": paid}
    _PIX_STATUS_CACHE[order_id] = (_t.monotonic(), result)
    return result



@api.get("/webhook/ifthenpay")
async def ifthenpay_callback(request: Request):
    params = dict(request.query_params)
    anti = await pc("ifthenpay_antiphishing_key")
    key = params.get("key") or params.get("chave")
    if not anti or key != anti:
        logger.warning("Ifthenpay callback rejected (anti-phishing mismatch). params=%s", list(params.keys()))
        raise HTTPException(403, "Invalid key")
    # Ifthenpay sends different param names depending on plugin/method (EN or PT)
    order_id = params.get("orderId") or params.get("orderid") or params.get("id")
    reference = params.get("reference") or params.get("referencia")
    tx = None
    if order_id:
        tx = await db.payment_transactions.find_one({"ifthenpay_order_id": order_id})
    if not tx and reference:
        tx = await db.payment_transactions.find_one({"reference": reference})
    if not tx:
        logger.info("Ifthenpay callback: no matching tx (orderId=%s ref=%s)", order_id, reference)
        return {"status": "ignored"}
    if tx.get("payment_status") != "paid":
        await db.payment_transactions.update_one(
            {"id": tx["id"]}, {"$set": {"payment_status": "paid", "status": "complete", "updated_at": _now_iso()}}
        )
        await _fulfil_enrollment_payment(tx["enrollment_id"], tx.get("provider", "ifthenpay"),
                                         (tx.get("metadata") or {}).get("lang", "pt"))
    return {"status": "ok"}


# ----- Ifthenpay payment polling (no callback required) -----

async def _ifthenpay_lookup(tx: dict) -> Optional[dict]:
    """Query Ifthenpay 'List of Payments' (read-only) and return the matching paid row
    (dict with raw provider fields) or None if not yet paid / lookup failed. Replaces the
    previous boolean helper so callers can also extract Terminal / TransactionId."""
    bo_key = await pc("ifthenpay_backoffice_key")
    if not bo_key:
        return None
    payload = {"boKey": bo_key}
    if tx.get("reference"):
        payload["reference"] = tx["reference"]
    elif tx.get("ifthenpay_order_id"):
        payload["orderId"] = tx["ifthenpay_order_id"]
    else:
        return None
    try:
        # Tight 3s budget: this helper is on the request-path for /payments/.../status
        # polls. The full-scan "List of Payments" response is small; we fail fast
        # rather than let a slow Ifthenpay roundtrip pile up workers.
        async with httpx.AsyncClient(timeout=3.0) as client:
            r = await client.post("https://api.ifthenpay.com/v2/payments/read", json=payload)
        rows = r.json() if r.content else []
        if not isinstance(rows, list):
            rows = rows.get("payments") or rows.get("Data") or rows.get("data") or []
        for row in rows:
            if row.get("paymentDate") or row.get("PaymentDate"):
                return row
    except Exception as e:
        logger.error("Ifthenpay read error: %s", e)
    return None


async def _ifthenpay_is_paid(tx: dict) -> bool:
    """Backwards-compat boolean wrapper around _ifthenpay_lookup."""
    return (await _ifthenpay_lookup(tx)) is not None


def _row_terminal(row: dict) -> str:
    return (row.get("terminal") or row.get("Terminal") or row.get("TerminalId")
            or row.get("terminalId") or "")


def _row_tx_id(row: dict) -> str:
    return (row.get("transactionId") or row.get("TransactionId")
            or row.get("transaction_id") or row.get("Id") or row.get("id") or "")


async def _expire_stuck_transactions() -> int:
    """Terminate reconciliation of transactions older than STUCK_MAX_AGE_DAYS.
    Prevents the sync loop from re-polling the same stale rows forever
    (RCA from 2026-10-30: 28/57 txs stuck pending re-polled across 24 h)."""
    from datetime import datetime, timedelta, timezone
    max_age_days = int(os.environ.get("PAYMENT_STUCK_MAX_AGE_DAYS", "7"))
    cutoff = (datetime.now(timezone.utc) - timedelta(days=max_age_days)).isoformat()
    res = await db.payment_transactions.update_many(
        {
            "payment_status": {"$in": ["pending", "initiated"]},
            "created_at": {"$lt": cutoff},
            "status": {"$ne": "expired"},
        },
        {"$set": {"status": "expired", "payment_status": "expired", "updated_at": _now_iso()}},
    )
    if res.modified_count:
        logger.info("Expired %d stuck payment transactions older than %dd", res.modified_count, max_age_days)
    return res.modified_count


async def _sync_stripe_payments() -> int:
    """Reconcile pending Stripe transactions against Stripe (safety net when the
    webhook never arrives or the buyer doesn't return to the success page).
    Returns count newly fulfilled."""
    if not await pc("stripe_api_key"):
        return 0
    try:
        stripe_checkout = StripeCheckout(api_key=await pc("stripe_api_key"), webhook_url="")
    except Exception as e:
        logger.error("Stripe sync: init failed: %s", e)
        return 0
    pending = await db.payment_transactions.find(
        {"provider": "stripe",
         "payment_status": {"$nin": ["paid", "expired", "unpaid"]},
         "status": {"$ne": "expired"}}
    ).sort("created_at", -1).to_list(30)
    fulfilled = 0
    for tx in pending:
        sid = tx.get("session_id")
        if not sid:
            continue
        try:
            cs = await stripe_checkout.get_checkout_status(sid)
        except Exception as e:
            msg = str(e)
            # 404 / resource_missing: the session no longer exists at Stripe
            # (test id, deleted, or expired beyond their retention). Mark the tx
            # as expired so the sync loop stops re-fetching it every 5 minutes.
            if "No such checkout" in msg or "resource_missing" in msg or "404" in msg:
                await db.payment_transactions.update_one(
                    {"id": tx["id"]},
                    {"$set": {"status": "expired", "payment_status": "expired",
                              "updated_at": _now_iso()}},
                )
                logger.info("Stripe sync: expired tx %s (session gone at Stripe)", tx["id"])
            else:
                logger.warning("Stripe sync: status fetch failed for %s: %s", sid, e)
            continue
        already_paid = tx.get("payment_status") == "paid"
        await db.payment_transactions.update_one(
            {"session_id": sid},
            {"$set": {"status": cs.status, "payment_status": cs.payment_status, "updated_at": _now_iso()}},
        )
        if cs.payment_status == "paid" and not already_paid:
            await _fulfil_enrollment_payment(
                tx.get("enrollment_id"), "stripe", (tx.get("metadata") or {}).get("lang", "pt")
            )
            fulfilled += 1
    return fulfilled


async def _sync_ifthenpay_payments() -> int:
    """Mark pending Multibanco/MB WAY/PIX transactions as paid if Ifthenpay confirms them.
    Also enriches already-paid transactions missing Terminal / Transaction ID. Returns count newly fulfilled."""
    if not await pc("ifthenpay_backoffice_key"):
        return 0
    # Keep each cycle short: 30 recent-pending + 15 old paid-missing-terminal
    # (so one sync tick never blocks a worker for seconds under peak load).
    pending_cur = db.payment_transactions.find({
        "provider": {"$in": ["multibanco", "mbway", "pix"]},
        "payment_status": "pending",
    }).sort("created_at", -1)
    pending = await pending_cur.to_list(30)
    enrich = await db.payment_transactions.find({
        "provider": {"$in": ["multibanco", "mbway", "pix"]},
        "payment_status": "paid",
        "terminal": {"$in": [None, ""]},
    }).sort("created_at", -1).to_list(15)
    pending.extend(enrich)
    fulfilled = 0
    for tx in pending:
        row = await _ifthenpay_lookup(tx)
        # MB WAY fallback: live status endpoint by requestId
        if row is None and tx.get("provider") == "mbway" and tx.get("session_id"):
            try:
                async with httpx.AsyncClient(timeout=4.0) as client:
                    r = await client.get(
                        "https://api.ifthenpay.com/spg/payment/mbway/status",
                        params={"mbWayKey": await pc("ifthenpay_mbway_key"),
                                "requestId": tx["session_id"]},
                    )
                data = r.json() if r.content else {}
                if str(data.get("Status", "")) == "000":
                    row = data  # live status; may or may not include terminal / tx id
            except Exception as e:
                logger.warning("MB WAY status fallback failed for %s: %s", tx.get("id"), e)
        if row is None:
            continue
        update = {"payment_status": "paid", "status": "complete", "updated_at": _now_iso()}
        term = _row_terminal(row)
        txid = _row_tx_id(row)
        if term:
            update["terminal"] = term
        if txid:
            update["transaction_id"] = txid
        was_pending = tx.get("payment_status") != "paid"
        await db.payment_transactions.update_one({"id": tx["id"]}, {"$set": update})
        if was_pending:
            await _fulfil_enrollment_payment(tx["enrollment_id"], tx.get("provider", "ifthenpay"),
                                             (tx.get("metadata") or {}).get("lang", "pt"))
            fulfilled += 1
    return fulfilled


async def _ifthenpay_poll_loop():
    """Background loop: reconcile Stripe + Multibanco/PIX payments every few minutes.
    First expires stuck transactions so they stop being polled forever (RCA 2026-10-30)."""
    while True:
        try:
            await asyncio.sleep(300)  # 5 minutes
            await _expire_stuck_transactions()
            s = await _sync_stripe_payments()
            if s:
                logger.info("Stripe poll: confirmed %d payment(s)", s)
            n = await _sync_ifthenpay_payments()
            if n:
                logger.info("Ifthenpay poll: confirmed %d payment(s)", n)
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error("Payment poll loop error: %s", e)


@api.post("/admin/payments/sync")
async def admin_payments_sync(request: Request):
    await _ensure_admin(request)
    expired = await _expire_stuck_transactions()
    stripe_n = await _sync_stripe_payments()
    ifthenpay_n = await _sync_ifthenpay_payments()
    return {"confirmed": stripe_n + ifthenpay_n, "stripe": stripe_n, "ifthenpay": ifthenpay_n, "expired": expired}


@api.post("/admin/payments/ifthenpay/sync")
async def admin_ifthenpay_sync(request: Request):
    await _ensure_admin(request)
    n = await _sync_ifthenpay_payments()
    return {"confirmed": n}


@api.get("/admin/payments")
async def admin_list_payments(request: Request):
    await _ensure_admin(request)
    txs = await db.payment_transactions.find({}, {"_id": 0}).sort("created_at", -1).to_list(2000)
    # enrich with enrollment info
    enr_ids = list({t.get("enrollment_id") for t in txs if t.get("enrollment_id")})
    enrs = await db.enrollments.find({"id": {"$in": enr_ids}}, {"_id": 0}).to_list(2000)
    by_id = {e["id"]: e for e in enrs}
    gids = list({e["group_id"] for e in enrs if e.get("group_id")})
    groups: dict = {}
    if gids:
        for g in await db.enrollments.find({"group_id": {"$in": gids}}, {"_id": 0}).sort("created_at", 1).to_list(5000):
            groups.setdefault(g["group_id"], []).append(g)
    out = []
    for t in txs:
        e = by_id.get(t.get("enrollment_id"), {})
        grp = groups.get(e.get("group_id")) or [e]
        out.append({
            "id": t.get("id"),
            "provider": t.get("provider"),
            "payment_status": t.get("payment_status"),
            "status": t.get("status"),
            "amount": t.get("amount"),
            "currency": t.get("currency"),
            "created_at": t.get("created_at"),
            "reference": t.get("reference", ""),
            "entity": t.get("entity", ""),
            "doc_ref": t.get("doc_ref", ""),
            "teacher_name": e.get("teacher_name", ""),
            "teacher_email": e.get("teacher_email", ""),
            "class_name": e.get("class_name", ""),
            "school": e.get("school", ""),
            "quiz_name": " · ".join(f"{g.get('quiz_name_pt', '')} ({g.get('num_students', 0)})" for g in grp) if len(grp) > 1 else e.get("quiz_name_pt", ""),
            "num_students": sum(int(g.get("num_students", 0) or 0) for g in grp),
            "enrollment_code": " · ".join(g.get("code", "") for g in grp),
            "credentials_sent": all(bool(g.get("credentials_sent")) for g in grp),
        })
    return out


@api.delete("/admin/payments/{tx_id}")
async def admin_delete_payment(tx_id: str, request: Request):
    await _ensure_admin(request)
    res = await db.payment_transactions.delete_one({"id": tx_id})
    if res.deleted_count == 0:
        raise HTTPException(404, "Transação não encontrada")
    return {"ok": True}


@api.post("/admin/payments/delete-bulk")
async def admin_delete_payments_bulk(body: IdsReq, request: Request):
    await _ensure_admin(request)
    if not body.ids:
        return {"ok": True, "deleted": 0}
    res = await db.payment_transactions.delete_many({"id": {"$in": body.ids}})
    return {"ok": True, "deleted": res.deleted_count}


class DocRefReq(BaseModel):
    doc_ref: str = ""


@api.put("/admin/payments/{tx_id}/doc-ref")
async def admin_set_payment_doc_ref(tx_id: str, body: DocRefReq, request: Request):
    await _ensure_admin(request)
    res = await db.payment_transactions.update_one(
        {"id": tx_id}, {"$set": {"doc_ref": (body.doc_ref or "").strip()}}
    )
    if res.matched_count == 0:
        raise HTTPException(404, "Transação não encontrada")
    return {"ok": True, "doc_ref": (body.doc_ref or "").strip()}


@api.put("/admin/enrollments/{enrollment_id}/doc-ref")
async def admin_set_enrollment_doc_ref(enrollment_id: str, body: DocRefReq, request: Request):
    """Store an accounting doc reference directly on the enrollment, for cases where
    there is no payment_transaction (e.g. manually confirmed enrollments)."""
    await _ensure_admin(request)
    res = await db.enrollments.update_one(
        {"id": enrollment_id}, {"$set": {"doc_ref": (body.doc_ref or "").strip()}}
    )
    if res.matched_count == 0:
        raise HTTPException(404, "Inscrição não encontrada")
    return {"ok": True, "doc_ref": (body.doc_ref or "").strip()}


@api.post("/admin/payments/{tx_id}/mark-paid")
async def admin_mark_payment_paid(tx_id: str, request: Request):
    """Manually mark a transaction as paid when the provider API doesn't reflect a
    confirmed real payment (e.g. Stripe session reports unpaid, or Ifthenpay didn't
    return an old reference). Credentials are NOT sent automatically — the admin
    must click "Enviar credenciais"."""
    await _ensure_admin(request)
    tx = await db.payment_transactions.find_one({"id": tx_id})
    if not tx:
        raise HTTPException(404, "Transação não encontrada")
    already_paid = tx.get("payment_status") == "paid"
    await db.payment_transactions.update_one(
        {"id": tx_id},
        {"$set": {"payment_status": "paid", "status": "complete",
                  "manually_confirmed": True, "updated_at": _now_iso()}},
    )
    if not already_paid and tx.get("enrollment_id"):
        try:
            await _fulfil_enrollment_payment(
                tx["enrollment_id"], tx.get("provider", "manual"),
                (tx.get("metadata") or {}).get("lang", "pt"),
            )
        except Exception as e:
            logger.error("Mark-paid: fulfilment failed for %s: %s", tx_id, e)
            return {"ok": True, "error": str(e)}
    return {"ok": True}


@api.post("/admin/payments/{tx_id}/mark-pending")
async def admin_mark_payment_pending(tx_id: str, request: Request):
    """Revert a transaction back to pending (undo a wrong manual confirmation).
    Also unsets `payment_confirmed` on the enrollment when no other paid tx remains."""
    await _ensure_admin(request)
    tx = await db.payment_transactions.find_one({"id": tx_id})
    if not tx:
        raise HTTPException(404, "Transação não encontrada")
    await db.payment_transactions.update_one(
        {"id": tx_id},
        {"$set": {"payment_status": "pending", "status": "pending",
                  "manually_confirmed": False, "updated_at": _now_iso()}},
    )
    enrollment_id = tx.get("enrollment_id")
    if enrollment_id:
        other_paid = await db.payment_transactions.find_one({
            "enrollment_id": enrollment_id, "id": {"$ne": tx_id}, "payment_status": "paid",
        })
        if not other_paid:
            enr = await db.enrollments.find_one({"id": enrollment_id}, {"_id": 0}) or {"id": enrollment_id}
            await db.enrollments.update_many(
                {"id": {"$in": [e["id"] for e in await _group_enrollments(enr)]}},
                {"$set": {"payment_confirmed": False, "payment_confirmed_at": None}},
            )
    return {"ok": True}







@api.get("/admin/quizzes/{quiz_id}/credentials/export")
async def admin_export_credentials(quiz_id: str, request: Request):
    await _ensure_admin(request)
    import io
    from openpyxl import Workbook
    rows = await list_credentials(quiz_id, request, Response())
    wb = Workbook()
    ws = wb.active
    ws.title = "Participantes"
    headers = ["Username", "Senha", "Email", "Nome", "Escola", "Quiz", "Tempo", "Certas", "Erradas", "Ranking"]
    ws.append(headers)
    for c in rows:
        played = c.get("result_time") is not None
        ws.append([
            c.get("username", ""),
            c.get("password", ""),
            c.get("email", ""),
            c.get("result_name", ""),
            c.get("result_school", ""),
            c.get("result_quiz", ""),
            round(c["result_time"], 1) if played else "",
            c.get("result_correct", "") if played else "",
            c.get("result_wrong", "") if played else "",
            c.get("result_ranking", "") if played else "",
        ])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return Response(
        content=buf.read(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="participantes.xlsx"'},
    )



