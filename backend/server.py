from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

import os
import asyncio
import uuid
import logging
import random
import re
import secrets as pysecrets
import jwt
from datetime import datetime, timezone, timedelta
from typing import Optional, List

from fastapi import FastAPI, APIRouter, HTTPException, Depends, UploadFile, File, Response, Request, Query
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field

from auth import hash_password, verify_password, create_access_token, get_current_admin, get_current_account
from storage import init_storage, put_object, get_object, APP_NAME, MIME_TYPES
from default_texts import DEFAULT_TEXTS
from email_service import send_email, credential_email_html, class_credentials_email_html, enrollment_confirmation_email_html
from diploma import generate_diploma_pdf, generate_diplomas_pdf
from countries import COUNTRY_CODES

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(
    mongo_url,
    maxPoolSize=int(os.environ.get('MONGO_MAX_POOL_SIZE', '200')),
    minPoolSize=int(os.environ.get('MONGO_MIN_POOL_SIZE', '10')),
    serverSelectionTimeoutMS=5000,
    connectTimeoutMS=5000,
    waitQueueTimeoutMS=10000,
    retryWrites=True,
)
db = client[os.environ['DB_NAME']]

app = FastAPI(title="NATALMATICO API")
api = APIRouter(prefix="/api")


# ============= MODELS =============

class LoginReq(BaseModel):
    email: str
    password: str


class AccountRegister(BaseModel):
    name: str
    email: str
    password: str
    role: str = "teacher"  # "teacher" | "parent"
    accept_terms: bool = False


class AccountLogin(BaseModel):
    email: str
    password: str


class QuizCreate(BaseModel):
    name_pt: str
    name_en: str
    type: str  # "training" or "competition"
    active: bool = True
    order: int = 0
    global_time_seconds: int = 300  # total time for the whole quiz
    question_order: str = "created"  # "created" | "random"
    pdf_path: str = ""               # downloadable quiz PDF
    price_eur: float = 0
    price_gbp: float = 0


class QuizUpdate(BaseModel):
    name_pt: Optional[str] = None
    name_en: Optional[str] = None
    active: Optional[bool] = None
    order: Optional[int] = None
    global_time_seconds: Optional[int] = None
    question_order: Optional[str] = None
    pdf_path: Optional[str] = None
    price_eur: Optional[float] = None
    price_gbp: Optional[float] = None


class QuestionCreate(BaseModel):
    image_path: str
    question_pt: str
    question_en: str
    options_pt: List[str]  # 5
    options_en: List[str]
    correct_index: int
    max_time_seconds: int = 60
    penalty_seconds: int = 10
    order: int = 0


class QuestionUpdate(BaseModel):
    image_path: Optional[str] = None
    question_pt: Optional[str] = None
    question_en: Optional[str] = None
    options_pt: Optional[List[str]] = None
    options_en: Optional[List[str]] = None
    correct_index: Optional[int] = None
    max_time_seconds: Optional[int] = None
    penalty_seconds: Optional[int] = None
    order: Optional[int] = None


class CredentialCreate(BaseModel):
    quiz_id: str
    email: str
    username: Optional[str] = None
    password: Optional[str] = None


class CompeteLogin(BaseModel):
    quiz_id: Optional[str] = None
    username: str
    password: str
    lang: str = "pt"


class ParticipantEdit(BaseModel):
    name: str
    school: str


class StartCompetition(BaseModel):
    quiz_id: str
    username: str
    password: str = ""
    name: str
    school: str
    nationality: str = ""


class SubmitResult(BaseModel):
    quiz_id: str
    participant_id: Optional[str] = None  # for competition
    participant_name: Optional[str] = None  # for training (optional)
    resolution_seconds: float
    penalty_seconds: float
    wrong_attempts: int
    correct_count: int = 0
    timed_out: bool = False


class SiteTextUpdate(BaseModel):
    key: str
    pt: str
    en: str


class SettingsUpdate(BaseModel):
    snow_enabled: Optional[bool] = None
    confetti_enabled: Optional[bool] = None
    lights_enabled: Optional[bool] = None
    fireworks_enabled: Optional[bool] = None
    sparkles_enabled: Optional[bool] = None
    ranking_top_n: Optional[int] = None
    show_school_in_ranking: Optional[bool] = None
    background_image_path: Optional[str] = None
    background_image_path_en: Optional[str] = None
    logo_image_path_pt: Optional[str] = None
    logo_image_path_en: Optional[str] = None
    header_logo_path_pt: Optional[str] = None
    header_logo_path_en: Optional[str] = None
    header_logo_ring_variant: Optional[str] = None
    show_logo_image: Optional[bool] = None
    show_logo_text: Optional[bool] = None
    countdown_enabled: Optional[bool] = None
    countdown_target_iso: Optional[str] = None
    countdown_label_pt: Optional[str] = None
    countdown_label_en: Optional[str] = None
    countdown_position: Optional[str] = None  # "above_logo" | "below_logo" | "below_tagline" | "below_buttons"
    countdown_size: Optional[str] = None       # "sm" | "md" | "lg" | "xl"
    countdown_font: Optional[str] = None       # "fredoka" | "outfit" | "nunito" | "manrope"
    countdown_label_color: Optional[str] = None
    countdown_number_color: Optional[str] = None
    countdown_number_bg: Optional[str] = None
    countdown_show_days: Optional[bool] = None
    countdown_show_hours: Optional[bool] = None
    countdown_show_minutes: Optional[bool] = None
    countdown_show_seconds: Optional[bool] = None
    countdown_days_label_pt: Optional[str] = None
    countdown_days_label_en: Optional[str] = None
    countdown_days_label_color: Optional[str] = None
    countdown_number_font: Optional[str] = None
    countdown_number_size_px: Optional[int] = None
    countdown_days_label_font: Optional[str] = None
    countdown_days_label_size_px: Optional[int] = None
    countdown_message_font: Optional[str] = None
    countdown_message_size_px: Optional[int] = None
    countdown_finished_msg_pt: Optional[str] = None
    countdown_finished_msg_en: Optional[str] = None
    countdown_reminder1_enabled: Optional[bool] = None
    countdown_reminder1_days: Optional[int] = None
    countdown_reminder1_pt: Optional[str] = None
    countdown_reminder1_en: Optional[str] = None
    countdown_reminder2_enabled: Optional[bool] = None
    countdown_reminder2_days: Optional[int] = None
    countdown_reminder2_pt: Optional[str] = None
    countdown_reminder2_en: Optional[str] = None
    countdown_reminder3_enabled: Optional[bool] = None
    countdown_reminder3_days: Optional[int] = None
    countdown_reminder3_pt: Optional[str] = None
    countdown_reminder3_en: Optional[str] = None
    account_email_enabled: Optional[bool] = None
    account_google_enabled: Optional[bool] = None
    account_facebook_enabled: Optional[bool] = None
    side_box_enabled: Optional[bool] = None
    side_box_color: Optional[str] = None
    side_box_opacity: Optional[int] = None
    side_box_shadow: Optional[bool] = None
    side_alunos_badge_shadow: Optional[bool] = None
    side_docentes_badge_shadow: Optional[bool] = None
    side_alunos_badge_visible: Optional[bool] = None
    side_docentes_badge_visible: Optional[bool] = None
    side_geral_badge_visible: Optional[bool] = None
    side_alunos_box_color: Optional[str] = None
    side_docentes_box_color: Optional[str] = None
    side_geral_box_color: Optional[str] = None
    side_alunos_box_opacity: Optional[int] = None
    side_docentes_box_opacity: Optional[int] = None
    side_geral_box_opacity: Optional[int] = None
    side_alunos_title_pt: Optional[str] = None
    side_alunos_title_en: Optional[str] = None
    side_alunos_badge_color: Optional[str] = None
    side_alunos_badge_icon: Optional[str] = None
    side_docentes_title_pt: Optional[str] = None
    side_docentes_title_en: Optional[str] = None
    side_docentes_badge_color: Optional[str] = None
    side_docentes_badge_icon: Optional[str] = None
    side_alunos_badge_format: Optional[str] = None
    side_alunos_badge_effect: Optional[str] = None
    side_alunos_badge_opacity: Optional[int] = None
    side_docentes_badge_format: Optional[str] = None
    side_docentes_badge_effect: Optional[str] = None
    side_docentes_badge_opacity: Optional[int] = None
    side_alunos_badge_ring_enabled: Optional[bool] = None
    side_alunos_badge_ring_color: Optional[str] = None
    side_alunos_badge_ring_thickness: Optional[int] = None
    side_alunos_badge_ring_size: Optional[int] = None
    side_alunos_badge_ring_opacity: Optional[int] = None
    side_docentes_badge_ring_enabled: Optional[bool] = None
    side_docentes_badge_ring_color: Optional[str] = None
    side_docentes_badge_ring_thickness: Optional[int] = None
    side_docentes_badge_ring_size: Optional[int] = None
    side_docentes_badge_ring_opacity: Optional[int] = None
    side_alunos_badge_ring_anim: Optional[str] = None
    side_docentes_badge_ring_anim: Optional[str] = None
    side_alunos_badge_tilt: Optional[int] = None
    side_docentes_badge_tilt: Optional[int] = None
    side_alunos_badge_ring_margin: Optional[int] = None
    side_docentes_badge_ring_margin: Optional[int] = None
    side_geral_enabled: Optional[bool] = None
    side_geral_cols: Optional[int] = None
    side_geral_btn_width: Optional[int] = None
    side_geral_btn_height: Optional[int] = None
    side_geral_title_pt: Optional[str] = None
    side_geral_title_en: Optional[str] = None
    side_geral_badge_color: Optional[str] = None
    side_geral_badge_icon: Optional[str] = None
    side_geral_badge_format: Optional[str] = None
    side_geral_badge_effect: Optional[str] = None
    side_geral_badge_opacity: Optional[int] = None
    side_geral_badge_shadow: Optional[bool] = None
    side_geral_badge_ring_enabled: Optional[bool] = None
    side_geral_badge_ring_color: Optional[str] = None
    side_geral_badge_ring_thickness: Optional[int] = None
    side_geral_badge_ring_size: Optional[int] = None
    side_geral_badge_ring_opacity: Optional[int] = None
    side_geral_badge_ring_anim: Optional[str] = None
    side_geral_badge_ring_margin: Optional[int] = None
    side_geral_badge_tilt: Optional[int] = None
    hero_badge_bg_color: Optional[str] = None
    hero_badge_text_color: Optional[str] = None
    hero_badge_font: Optional[str] = None
    hero_tagline_color: Optional[str] = None
    hero_tagline_font: Optional[str] = None
    bg2_enabled: Optional[bool] = None
    bg2_image_path: Optional[str] = None
    bg2_image_path_en: Optional[str] = None
    bg2_fit: Optional[str] = None
    bg2_position: Optional[str] = None
    bg2_blend_mode: Optional[str] = None
    bg2_blur: Optional[int] = None
    bg2_opacity: Optional[int] = None
    bg2_ken_burns: Optional[bool] = None
    bg2_parallax: Optional[bool] = None
    bg2_anim_mode: Optional[str] = None
    bg2_delay: Optional[float] = None
    bg2_fade: Optional[float] = None
    bg2_visible: Optional[float] = None
    bg2_interval: Optional[float] = None
    bg_overlays: Optional[List[dict]] = None
    promo_card: Optional[dict] = None
    promo_card_2: Optional[dict] = None
    hero_logo: Optional[dict] = None
    corner_laptop: Optional[dict] = None
    side_block_width_pct: Optional[float] = None
    side_alunos_top_pct: Optional[float] = None
    side_alunos_left_pct: Optional[float] = None
    side_docentes_top_pct: Optional[float] = None
    side_docentes_right_pct: Optional[float] = None
    footer_text_pt: Optional[str] = None
    footer_text_en: Optional[str] = None
    footer_bg_color: Optional[str] = None
    footer_text_color: Optional[str] = None
    footer_email: Optional[str] = None
    footer_phone: Optional[str] = None
    footer_whatsapp: Optional[str] = None
    footer_reclamacoes_url: Optional[str] = None
    footer_terms_enabled: Optional[bool] = None
    footer_terms_url: Optional[str] = None
    footer_privacy_enabled: Optional[bool] = None
    footer_privacy_url: Optional[str] = None
    footer_reclamacoes_enabled: Optional[bool] = None
    footer_subscribe_label_pt: Optional[str] = None
    footer_subscribe_label_en: Optional[str] = None
    footer_subscribe_color: Optional[str] = None
    social_instagram: Optional[str] = None
    social_facebook: Optional[str] = None
    social_youtube: Optional[str] = None
    newsletter_title_pt: Optional[str] = None
    newsletter_title_en: Optional[str] = None
    newsletter_subtitle_pt: Optional[str] = None
    newsletter_subtitle_en: Optional[str] = None
    intro_enabled: Optional[bool] = None
    intro_image_path_pt: Optional[str] = None
    intro_image_path_en: Optional[str] = None
    intro_duration: Optional[float] = None
    intro_enter_effect: Optional[str] = None
    intro_exit_effect: Optional[str] = None
    intro_overlay: Optional[int] = None
    intro_frequency: Optional[str] = None
    intro_button_enabled: Optional[bool] = None
    intro_button_text_pt: Optional[str] = None
    intro_button_text_en: Optional[str] = None
    intro_require_click: Optional[bool] = None
    header_ticker_enabled: Optional[bool] = None
    header_ticker_pt: Optional[str] = None
    header_ticker_en: Optional[str] = None
    header_extra_text_pt: Optional[str] = None
    header_extra_text_en: Optional[str] = None
    header_brand_title_pt: Optional[str] = None
    header_brand_title_en: Optional[str] = None
    header_brand_subtitle_pt: Optional[str] = None
    header_brand_subtitle_en: Optional[str] = None
    header_brand_url: Optional[str] = None
    terms_content_pt: Optional[str] = None
    terms_content_en: Optional[str] = None
    privacy_content_pt: Optional[str] = None
    privacy_content_en: Optional[str] = None
    diploma_template_path: Optional[str] = None
    diploma_name_y_pct: Optional[float] = None
    diploma_time_y_pct: Optional[float] = None
    diploma_name_size: Optional[int] = None
    diploma_time_size: Optional[int] = None
    diploma_text_color: Optional[str] = None
    diploma_title_pt: Optional[str] = None
    diploma_title_en: Optional[str] = None
    diploma_subtitle_pt: Optional[str] = None
    diploma_subtitle_en: Optional[str] = None
    diploma_footer_pt: Optional[str] = None
    diploma_footer_en: Optional[str] = None
    diploma_message_pt: Optional[str] = None
    diploma_message_en: Optional[str] = None
    diploma_layout: Optional[dict] = None
    diplomas_available: Optional[bool] = None
    diploma_unavailable_message_pt: Optional[str] = None
    diploma_unavailable_message_en: Optional[str] = None
    diploma_qr_caption_pt: Optional[str] = None
    diploma_qr_caption_en: Optional[str] = None
    enrollment_price_eur: Optional[float] = None
    enrollment_price_gbp: Optional[float] = None
    parental_auth_pdf_pt: Optional[str] = None
    parental_auth_pdf_en: Optional[str] = None
    payment_instructions_pt: Optional[str] = None
    payment_instructions_en: Optional[str] = None
    results_show_count: Optional[int] = None  # how many shown in results (0 = all)
    background_gradient: Optional[str] = None  # preset key
    background_gradient_custom: Optional[str] = None  # raw CSS
    background_overlay_opacity: Optional[int] = None  # white veil over bg image (0-100)
    contact_email: Optional[str] = None
    contact_email_en: Optional[str] = None
    contact_whatsapp: Optional[str] = None
    contact_whatsapp_en: Optional[str] = None
    contact_email_enabled: Optional[bool] = None
    contact_whatsapp_enabled: Optional[bool] = None
    whatsapp_default_message_pt: Optional[str] = None
    whatsapp_default_message_en: Optional[str] = None
    quiz_question_font_size: Optional[str] = None  # sm | md | lg | xl
    quiz_image_size: Optional[str] = None          # sm | md | lg | xl
    quiz_time_up_message_pt: Optional[str] = None
    quiz_time_up_message_en: Optional[str] = None
    quiz_exit_label_pt: Optional[str] = None
    quiz_exit_label_en: Optional[str] = None
    quiz_exit_confirm_pt: Optional[str] = None
    quiz_exit_confirm_en: Optional[str] = None
    quiz_exit_continue_pt: Optional[str] = None
    quiz_exit_continue_en: Optional[str] = None
    quiz_exit_quit_pt: Optional[str] = None
    quiz_exit_quit_en: Optional[str] = None
    music_enabled: Optional[bool] = None
    music_volume: Optional[int] = None
    music_path_pt: Optional[str] = None
    music_path_en: Optional[str] = None
    blizzard_enabled: Optional[bool] = None
    blizzard_interval: Optional[int] = None
    blizzard_duration: Optional[int] = None
    blizzard_wind: Optional[bool] = None
    blizzard_start_delay: Optional[int] = None
    blizzard_random: Optional[bool] = None
    blizzard_random_max: Optional[int] = None
    blizzard_intensity: Optional[str] = None
    blizzard_fade: Optional[float] = None


class SendCredentialReq(BaseModel):
    credential_id: str
    email: str
    lang: str = "pt"
    site_url: Optional[str] = None


class EnrollmentField(BaseModel):
    key: str
    label_pt: str
    label_en: str
    type: str = "text"  # text | textarea | email | number
    required: bool = False


class EnrollmentConfigUpdate(BaseModel):
    extra_fields: List[EnrollmentField]


class EnrollmentSubmit(BaseModel):
    quiz_id: Optional[str] = None
    teacher_name: str
    teacher_email: str
    school: str
    class_name: str
    num_students: int
    extra: dict = {}
    lang: str = "pt"


class HomeButtonCreate(BaseModel):
    label_pt: str
    label_en: str
    subtitle_pt: str = ""
    subtitle_en: str = ""
    content_type: str = "text"  # text | pdf
    content_pt: str = ""
    content_en: str = ""
    pdf_path: str = ""
    color: str = "coral"
    format: str = "clay"
    effect: str = "lift"
    icon: str = ""
    active: bool = True
    visible: bool = True
    order: int = 0


class HomeButtonUpdate(BaseModel):
    label_pt: Optional[str] = None
    label_en: Optional[str] = None
    subtitle_pt: Optional[str] = None
    subtitle_en: Optional[str] = None
    content_type: Optional[str] = None
    content_pt: Optional[str] = None
    content_en: Optional[str] = None
    pdf_path: Optional[str] = None
    color: Optional[str] = None
    format: Optional[str] = None
    effect: Optional[str] = None
    icon: Optional[str] = None
    active: Optional[bool] = None
    visible: Optional[bool] = None
    order: Optional[int] = None


class FixedButtonUpdate(BaseModel):
    label_pt: Optional[str] = None
    label_en: Optional[str] = None
    subtitle_pt: Optional[str] = None
    subtitle_en: Optional[str] = None
    color: Optional[str] = None
    format: Optional[str] = None
    effect: Optional[str] = None
    icon: Optional[str] = None
    active: Optional[bool] = None
    visible: Optional[bool] = None
    order: Optional[int] = None


class SideButtonCreate(BaseModel):
    group: str = "alunos"  # alunos (top-left) | docentes (top-right)
    label_pt: str
    label_en: str
    subtitle_pt: str = ""
    subtitle_en: str = ""
    icon: str = ""
    color: str = "coral"
    format: str = "clay"
    effect: str = "lift"
    size: str = "sm"  # sm | md | lg
    title_size: Optional[int] = None
    title_size_en: Optional[int] = None
    subtitle_size: Optional[int] = None
    title_font: Optional[str] = None
    subtitle_font: Optional[str] = None
    link_type: str = "internal"  # internal | external
    link_url: str = ""
    active: bool = True
    order: int = 0


class SideButtonUpdate(BaseModel):
    group: Optional[str] = None
    label_pt: Optional[str] = None
    label_en: Optional[str] = None
    subtitle_pt: Optional[str] = None
    subtitle_en: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None
    format: Optional[str] = None
    effect: Optional[str] = None
    size: Optional[str] = None
    title_size: Optional[int] = None
    title_size_en: Optional[int] = None
    subtitle_size: Optional[int] = None
    title_font: Optional[str] = None
    subtitle_font: Optional[str] = None
    link_type: Optional[str] = None
    link_url: Optional[str] = None
    active: Optional[bool] = None
    order: Optional[int] = None


# ============= HELPERS =============

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _gen_id() -> str:
    return str(uuid.uuid4())


def _clean(doc: dict) -> dict:
    if not doc:
        return doc
    doc.pop("_id", None)
    return doc


async def _ensure_admin(req: Request) -> dict:
    return await get_current_admin(req)


async def _send_email(to: str, subject: str, body_html: str, body_text: str = "",
                      lang: str = "pt", cc: str = "", attachments: list = None,
                      context: str = "") -> bool:
    """Send an email and record the outcome in db.email_logs for auditing.
    Uses the admin SMTP config from the DB (falls back to environment variables)."""
    smtp_cfg = await db.smtp_config.find_one({"id": "smtp"}, {"_id": 0}) or {}
    ok, error = send_email(to, subject, body_html, body_text, lang=lang, cc=cc,
                           attachments=attachments, config=smtp_cfg)
    try:
        await db.email_logs.insert_one({
            "id": _gen_id(), "to": to, "cc": cc or "", "subject": subject,
            "lang": lang, "context": context, "ok": bool(ok),
            "error": error or "", "created_at": _now_iso(),
        })
    except Exception as e:
        logger.error("email_log insert failed: %s", e)
    return bool(ok)


# ============= AUTH =============

@api.post("/auth/login")
async def login(body: LoginReq, response: Response):
    email = body.email.strip().lower()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Credenciais inválidas")
    token = create_access_token(user["id"], email)
    response.set_cookie(
        key="access_token", value=token, httponly=True,
        secure=False, samesite="lax", max_age=43200, path="/",
    )
    return {"id": user["id"], "email": email, "token": token}


@api.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie("access_token", path="/")
    return {"ok": True}


# ============= TEACHER / PARENT ACCOUNTS =============

def _account_public(acc: dict) -> dict:
    return {
        "id": acc["id"],
        "name": acc.get("name", ""),
        "email": acc.get("email", ""),
        "role": acc.get("role", "teacher"),
        "providers": acc.get("providers", []),
        "created_at": acc.get("created_at"),
    }


@api.post("/account/register")
async def account_register(body: AccountRegister):
    email = body.email.strip().lower()
    if not email or "@" not in email:
        raise HTTPException(status_code=400, detail="Email inválido")
    if len(body.password) < 6:
        raise HTTPException(status_code=400, detail="A palavra-passe deve ter pelo menos 6 caracteres")
    if not body.accept_terms:
        raise HTTPException(status_code=400, detail="É necessário aceitar os termos")
    role = body.role if body.role in ("teacher", "parent") else "teacher"
    existing = await db.accounts.find_one({"email": email})
    if existing:
        raise HTTPException(status_code=409, detail="Já existe uma conta com este email")
    acc = {
        "id": _gen_id(),
        "name": body.name.strip(),
        "email": email,
        "password_hash": hash_password(body.password),
        "role": role,
        "providers": ["password"],
        "accept_terms": True,
        "created_at": _now_iso(),
        "last_login_at": _now_iso(),
    }
    await db.accounts.insert_one(acc)
    token = create_access_token(acc["id"], email, role=role)
    return {"token": token, "account": _account_public(acc)}


@api.post("/account/login")
async def account_login(body: AccountLogin):
    email = body.email.strip().lower()
    acc = await db.accounts.find_one({"email": email})
    if not acc or not acc.get("password_hash") or not verify_password(body.password, acc["password_hash"]):
        raise HTTPException(status_code=401, detail="Credenciais inválidas")
    await db.accounts.update_one({"id": acc["id"]}, {"$set": {"last_login_at": _now_iso()}})
    token = create_access_token(acc["id"], email, role=acc.get("role", "teacher"))
    return {"token": token, "account": _account_public(acc)}


class GoogleAuthReq(BaseModel):
    code: str
    role: Optional[str] = None  # only used when creating a brand-new account


async def _upsert_social_account(provider: str, sub: str, email: str, name: str, role_hint: Optional[str]) -> dict:
    """Find an account by provider-sub or email; link the provider; create if new."""
    email = (email or "").strip().lower()
    acc = await db.accounts.find_one({f"{provider}_sub": sub})
    if not acc and email:
        acc = await db.accounts.find_one({"email": email})
    if acc:
        updates = {"last_login_at": _now_iso()}
        providers = set(acc.get("providers", []))
        if provider not in providers:
            providers.add(provider)
            updates["providers"] = list(providers)
        if not acc.get(f"{provider}_sub"):
            updates[f"{provider}_sub"] = sub
        if not acc.get("name") and name:
            updates["name"] = name
        await db.accounts.update_one({"id": acc["id"]}, {"$set": updates})
        acc.update(updates)
        return acc
    role = role_hint if role_hint in ("teacher", "parent") else "teacher"
    acc = {
        "id": _gen_id(),
        "name": name or email.split("@")[0],
        "email": email,
        "password_hash": None,
        "role": role,
        "providers": [provider],
        f"{provider}_sub": sub,
        "accept_terms": True,
        "created_at": _now_iso(),
        "last_login_at": _now_iso(),
    }
    await db.accounts.insert_one(acc)
    return acc


@api.post("/account/google")
async def account_google(body: GoogleAuthReq):
    """Phase 1 social login: exchange the auth-code (popup flow) for an ID token, then link/create the account."""
    client_id = os.environ.get("GOOGLE_CLIENT_ID")
    client_secret = os.environ.get("GOOGLE_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise HTTPException(status_code=503, detail="Login Google não está configurado")
    try:
        async with httpx.AsyncClient(timeout=10) as http:
            token_res = await http.post("https://oauth2.googleapis.com/token", data={
                "code": body.code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": "postmessage",
                "grant_type": "authorization_code",
            })
        if token_res.status_code != 200:
            logger.error("Google token exchange failed: %s", token_res.text)
            raise HTTPException(status_code=401, detail="Falha na autenticação Google")
        id_token = token_res.json().get("id_token")
        if not id_token:
            raise HTTPException(status_code=401, detail="Resposta Google inválida")
        # The id_token came directly from Google's token endpoint over TLS; decode its claims.
        claims = jwt.decode(id_token, options={"verify_signature": False, "verify_aud": False})
        if claims.get("aud") != client_id:
            raise HTTPException(status_code=401, detail="Token Google inválido")
        if not claims.get("email_verified", False):
            raise HTTPException(status_code=401, detail="Email Google não verificado")
        sub = claims["sub"]
        email = claims.get("email", "")
        name = claims.get("name") or claims.get("given_name") or ""
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Google login error: %s", e)
        raise HTTPException(status_code=401, detail="Falha na autenticação Google")

    acc = await _upsert_social_account("google", sub, email, name, body.role)
    token = create_access_token(acc["id"], acc["email"], role=acc.get("role", "teacher"))
    return {"token": token, "account": _account_public(acc)}


class FacebookAuthReq(BaseModel):
    code: str
    redirect_uri: str
    role: Optional[str] = None


@api.post("/account/facebook")
async def account_facebook(body: FacebookAuthReq):
    """Phase 2 social login (Facebook/Instagram via Meta). Server-side code exchange + Graph /me."""
    import hmac, hashlib
    app_id = os.environ.get("FACEBOOK_APP_ID")
    app_secret = os.environ.get("FACEBOOK_APP_SECRET")
    gv = os.environ.get("FACEBOOK_GRAPH_VERSION", "v22.0")
    if not app_id or not app_secret:
        raise HTTPException(status_code=503, detail="Login Facebook não está configurado")
    try:
        async with httpx.AsyncClient(timeout=10) as http:
            tok = await http.get(f"https://graph.facebook.com/{gv}/oauth/access_token", params={
                "client_id": app_id,
                "client_secret": app_secret,
                "redirect_uri": body.redirect_uri,
                "code": body.code,
            })
        if tok.status_code != 200:
            logger.error("FB token exchange failed: %s", tok.text)
            raise HTTPException(status_code=401, detail="Falha na autenticação Facebook")
        access_token = tok.json().get("access_token")
        if not access_token:
            raise HTTPException(status_code=401, detail="Resposta Facebook inválida")
        proof = hmac.new(app_secret.encode(), access_token.encode(), hashlib.sha256).hexdigest()
        async with httpx.AsyncClient(timeout=10) as http:
            me = await http.get(f"https://graph.facebook.com/{gv}/me", params={
                "fields": "id,name,email",
                "access_token": access_token,
                "appsecret_proof": proof,
            })
        if me.status_code != 200:
            logger.error("FB /me failed: %s", me.text)
            raise HTTPException(status_code=401, detail="Falha ao obter perfil Facebook")
        prof = me.json()
        sub = prof.get("id")
        name = prof.get("name") or ""
        email = (prof.get("email") or "").strip().lower()
        if email.endswith("@facebook.com"):
            email = ""
        if not sub:
            raise HTTPException(status_code=401, detail="Perfil Facebook inválido")
        if not email:
            raise HTTPException(status_code=400, detail="A sua conta Facebook não partilhou um email. Use email/palavra-passe ou Google.")
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Facebook login error: %s", e)
        raise HTTPException(status_code=401, detail="Falha na autenticação Facebook")

    acc = await _upsert_social_account("facebook", sub, email, name, body.role)
    token = create_access_token(acc["id"], acc["email"], role=acc.get("role", "teacher"))
    return {"token": token, "account": _account_public(acc)}


@api.get("/account/me")
async def account_me(request: Request):
    current = await get_current_account(request)
    acc = await db.accounts.find_one({"id": current["id"]})
    if not acc:
        raise HTTPException(status_code=404, detail="Conta não encontrada")
    return _account_public(acc)


@api.get("/account/enrollments")
async def account_enrollments(request: Request):
    """Classes enrolled by the logged-in teacher/parent (matched by email) + diploma readiness."""
    current = await get_current_account(request)
    email = (current.get("email") or "").strip().lower()
    enrs = await db.enrollments.find({"teacher_email": email}, {"_id": 0}).sort("created_at", -1).to_list(500)
    items = [{
        "id": e.get("id"),
        "code": e.get("code", ""),
        "class_name": e.get("class_name", ""),
        "school": e.get("school", ""),
        "quiz_name_pt": e.get("quiz_name_pt", ""),
        "quiz_name_en": e.get("quiz_name_en", ""),
        "num_students": e.get("num_students", 0),
        "payment_confirmed": bool(e.get("payment_confirmed")),
        "credentials_sent": bool(e.get("credentials_sent")),
        "created_at": e.get("created_at"),
    } for e in enrs]
    # Diploma readiness for this teacher
    settings_doc = await get_settings()
    diplomas_available = settings_doc.get("diplomas_available", True) is not False
    creds = await db.credentials.find({"email": email}, {"_id": 0, "username": 1}).to_list(5000)
    usernames = list({c.get("username") for c in creds if c.get("username")})
    diploma_count = await db.participations.count_documents(
        {"username": {"$in": usernames}, "timed_out": {"$ne": True}}
    ) if usernames else 0
    return {
        "enrollments": items,
        "diplomas_available": diplomas_available,
        "diploma_count": diploma_count,
    }


@api.get("/auth/me")
async def me(request: Request):
    user = await _ensure_admin(request)
    return user


# ============= QUIZZES =============

@api.get("/quizzes")
async def list_quizzes(type: Optional[str] = None, only_active: bool = True):
    q = {}
    if type:
        q["type"] = type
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
    await db.quizzes.delete_one({"id": quiz_id})
    await db.questions.delete_many({"quiz_id": quiz_id})
    await db.credentials.delete_many({"quiz_id": quiz_id})
    await db.participations.delete_many({"quiz_id": quiz_id})
    await db.enrollments.delete_many({"quiz_id": quiz_id})
    return {"ok": True}


# ============= QUESTIONS =============

@api.get("/quizzes/{quiz_id}/questions")
async def list_questions(quiz_id: str):
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    items = await db.questions.find({"quiz_id": quiz_id}).sort("created_at", 1).to_list(500)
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


# ============= UPLOADS =============

@api.post("/admin/upload")
async def upload_file(request: Request, file: UploadFile = File(...)):
    await _ensure_admin(request)
    ext = (file.filename.rsplit(".", 1)[-1] if "." in file.filename else "bin").lower()
    if ext not in MIME_TYPES:
        raise HTTPException(400, "Unsupported file type")
    path = f"{APP_NAME}/images/{uuid.uuid4()}.{ext}"
    data = await file.read()
    ct = file.content_type or MIME_TYPES.get(ext, "application/octet-stream")
    try:
        result = put_object(path, data, ct)
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(500, "Upload failed")
    await db.files.insert_one({
        "id": _gen_id(),
        "storage_path": result["path"],
        "original_filename": file.filename,
        "content_type": ct,
        "size": result.get("size", len(data)),
        "is_deleted": False,
        "created_at": _now_iso(),
    })
    return {"path": result["path"], "url": f"/api/files/{result['path']}"}


@api.get("/files/{path:path}")
async def serve_file(path: str, request: Request):
    rec = await db.files.find_one({"storage_path": path, "is_deleted": False})
    if not rec:
        raise HTTPException(404, "Not found")
    try:
        data, ct = get_object(path)
    except Exception as e:
        logger.error(f"Fetch failed: {e}")
        raise HTTPException(500, "Fetch failed")
    media = rec.get("content_type", ct)
    total = len(data)
    # Honour HTTP Range requests (browsers require 206 for <audio>/<video> playback,
    # otherwise media requests get aborted and audio fails to start reliably).
    headers = {"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=86400"}
    range_header = request.headers.get("range")
    if range_header and range_header.strip().lower().startswith("bytes="):
        try:
            rng = range_header.split("=", 1)[1].split(",")[0]
            start_s, end_s = (rng.split("-") + [""])[:2]
            start = int(start_s) if start_s.strip() else 0
            end = int(end_s) if end_s.strip() else total - 1
        except Exception:
            start, end = 0, total - 1
        start = max(0, start)
        end = min(end, total - 1)
        if start > end:
            start = 0
            end = total - 1
        chunk = data[start:end + 1]
        headers["Content-Range"] = f"bytes {start}-{end}/{total}"
        headers["Content-Length"] = str(len(chunk))
        return Response(content=chunk, status_code=206, media_type=media, headers=headers)
    headers["Content-Length"] = str(total)
    return Response(content=data, media_type=media, headers=headers)


# ============= CREDENTIALS (Competition) =============

def _gen_credential() -> tuple[str, str]:
    user = "".join(pysecrets.choice("0123456789") for _ in range(8))
    pwd = "".join(pysecrets.choice("0123456789") for _ in range(4))
    return user, pwd


USERNAME_RE = re.compile(r"^\d{8}$")
PASSWORD_RE = re.compile(r"^\d{4}$")


async def _gen_unique_credential(quiz_id: str, taken: set) -> tuple[str, str]:
    for _ in range(50):
        u, p = _gen_credential()
        if u in taken:
            continue
        exists = await db.credentials.find_one({"quiz_id": quiz_id, "username": u})
        if not exists:
            taken.add(u)
            return u, p
    return _gen_credential()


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
        subject, html, text = class_credentials_email_html(lang, email, "(Backoffice)", qname or "", site_url, creds, code)
        ok = await _send_email(email, subject, html, text, lang=lang, context="bo_credentials")
        if ok:
            await db.enrollments.update_one({"id": enrollment_id}, {"$set": {"credentials_sent": True, "credentials_sent_at": _now_iso()}})
    except Exception as e:
        logger.error("BO enrollment credentials email failed: %s", e)
    return code


@api.get("/admin/quizzes/{quiz_id}/credentials")
async def list_credentials(quiz_id: str, request: Request):
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id}, {"_id": 0})
    quiz_name = quiz.get("name_pt", "") if quiz else ""
    items = await db.credentials.find({"quiz_id": quiz_id}, {"_id": 0}).to_list(2000)
    # Join with participation results (by username, latest submission)
    parts = await db.participations.find({"quiz_id": quiz_id}, {"_id": 0}).sort("submitted_at", 1).to_list(5000)
    by_username = {}
    for p in parts:
        u = p.get("username")
        if u:
            by_username[u] = p  # keep latest because sorted ascending
    # Ranking map: completed first by ascending final time; timed-out always last
    completed = sorted([p for p in parts if not p.get("timed_out")], key=lambda x: float(x.get("final_seconds", 0)))
    timed = sorted([p for p in parts if p.get("timed_out")], key=lambda x: x.get("submitted_at", ""))
    ranked = completed + timed
    rank_by_pid = {p.get("id"): i + 1 for i, p in enumerate(ranked)}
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
            d["result_wrong"] = p.get("wrong_attempts", 0)
            d["result_correct"] = p.get("correct_count", 0)
            d["result_ranking"] = rank_by_pid.get(p.get("id"))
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
    if not part:
        raise HTTPException(400, "Este aluno ainda não participou")
    name = (body.name or "").strip()
    school = (body.school or "").strip()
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
    out = []
    taken: set = set()
    for _ in range(min(count, 500)):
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
        await db.credentials.insert_one(doc)
        out.append(_clean(doc))
    await _register_bo_enrollment(quiz, teacher_email, out)
    return out


@api.delete("/admin/credentials/{cred_id}")
async def delete_credential(cred_id: str, request: Request):
    await _ensure_admin(request)
    cred = await db.credentials.find_one({"id": cred_id})
    await db.credentials.delete_one({"id": cred_id})
    # Cascade: remove this student's results (participations)
    if cred and cred.get("username"):
        await db.participations.delete_many(
            {"quiz_id": cred.get("quiz_id"), "username": cred["username"]}
        )
    return {"ok": True}


@api.delete("/admin/quizzes/{quiz_id}/credentials")
async def delete_all_credentials(quiz_id: str, request: Request):
    await _ensure_admin(request)
    await db.credentials.delete_many({"quiz_id": quiz_id})
    # Cascade: remove competition results tied to credentials of this quiz
    await db.participations.delete_many({"quiz_id": quiz_id, "username": {"$exists": True, "$ne": ""}})
    return {"ok": True}


# ============= TEST ZONE (test users) =============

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
    nq = await db.questions.count_documents({"quiz_id": body.quiz_id})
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


# ============= COMPETITION PLAY =============

async def _participation_result_payload(part: dict, lang: str = "pt") -> dict:
    """Build the read-only result view shown when a used credential logs in again."""
    settings_doc = await get_settings()
    _, ranking, ranking_total = await _ranking_and_score(part)
    avail = bool(settings_doc.get("diplomas_available", True))
    msg = settings_doc.get(f"diploma_unavailable_message_{lang}") or settings_doc.get("diploma_unavailable_message_pt", "")
    return {
        "participation_id": part["id"],
        "name": part.get("participant_name", ""),
        "school": part.get("school", ""),
        "nationality": part.get("nationality", ""),
        "timed_out": bool(part.get("timed_out")),
        "final_seconds": None if part.get("timed_out") else part.get("final_seconds"),
        "ranking": ranking,
        "ranking_total": ranking_total,
        "diplomas_available": avail,
        "diploma_unavailable_message": msg,
    }


@api.post("/play/compete/login")
async def compete_login(body: CompeteLogin):
    query = {"username": body.username, "password": body.password}
    if body.quiz_id:
        query["quiz_id"] = body.quiz_id
    cred = await db.credentials.find_one(query)
    if not cred:
        raise HTTPException(401, "Credenciais inválidas")
    quiz = await db.quizzes.find_one({"id": cred["quiz_id"]}, {"_id": 0})
    # Single-use: if this credential already has a result, return it (no replay).
    existing = await db.participations.find_one(
        {"quiz_id": cred["quiz_id"], "username": body.username}, sort=[("submitted_at", -1)]
    )
    resp = {
        "ok": True,
        "credential_id": cred["id"],
        "email": cred.get("email", ""),
        "quiz_id": cred["quiz_id"],
        "quiz_name_pt": quiz.get("name_pt", "") if quiz else "",
        "quiz_name_en": quiz.get("name_en", "") if quiz else "",
        "already_used": bool(existing),
    }
    if existing:
        resp["result"] = await _participation_result_payload(existing, body.lang)
    return resp


@api.post("/play/compete/start")
async def compete_start(body: StartCompetition):
    query = {"quiz_id": body.quiz_id, "username": body.username}
    if body.password:
        query["password"] = body.password
    cred = await db.credentials.find_one(query)
    if not cred:
        raise HTTPException(401, "Credenciais inválidas")
    # Single-use: block replay if a result already exists for this credential.
    existing = await db.participations.find_one({"quiz_id": body.quiz_id, "username": body.username})
    if existing:
        raise HTTPException(409, "Estas credenciais já foram utilizadas")
    participant_id = _gen_id()
    await db.participants.insert_one({
        "id": participant_id,
        "credential_id": cred["id"],
        "quiz_id": body.quiz_id,
        "name": body.name.strip(),
        "school": body.school.strip(),
        "nationality": (body.nationality or "").strip().lower(),
        "email": cred.get("email", ""),
        "username": body.username,
        "started_at": _now_iso(),
    })
    await db.credentials.update_one(
        {"id": cred["id"]},
        {"$set": {"nationality": (body.nationality or "").strip().lower()}},
    )
    return {"participant_id": participant_id}


@api.post("/play/submit")
async def submit_result(body: SubmitResult):
    final_time = float(body.resolution_seconds) + float(body.penalty_seconds)
    doc = {
        "id": _gen_id(),
        "quiz_id": body.quiz_id,
        "participant_id": body.participant_id,
        "participant_name": body.participant_name or "",
        "resolution_seconds": body.resolution_seconds,
        "penalty_seconds": body.penalty_seconds,
        "wrong_attempts": body.wrong_attempts,
        "correct_count": body.correct_count,
        "final_seconds": final_time,
        "timed_out": bool(body.timed_out),
        "submitted_at": _now_iso(),
    }
    if body.participant_id:
        p = await db.participants.find_one({"id": body.participant_id})
        if p:
            doc["participant_name"] = p["name"]
            doc["school"] = p.get("school", "")
            doc["nationality"] = p.get("nationality", "")
            doc["email"] = p.get("email", "")
            doc["username"] = p.get("username", "")
    await db.participations.insert_one(doc)
    if doc.get("username"):
        await db.credentials.update_one(
            {"quiz_id": body.quiz_id, "username": doc["username"]}, {"$set": {"used": True}}
        )
    return _clean(doc)


# ============= RANKINGS =============

@api.get("/rankings/{quiz_id}")
async def get_rankings(quiz_id: str):
    settings = await db.settings.find_one({"id": "global"}) or {}
    top_n = settings.get("ranking_top_n", 10)
    show_school = settings.get("show_school_in_ranking", True)
    # Completed participants ranked by ascending final time; timed-out always last (no seconds).
    completed = await db.participations.find(
        {"quiz_id": quiz_id, "timed_out": {"$ne": True}}
    ).sort("final_seconds", 1).to_list(100000)
    timed = await db.participations.find(
        {"quiz_id": quiz_id, "timed_out": True}
    ).sort("submitted_at", 1).to_list(100000)
    # Competition ranking: equal final time => same position; next respects real count (1,1,3).
    ranked = []
    prev_seconds = None
    pos = 0
    for i, d in enumerate(completed):
        fs = float(d.get("final_seconds", 0))
        if prev_seconds is None or fs != prev_seconds:
            pos = i + 1
            prev_seconds = fs
        ranked.append((pos, d, False))
    timed_pos = len(completed) + 1
    for d in timed:
        ranked.append((timed_pos, d, True))
    if top_n and int(top_n) > 0:
        ranked = ranked[: int(top_n)]
    out = []
    for position, d, is_timed in ranked:
        item = {
            "position": position,
            "name": d.get("participant_name", ""),
            "nationality": d.get("nationality", ""),
            "timed_out": is_timed,
            "final_seconds": None if is_timed else d.get("final_seconds", 0),
        }
        if show_school:
            item["school"] = d.get("school", "")
        out.append(item)
    return out


@api.get("/admin/quizzes/{quiz_id}/results")
async def admin_results(quiz_id: str, request: Request):
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id}, {"_id": 0})
    qname_pt = quiz.get("name_pt", "") if quiz else ""
    qname_en = quiz.get("name_en", "") if quiz else ""
    completed = await db.participations.find(
        {"quiz_id": quiz_id, "timed_out": {"$ne": True}}, {"_id": 0}
    ).sort("final_seconds", 1).to_list(100000)
    timed = await db.participations.find(
        {"quiz_id": quiz_id, "timed_out": True}, {"_id": 0}
    ).sort("submitted_at", 1).to_list(100000)
    items = [_clean(d) for d in (completed + timed)]
    for it in items:
        it["quiz_name_pt"] = qname_pt
        it["quiz_name_en"] = qname_en
    return items


class DeleteResultsReq(BaseModel):
    ids: List[str]


@api.delete("/admin/results/{participation_id}")
async def admin_delete_result(participation_id: str, request: Request):
    await _ensure_admin(request)
    await db.participations.delete_one({"id": participation_id})
    return {"ok": True}


@api.post("/admin/results/delete-bulk")
async def admin_delete_results_bulk(body: DeleteResultsReq, request: Request):
    await _ensure_admin(request)
    if body.ids:
        await db.participations.delete_many({"id": {"$in": body.ids}})
    return {"ok": True, "deleted": len(body.ids)}


@api.delete("/admin/quizzes/{quiz_id}/results")
async def admin_delete_all_results(quiz_id: str, request: Request):
    await _ensure_admin(request)
    res = await db.participations.delete_many({"quiz_id": quiz_id})
    return {"ok": True, "deleted": res.deleted_count}


# ============= SITE TEXTS (i18n) =============

@api.get("/texts")
async def get_texts():
    items = await db.site_texts.find({}, {"_id": 0}).to_list(500)
    out = {}
    for d in items:
        out[d["key"]] = {"pt": d.get("pt", ""), "en": d.get("en", "")}
    return out


@api.get("/admin/texts")
async def admin_get_texts(request: Request):
    await _ensure_admin(request)
    return await get_texts()


@api.put("/admin/texts")
async def admin_update_text(body: SiteTextUpdate, request: Request):
    await _ensure_admin(request)
    await db.site_texts.update_one(
        {"key": body.key},
        {"$set": {"key": body.key, "pt": body.pt, "en": body.en, "updated_at": _now_iso()}},
        upsert=True,
    )
    return {"ok": True}


# ============= SETTINGS =============

@api.get("/settings")
async def get_settings():
    """Public/effective settings: base overlaid with 'Definições X' (X wins per non-empty field)."""
    base = await _base_settings()
    overlay = await db.settings.find_one({"id": "x_overlay"})
    if overlay:
        for k, v in overlay.items():
            if k in ("id", "_id"):
                continue
            if v is None or v == "":
                continue
            base[k] = v
    return _clean(base)


async def _base_settings():
    doc = await db.settings.find_one({"id": "global"})
    defaults = {
        "id": "global", "snow_enabled": True, "confetti_enabled": True,
        "lights_enabled": False, "fireworks_enabled": False, "sparkles_enabled": True,
        "ranking_top_n": 10, "show_school_in_ranking": True,
        "background_image_path": "", "background_image_path_en": "",
        "logo_image_path_pt": "", "logo_image_path_en": "",
        "header_logo_path_pt": "", "header_logo_path_en": "",
        "header_logo_ring_variant": "rainbow",
        "show_logo_image": True, "show_logo_text": True,
        "countdown_enabled": False, "countdown_target_iso": "",
        "countdown_label_pt": "Contagem decrescente para o concurso",
        "countdown_label_en": "Countdown to the contest",
        "countdown_position": "below_tagline",
        "countdown_size": "md",
        "countdown_font": "fredoka",
        "countdown_label_color": "#FF6B6B",
        "countdown_number_color": "#FFD93D",
        "countdown_number_bg": "#0B1D3A",
        "countdown_show_days": True,
        "countdown_show_hours": True,
        "countdown_show_minutes": True,
        "countdown_show_seconds": True,
        "countdown_days_label_pt": "Dias",
        "countdown_days_label_en": "Days",
        "countdown_days_label_color": "#FF6B6B",
        "countdown_number_font": "",
        "countdown_number_size_px": 0,
        "countdown_days_label_font": "",
        "countdown_days_label_size_px": 0,
        "countdown_message_font": "",
        "countdown_message_size_px": 0,
        "countdown_finished_msg_pt": "Dia do concurso! 🎄",
        "countdown_finished_msg_en": "Contest day! 🎄",
        "countdown_reminder1_enabled": False,
        "countdown_reminder1_days": 15,
        "countdown_reminder1_pt": "Faltam 15 dias para o concurso! Não te esqueças de te inscreveres. 🎄",
        "countdown_reminder1_en": "15 days left until the contest! Don't forget to sign up. 🎄",
        "countdown_reminder2_enabled": False,
        "countdown_reminder2_days": 7,
        "countdown_reminder2_pt": "Falta apenas 1 semana! Prepara-te para o NATALMÁTICO. ⭐",
        "countdown_reminder2_en": "Only 1 week to go! Get ready for the contest. ⭐",
        "countdown_reminder3_enabled": False,
        "countdown_reminder3_days": 1,
        "countdown_reminder3_pt": "É amanhã! Última oportunidade para participares. 🔔",
        "countdown_reminder3_en": "It's tomorrow! Last chance to take part. 🔔",
        "account_email_enabled": True,
        "account_google_enabled": True,
        "account_facebook_enabled": True,
        "footer_text_pt": "© EUDACTICA Todos os direitos reservados. EUDACTICA editores, Rua Rivera, 192 / 2755-066 Cascais, Portugal",
        "footer_text_en": "© EUDACTICA All rights reserved. EUDACTICA editores, Rua Rivera, 192 / 2755-066 Cascais, Portugal",
        "footer_bg_color": "#0B1D3A",
        "footer_text_color": "#FFFFFF",
        "footer_email": "info@eudactica.com",
        "footer_phone": "+351 965548578",
        "footer_whatsapp": "351965548578",
        "footer_reclamacoes_url": "https://www.livroreclamacoes.pt/",
        "footer_terms_enabled": True,
        "footer_terms_url": "/terms",
        "footer_privacy_enabled": True,
        "footer_privacy_url": "/privacy",
        "footer_reclamacoes_enabled": True,
        "footer_subscribe_label_pt": "SUBSCREVER",
        "footer_subscribe_label_en": "SUBSCRIBE",
        "footer_subscribe_color": "gold",
        "social_instagram": "https://instagram.com/eudactica",
        "social_facebook": "https://facebook.com/eudactica",
        "social_youtube": "https://youtube.com/@eudactica",
        "newsletter_title_pt": "Newsletter",
        "newsletter_title_en": "Newsletter",
        "newsletter_subtitle_pt": "Um passo à frente!",
        "newsletter_subtitle_en": "One step ahead!",
        "intro_enabled": False,
        "intro_image_path_pt": "",
        "intro_image_path_en": "",
        "intro_duration": 3,
        "intro_enter_effect": "zoom-in",
        "intro_exit_effect": "explosion",
        "intro_overlay": 80,
        "intro_frequency": "session",
        "intro_button_enabled": True,
        "intro_button_text_pt": "Entrar",
        "intro_button_text_en": "Enter",
        "intro_require_click": False,
        "header_ticker_enabled": False,
        "header_ticker_pt": "Bem-vindo ao NATALMÁTICO 2026! Inscrições abertas para escolas • Concurso a 15 de Dezembro",
        "header_ticker_en": "Welcome to X-MATHS Challenge 2026! School enrollments open • Contest on December 15th",
        "header_extra_text_pt": "",
        "header_extra_text_en": "",
        "header_brand_title_pt": "",
        "header_brand_title_en": "",
        "header_brand_subtitle_pt": "",
        "header_brand_subtitle_en": "",
        "header_brand_url": "",
        "terms_content_pt": """TERMOS E CONDIÇÕES — NATALMÁTICO

Última atualização: junho de 2026

1. Aceitação
Ao utilizar a plataforma NATALMÁTICO (o "Serviço"), propriedade da EUDACTICA Editores, aceita estes Termos e Condições. Se não concordar, não utilize o Serviço.

2. Descrição do Serviço
O NATALMÁTICO é uma plataforma educativa de desafios de matemática destinada a crianças dos 7 aos 12 anos, com modos de treino (livre) e de concurso (com credenciais).

3. Inscrições e Credenciais
As inscrições de turmas são efetuadas por professores ou encarregados de educação. As credenciais geradas são pessoais e destinam-se a um único aluno. É proibido partilhar credenciais com terceiros.

4. Pagamentos
Alguns concursos têm um valor de inscrição por aluno, indicado antes do pagamento. Os pagamentos são processados por fornecedores externos (ex.: Stripe, PayPal, Multibanco). As credenciais são enviadas após a confirmação do pagamento.

5. Reembolsos
Pedidos de reembolso podem ser solicitados até 14 dias após o pagamento, desde que o aluno não tenha iniciado o concurso.

6. Utilização Adequada
O utilizador compromete-se a não usar o Serviço para fins ilícitos, a não tentar aceder a áreas restritas e a não perturbar o funcionamento da plataforma.

7. Propriedade Intelectual
Todos os conteúdos (questões, imagens, marcas e código) são propriedade da EUDACTICA Editores e estão protegidos por lei. É proibida a sua reprodução sem autorização.

8. Responsabilidade do Professor/Encarregado
O adulto responsável garante que tem autorização para inscrever os alunos e para o tratamento dos respetivos dados, nos termos da Política de Privacidade.

9. Limitação de Responsabilidade
O Serviço é fornecido "tal como está". A EUDACTICA não se responsabiliza por interrupções, perdas de dados ou indisponibilidades resultantes de fatores externos.

10. Alterações
Estes Termos podem ser atualizados. As alterações entram em vigor após a publicação nesta página.

11. Contacto
Para qualquer questão: natalmatico@eudactica.com""",
        "terms_content_en": """TERMS & CONDITIONS — X-MATHS Challenge

Last updated: June 2026

1. Acceptance
By using the X-MATHS Challenge platform (the "Service"), owned by EUDACTICA Editores, you accept these Terms & Conditions. If you do not agree, please do not use the Service.

2. Service Description
X-MATHS Challenge is an educational maths-challenge platform for children aged 7 to 12, with training mode (free) and contest mode (with credentials).

3. Enrollments and Credentials
Class enrollments are made by teachers or guardians. Generated credentials are personal and intended for a single student. Sharing credentials with third parties is not allowed.

4. Payments
Some contests have an enrollment fee per student, shown before payment. Payments are processed by external providers (e.g., Stripe, PayPal). Credentials are sent after payment confirmation.

5. Refunds
Refund requests may be made within 14 days of payment, provided the student has not started the contest.

6. Acceptable Use
You agree not to use the Service for unlawful purposes, not to access restricted areas, and not to disrupt the platform.

7. Intellectual Property
All content (questions, images, trademarks and code) belongs to EUDACTICA Editores and is protected by law. Reproduction without authorization is prohibited.

8. Teacher/Guardian Responsibility
The responsible adult confirms they are authorized to enroll the students and to process their data under the Privacy Policy.

9. Limitation of Liability
The Service is provided "as is". EUDACTICA is not liable for interruptions, data loss or unavailability caused by external factors.

10. Changes
These Terms may be updated. Changes take effect once published on this page.

11. Contact
For any questions: natalmatico@eudactica.com""",
        "privacy_content_pt": """POLÍTICA DE PRIVACIDADE — NATALMÁTICO

Última atualização: junho de 2026

A EUDACTICA Editores respeita a sua privacidade e a dos seus alunos. Esta política explica como tratamos os dados pessoais, em conformidade com o RGPD.

1. Dados que recolhemos
- Do professor/encarregado: nome, email e escola.
- Do aluno: nome, escola, nacionalidade e resultados do concurso (tempo, classificação).
Não recolhemos dados sensíveis nem mais informação do que a necessária.

2. Finalidade
Utilizamos os dados para: gerir inscrições e credenciais, realizar os concursos, gerar classificações e diplomas, e comunicar informações relevantes.

3. Menores
A inscrição de menores é feita por um adulto responsável (professor ou encarregado de educação), que confirma ter autorização para o efeito.

4. Base legal
O tratamento assenta no consentimento e no interesse legítimo da realização da atividade educativa.

5. Partilha de dados
Não vendemos dados pessoais. Partilhamos apenas com fornecedores necessários (ex.: processadores de pagamento e envio de email), com garantias de confidencialidade.

6. Conservação
Conservamos os dados apenas pelo tempo necessário às finalidades descritas e, depois, eliminamo-los ou anonimizamo-los.

7. Os seus direitos
Pode solicitar o acesso, retificação, eliminação ou limitação dos seus dados, contactando-nos.

8. Áudio e armazenamento local
O site pode usar som ambiente e armazenamento local (ex.: preferências de música/idioma). Não usamos cookies de publicidade.

9. Contacto
Para exercer os seus direitos ou esclarecer dúvidas: natalmatico@eudactica.com""",
        "privacy_content_en": """PRIVACY POLICY — X-MATHS Challenge

Last updated: June 2026

EUDACTICA Editores respects your privacy and that of your students. This policy explains how we process personal data, in compliance with the GDPR.

1. Data we collect
- From the teacher/guardian: name, email and school.
- From the student: name, school, nationality and contest results (time, ranking).
We do not collect sensitive data or more information than necessary.

2. Purpose
We use data to: manage enrollments and credentials, run the contests, generate rankings and diplomas, and communicate relevant information.

3. Minors
Enrollment of minors is done by a responsible adult (teacher or guardian) who confirms they are authorized to do so.

4. Legal basis
Processing is based on consent and the legitimate interest of running the educational activity.

5. Data sharing
We do not sell personal data. We share only with necessary providers (e.g., payment and email providers), under confidentiality safeguards.

6. Retention
We keep data only as long as needed for the described purposes, then delete or anonymize it.

7. Your rights
You may request access, rectification, erasure or restriction of your data by contacting us.

8. Audio and local storage
The site may use ambient sound and local storage (e.g., music/language preferences). We do not use advertising cookies.

9. Contact
To exercise your rights or ask questions: natalmatico@eudactica.com""",
        "diploma_template_path": "",
        "diploma_name_y_pct": 0.55,
        "diploma_time_y_pct": 0.40,
        "diploma_name_size": 36,
        "diploma_time_size": 24,
        "diploma_text_color": "#0B1D3A",
        "diploma_title_pt": "NATALMÁTICO 2026",
        "diploma_title_en": "X-MATHS Challenge 2026",
        "diploma_subtitle_pt": "Diploma de Participação",
        "diploma_subtitle_en": "Certificate of Participation",
        "diploma_footer_pt": "Parabéns e Feliz Natal! 🎄",
        "diploma_footer_en": "Congratulations and Merry Christmas! 🎄",
        "diploma_message_pt": "",
        "diploma_message_en": "",
        "diploma_layout": {},
        "diplomas_available": True,
        "diploma_unavailable_message_pt": "Diploma indisponível. Volta mais tarde!",
        "diploma_unavailable_message_en": "Diploma unavailable. Come back later!",
        "diploma_qr_caption_pt": "Vê o ranking",
        "diploma_qr_caption_en": "See the ranking",
        "enrollment_price_eur": 0.50,
        "enrollment_price_gbp": 0.40,
        "parental_auth_pdf_pt": "",
        "parental_auth_pdf_en": "",
        "payment_instructions_pt": "Pagamento por transferência bancária:\nSWIFT/BIC: BBPIPTPL\nIBAN (EUDACTICA): PT50 0010 0000 3967 6720 0015 0\nMoeda: EUR\n\nIndique o código da inscrição na descrição da transferência. As credenciais são enviadas após a confirmação do pagamento.",
        "payment_instructions_en": "Bank transfer payment:\nSWIFT/BIC: BBPIPTPL\nIBAN (EUDACTICA): PT50 0010 0000 3967 6720 0015 0\nCurrency: EUR\n\nPlease include your enrollment code in the transfer description. Credentials are sent after the payment is confirmed.",
        "results_show_count": 10,
        "background_gradient": "warm",
        "background_gradient_custom": "",
        "background_overlay_opacity": 40,
        "bg_fit": "cover",
        "bg_position": "center",
        "bg_blur": 0,
        "bg_ken_burns": False,
        "bg_parallax": False,
        "bg_glass": False,
        "bg_blend_mode": "normal",
        "bg_fixed": False,
        "bg_overlay_color": "#ffffff",
        "bg_height_mode": "screen",
        "bg_height_value": "",
        "bg_below_header": True,
        "header_enabled": True,
        "header_autohide": False,
        "side_box_enabled": True,
        "side_box_color": "#FFFFFF",
        "side_box_opacity": 85,
        "side_box_shadow": True,
        "side_alunos_badge_shadow": True,
        "side_docentes_badge_shadow": True,
        "side_alunos_badge_visible": True,
        "side_docentes_badge_visible": True,
        "side_geral_badge_visible": True,
        "side_alunos_title_pt": "Alunos",
        "side_alunos_title_en": "Students",
        "side_alunos_badge_color": "mix_green",
        "side_alunos_badge_icon": "graduation",
        "side_docentes_title_pt": "Docentes",
        "side_docentes_title_en": "Teachers",
        "side_docentes_badge_color": "mix_purple",
        "side_docentes_badge_icon": "graduation",
        "side_alunos_badge_format": "pill",
        "side_alunos_badge_effect": "none",
        "side_alunos_badge_opacity": 100,
        "side_docentes_badge_format": "pill",
        "side_docentes_badge_effect": "none",
        "side_docentes_badge_opacity": 100,
        "side_alunos_badge_ring_enabled": False,
        "side_alunos_badge_ring_color": "#FFFFFF",
        "side_alunos_badge_ring_thickness": 2,
        "side_alunos_badge_ring_size": 40,
        "side_alunos_badge_ring_opacity": 70,
        "side_docentes_badge_ring_enabled": False,
        "side_docentes_badge_ring_color": "#FFFFFF",
        "side_docentes_badge_ring_thickness": 2,
        "side_docentes_badge_ring_size": 40,
        "side_docentes_badge_ring_opacity": 70,
        "side_alunos_badge_ring_anim": "none",
        "side_docentes_badge_ring_anim": "none",
        "side_alunos_badge_tilt": 0,
        "side_docentes_badge_tilt": 0,
        "side_alunos_badge_ring_margin": 10,
        "side_docentes_badge_ring_margin": 10,
        "side_geral_enabled": True,
        "side_geral_cols": 2,
        "side_geral_btn_width": 0,
        "side_geral_btn_height": 0,
        "side_geral_title_pt": "Geral",
        "side_geral_title_en": "General",
        "side_geral_badge_color": "mix_blue",
        "side_geral_badge_icon": "sparkles",
        "side_geral_badge_format": "pill",
        "side_geral_badge_effect": "none",
        "side_geral_badge_opacity": 100,
        "side_geral_badge_shadow": True,
        "side_geral_badge_ring_enabled": False,
        "side_geral_badge_ring_color": "#FFFFFF",
        "side_geral_badge_ring_thickness": 2,
        "side_geral_badge_ring_size": 40,
        "side_geral_badge_ring_opacity": 70,
        "side_geral_badge_ring_anim": "none",
        "side_geral_badge_ring_margin": 10,
        "side_geral_badge_tilt": 0,
        "hero_badge_bg_color": "#FFD93D",
        "hero_badge_text_color": "#0B1D3A",
        "hero_badge_font": "nunito",
        "hero_tagline_color": "#0B1D3A",
        "hero_tagline_font": "nunito",
        "bg2_enabled": False,
        "bg2_image_path": "",
        "bg2_image_path_en": "",
        "bg2_fit": "cover",
        "bg2_position": "center",
        "bg2_blend_mode": "normal",
        "bg2_blur": 0,
        "bg2_opacity": 100,
        "bg2_ken_burns": False,
        "bg2_parallax": False,
        "bg2_anim_mode": "static",
        "bg2_delay": 0,
        "bg2_fade": 1,
        "bg2_visible": 3,
        "bg2_interval": 3,
        "bg_overlays": [],
        "promo_card": {
            "enabled": False,
            "dismissible": True,
            "width": 260,
            "offset_x": 24,
            "offset_y": 24,
            "card_bg1": "#5B2A86",
            "card_bg2": "#2E1248",
            "card_radius": 28,
            "icon_type": "lucide",
            "icon_name": "cart",
            "icon_image": "",
            "icon_bg": "#FFC107",
            "icon_color": "#3D1A5B",
            "show_awning": True,
            "title1_pt": "LOJA", "title1_en": "STORE", "title1_color": "#FFFFFF",
            "title2_pt": "ONLINE", "title2_en": "ONLINE", "title2_color": "#FFD23F",
            "title_font": "luckiest",
            "badge_enabled": True,
            "badge_pt": "at\u00e9 13% OFF!", "badge_en": "up to 13% OFF!",
            "badge_bg": "#E91E8C", "badge_color": "#FFFFFF", "badge_font": "baloo",
            "badge_size": 17, "badge_shape": "pill",
            "subtitle_pt": "PR\u00c9MIOS, ACESS\u00d3RIOS E MUITO MAIS!",
            "subtitle_en": "PRIZES, ACCESSORIES AND MORE!",
            "subtitle_color": "#FFFFFF", "subtitle_font": "baloo",
            "btn_pt": "IR \u00c0 LOJA", "btn_en": "GO TO STORE",
            "btn_link": "", "btn_bg": "#FFC107", "btn_color": "#C1121F", "btn_font": "luckiest",
            "border_enabled": False, "border_color": "#FFD23F", "border_style": "solid", "border_width": 3,
            "shadow_strength": "medium", "anchor": "below_alunos",
            "badge_tilt": 0, "subtitle_tilt": 0, "btn_tilt": 0, "shift_x": -28, "card_view": "flat",
        },
        "side_block_width_pct": 17,
        "side_alunos_top_pct": 6.5,
        "side_alunos_left_pct": 5,
        "side_docentes_top_pct": 6.5,
        "side_docentes_right_pct": 5,
        "contact_email": "",
        "contact_email_en": "",
        "contact_whatsapp": "",
        "contact_whatsapp_en": "",
        "contact_email_enabled": False,
        "contact_whatsapp_enabled": False,
        "whatsapp_default_message_pt": "Olá! Tenho uma questão sobre o NATALMÁTICO.",
        "whatsapp_default_message_en": "Hello! I have a question about X-MATHS Challenge.",
        "quiz_question_font_size": "md",
        "quiz_image_size": "md",
        "quiz_time_up_message_pt": "O tempo terminou!",
        "quiz_time_up_message_en": "Time's up!",
        "quiz_exit_label_pt": "Sair",
        "quiz_exit_label_en": "Exit",
        "quiz_exit_confirm_pt": "Tem a certeza que pretende desistir?",
        "quiz_exit_confirm_en": "Are you sure you want to quit?",
        "quiz_exit_continue_pt": "Continuar",
        "quiz_exit_continue_en": "Continue",
        "quiz_exit_quit_pt": "Desistir",
        "quiz_exit_quit_en": "Give up",
        "music_enabled": True,
        "music_volume": 20,
        "music_path_pt": "",
        "music_path_en": "",
        "blizzard_enabled": False,
        "blizzard_interval": 30,
        "blizzard_duration": 8,
        "blizzard_wind": True,
        "blizzard_start_delay": 0,
        "blizzard_random": False,
        "blizzard_random_max": 10,
        "blizzard_intensity": "medium",
        "blizzard_fade": 3,
    }
    if not doc:
        await db.settings.insert_one(defaults)
        return _clean(defaults)
    # merge missing defaults
    missing = {k: v for k, v in defaults.items() if k not in doc}
    if missing:
        await db.settings.update_one({"id": "global"}, {"$set": missing})
        doc.update(missing)
    return _clean(doc)


# ============= EMAIL =============

@api.post("/admin/send-credential")
async def admin_send_credential(body: SendCredentialReq, request: Request):
    await _ensure_admin(request)
    cred = await db.credentials.find_one({"id": body.credential_id})
    if not cred:
        raise HTTPException(404, "Credential not found")
    quiz = await db.quizzes.find_one({"id": cred["quiz_id"]})
    quiz_name = (quiz.get("name_en") if body.lang == "en" else quiz.get("name_pt")) if quiz else ""
    site_url = body.site_url or os.environ.get("SITE_URL", "")
    subject, html, text = credential_email_html(body.lang, cred["username"], cred["password"], quiz_name, site_url)
    ok = await _send_email(body.email, subject, html, text, lang=body.lang, context="credential_single")
    if ok:
        await db.credentials.update_one({"id": body.credential_id}, {"$set": {"email": body.email}})
    return {"ok": ok}


@api.post("/admin/quizzes/{quiz_id}/send-credentials-bulk")
async def admin_send_credentials_bulk(quiz_id: str, request: Request, lang: str = "pt", site_url: Optional[str] = None):
    await _ensure_admin(request)
    quiz = await db.quizzes.find_one({"id": quiz_id})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    quiz_name = quiz.get("name_en") if lang == "en" else quiz.get("name_pt")
    target_url = site_url or os.environ.get("SITE_URL", "")
    sent, failed, skipped = 0, 0, 0
    cursor = db.credentials.find({"quiz_id": quiz_id}, {"_id": 0}).limit(2000)
    async for c in cursor:
        if not c.get("email"):
            skipped += 1
            continue
        subject, html, text = credential_email_html(lang, c["username"], c["password"], quiz_name, target_url)
        ok = await _send_email(c["email"], subject, html, text, lang=lang, context="credential_bulk")
        if ok:
            sent += 1
        else:
            failed += 1
    return {"sent": sent, "failed": failed, "skipped_no_email": skipped}


# ============= DIPLOMAS =============

async def _ranking_and_score(part: dict) -> tuple[int, int, int]:
    """Return (correct_count, ranking_position, ranking_total) for a participation.
    Completed participants rank by ascending final time; timed-out ones always rank last."""
    quiz_id = part.get("quiz_id")
    total = await db.participations.count_documents({"quiz_id": quiz_id})
    completed_total = await db.participations.count_documents({"quiz_id": quiz_id, "timed_out": {"$ne": True}})
    if part.get("timed_out"):
        return int(part.get("correct_count", 0)), completed_total + 1, total
    final = float(part.get("final_seconds", 0))
    better = await db.participations.count_documents(
        {"quiz_id": quiz_id, "timed_out": {"$ne": True}, "final_seconds": {"$lt": final}}
    )
    return int(part.get("correct_count", 0)), better + 1, total


async def _quiz_avg_seconds(quiz_id: str) -> Optional[float]:
    """Average final time across participants who COMPLETED the quiz (excludes timed-out).
    Uses server-side aggregation to avoid transferring all rows under load."""
    cursor = db.participations.aggregate([
        {"$match": {"quiz_id": quiz_id, "timed_out": {"$ne": True}}},
        {"$group": {"_id": None, "avg": {"$avg": "$final_seconds"}}},
    ])
    rows = await cursor.to_list(1)
    if rows and rows[0].get("avg") is not None:
        return round(float(rows[0]["avg"]), 1)
    return None


# Diploma categories (auto-assigned by classification)
DIPLOMA_CATEGORIES = ["top10", "top20", "top50", "above_avg", "below_avg", "timeout"]
CATEGORY_DEFS = {
    "top10":     {"pt": "Diploma Top 10", "en": "Top 10 Diploma"},
    "top20":     {"pt": "Diploma Top 20", "en": "Top 20 Diploma"},
    "top50":     {"pt": "Diploma Top 50", "en": "Top 50 Diploma"},
    "above_avg": {"pt": "Resultado acima da média", "en": "Above-average result"},
    "below_avg": {"pt": "Resultado abaixo da média", "en": "Below-average result"},
    "timeout":   {"pt": "Tempo esgotado", "en": "Time ran out"},
}


def _diploma_category(part: dict, ranking: int, avg: Optional[float]) -> str:
    if part.get("timed_out"):
        return "timeout"
    if ranking <= 10:
        return "top10"
    if ranking <= 20:
        return "top20"
    if ranking <= 50:
        return "top50"
    final = float(part.get("final_seconds", 0))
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
    cap = settings_doc.get(f"diploma_qr_caption_{lang}") or default_cap
    return url, cap


async def _build_diploma(participation_id: str, lang: str = "pt") -> tuple[bytes, str, str]:
    part = await db.participations.find_one({"id": participation_id})
    if not part:
        raise HTTPException(404, "Participation not found")
    quiz = await db.quizzes.find_one({"id": part["quiz_id"]})
    settings_doc = await get_settings()
    quiz_name = (quiz.get("name_en") if lang == "en" else quiz.get("name_pt")) if quiz else ""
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
    pdf, name, _ = await _build_diploma(participation_id, lang)
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="diploma-{name}.pdf"'})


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
    quiz_name = (quiz.get("name_en") if lang == "en" else quiz.get("name_pt")) if quiz else ""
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
    s = await get_settings()
    if not s.get("diplomas_available", True):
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


async def _teacher_entries(email: str, lang: str):
    """Build the diploma entries for all of a teacher's students (shared by PDF/PNG)."""
    await _ensure_diplomas_available(lang)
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
    # keep the latest participation per username
    latest: dict = {}
    for p in parts:
        u = p.get("username")
        if u and u not in latest:
            latest[u] = p
    if not latest:
        raise HTTPException(404, "Ainda não há diplomas (nenhum aluno concluiu o concurso)." if lang != "en"
                            else "No diplomas yet (no student has completed the contest).")
    settings_doc = await get_settings()
    _, _qr_caption = _diploma_qr("", settings_doc, lang)
    common = {"lang": lang, "layout": settings_doc.get("diploma_layout") or {}, "qr_caption": _qr_caption}
    quiz_cache: dict = {}
    avg_cache: dict = {}
    style_cache: dict = {}
    bytes_cache: dict = {}

    def load_cached(path):
        if not path:
            return None
        if path not in bytes_cache:
            bytes_cache[path] = _load_object_bytes(path)
        return bytes_cache[path]

    entries = []
    completed = sorted([p for p in latest.values() if not p.get("timed_out")], key=lambda x: float(x.get("final_seconds", 0)))
    timed = [p for p in latest.values() if p.get("timed_out")]
    for p in completed + timed:
        qid = p.get("quiz_id")
        if qid not in quiz_cache:
            quiz_cache[qid] = await db.quizzes.find_one({"id": qid})
            avg_cache[qid] = await _quiz_avg_seconds(qid)
        quiz = quiz_cache[qid]
        avg = avg_cache[qid]
        quiz_name = (quiz.get("name_en") if lang == "en" else quiz.get("name_pt")) if quiz else ""
        score, ranking, ranking_total = await _ranking_and_score(p)
        category = _diploma_category(p, ranking, avg)
        if category not in style_cache:
            style_cache[category] = await _diploma_style_for(category, settings_doc, lang)
        style = style_cache[category]
        entries.append({
            "name": p.get("participant_name", ""),
            "final_seconds": None if p.get("timed_out") else float(p.get("final_seconds", 0)),
            "school": p.get("school", ""),
            "quiz_name": quiz_name,
            "ranking": None if p.get("timed_out") else ranking,
            "ranking_total": ranking_total,
            "avg_seconds": avg,
            "template_bytes": load_cached(style["template_path"]),
            "logo_bytes": load_cached(style["logo_path"]),
            "text_color": style["text_color"],
            "title": style["title"],
            "subtitle": style["subtitle"],
            "footer": style["footer"],
            "custom_text": style["message"],
            "qr_url": _diploma_qr(qid, settings_doc, lang)[0],
        })
    return entries, common


@api.post("/diploma/teacher")
async def teacher_diplomas(body: TeacherDiplomaReq, lang: str = "pt"):
    """Req 27: a teacher fetches a single merged PDF with all their students' diplomas."""
    entries, common = await _teacher_entries(body.email, lang)
    pdf = generate_diplomas_pdf(entries, common)
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": 'inline; filename="diplomas-turma.pdf"'})


@api.get("/diploma/teacher/pdf")
async def teacher_diplomas_pdf(email: str, lang: str = "pt"):
    """Direct-download merged PDF (used by an <a download> link, avoids popup blockers)."""
    entries, common = await _teacher_entries(email, lang)
    pdf = generate_diplomas_pdf(entries, common)
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="diplomas-turma.pdf"'})


@api.get("/diploma/teacher/png")
async def teacher_diplomas_png(email: str, lang: str = "pt"):
    """All diplomas as PNGs, bundled in a ZIP (one image per student)."""
    import io, zipfile, re
    entries, common = await _teacher_entries(email, lang)
    pdf = generate_diplomas_pdf(entries, common)
    import fitz  # PyMuPDF
    doc = fitz.open(stream=pdf, filetype="pdf")
    buf = io.BytesIO()
    used = set()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for i in range(doc.page_count):
            pix = doc.load_page(i).get_pixmap(matrix=fitz.Matrix(2.0, 2.0))
            raw = entries[i]["name"] if i < len(entries) else f"diploma-{i+1}"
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
        subject = ("Your X-MATHS diploma" if lang == "en" else "O teu diploma NATALMÁTICO")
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


# ============= ENROLLMENTS (Class) =============

CONFIRMATION_CC = os.environ.get("ENROLLMENT_CC_EMAIL", "natalmatico@eudactica.com")


async def _active_competition_quiz() -> Optional[dict]:
    return await db.quizzes.find_one(
        {"type": "competition", "active": True}, {"_id": 0}, sort=[("order", 1)]
    )


@api.get("/enrollment/config")
async def enrollment_config_public():
    cfg = await db.enrollment_config.find_one({"id": "global"}, {"_id": 0})
    extra_fields = cfg.get("extra_fields", []) if cfg else []
    quizzes = await db.quizzes.find(
        {"type": "competition", "active": True}, {"_id": 0}
    ).sort("order", 1).to_list(200)
    settings_doc = await get_settings()
    quiz_opts = [
        {"id": q["id"], "name_pt": q.get("name_pt", ""), "name_en": q.get("name_en", ""),
         "price_eur": _effective_price(q, "eur", settings_doc),
         "price_gbp": _effective_price(q, "gbp", settings_doc)}
        for q in quizzes
    ]
    return {
        "extra_fields": extra_fields,
        "open": len(quiz_opts) > 0,
        "quizzes": quiz_opts,
    }


@api.post("/enrollment/submit")
async def enrollment_submit(body: EnrollmentSubmit):
    if body.quiz_id:
        quiz = await db.quizzes.find_one({"id": body.quiz_id, "type": "competition", "active": True}, {"_id": 0})
    else:
        quiz = await _active_competition_quiz()
    if not quiz:
        raise HTTPException(400, "As inscrições não estão abertas de momento")
    n = max(1, min(int(body.num_students or 0), 300))
    if not body.teacher_name.strip() or not body.teacher_email.strip() or not body.class_name.strip():
        raise HTTPException(400, "Campos obrigatórios em falta")
    enrollment_id = _gen_id()
    # Unique enrollment code: <SanitizedQuizName>-<sequential per quiz, 3 digits>
    seq = await db.enrollments.count_documents({"quiz_id": quiz["id"]}) + 1
    base = re.sub(r"[^A-Za-z0-9]", "", quiz.get("name_pt", "") or "") or "Quiz"
    code = f"{base}-{seq:03d}"
    teacher_email = body.teacher_email.strip().lower()
    # Generate N unique credentials for the active competition quiz, tagged with this enrollment
    taken: set = set()
    cred_ids = []
    for _ in range(n):
        u, p = await _gen_unique_credential(quiz["id"], taken)
        cdoc = {
            "id": _gen_id(),
            "quiz_id": quiz["id"],
            "email": teacher_email,
            "username": u,
            "password": p,
            "used": False,
            "enrollment_id": enrollment_id,
            "created_at": _now_iso(),
        }
        await db.credentials.insert_one(cdoc)
        cred_ids.append(cdoc["id"])
    doc = {
        "id": enrollment_id,
        "code": code,
        "teacher_name": body.teacher_name.strip(),
        "teacher_email": teacher_email,
        "school": body.school.strip(),
        "class_name": body.class_name.strip(),
        "num_students": n,
        "quiz_id": quiz["id"],
        "quiz_name_pt": quiz.get("name_pt", ""),
        "quiz_name_en": quiz.get("name_en", ""),
        "extra": body.extra or {},
        "credential_ids": cred_ids,
        "payment_confirmed": False,
        "payment_confirmed_at": None,
        "credentials_sent": False,
        "credentials_sent_at": None,
        "created_at": _now_iso(),
    }
    await db.enrollments.insert_one(doc)
    # Automatic confirmation email to teacher + copy to NATALMATICO inbox
    try:
        lang = "en" if (body.lang or "pt").lower() == "en" else "pt"
        quiz_name = quiz.get("name_en") if lang == "en" else quiz.get("name_pt")
        site_url = os.environ.get("SITE_URL", "")
        settings_doc = await get_settings()
        eff_eur = _effective_price(quiz, "eur", settings_doc)
        eff_gbp = _effective_price(quiz, "gbp", settings_doc)
        payment_url = f"{site_url.rstrip('/')}/enroll/payment/{enrollment_id}" if site_url else ""
        subject, html, text = enrollment_confirmation_email_html(
            lang, doc["teacher_name"], doc["class_name"], quiz_name or "", code, n, site_url,
            price_eur=eff_eur, price_gbp=eff_gbp,
            payment_instructions=settings_doc.get(f"payment_instructions_{lang}", "") or settings_doc.get("payment_instructions_pt", ""),
            payment_url=payment_url,
        )
        await _send_email(doc["teacher_email"], subject, html, text, lang=lang, cc=CONFIRMATION_CC, context="enrollment_confirmation")
    except Exception as e:
        logger.error("Enrollment confirmation email failed: %s", e)
    return {"ok": True, "id": enrollment_id, "code": code, "credentials_generated": n}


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
    return [_clean(d) for d in items]


@api.post("/admin/enrollments/{enrollment_id}/confirm-payment")
async def admin_confirm_payment(enrollment_id: str, request: Request):
    await _ensure_admin(request)
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    await db.enrollments.update_one(
        {"id": enrollment_id},
        {"$set": {"payment_confirmed": True, "payment_confirmed_at": _now_iso()}},
    )
    return {"ok": True}


async def _do_send_enrollment_credentials(enrollment_id: str, lang: str = "pt", site_url: Optional[str] = None) -> dict:
    """Send the class credentials email for an enrollment. Shared by admin + payment flows."""
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    creds = await db.credentials.find({"enrollment_id": enrollment_id}, {"_id": 0}).to_list(2000)
    if not creds:
        raise HTTPException(400, "Sem credenciais associadas a esta inscrição")
    quiz_name = enr.get("quiz_name_en") if lang == "en" else enr.get("quiz_name_pt")
    target_url = site_url or os.environ.get("SITE_URL", "")
    subject, html, text = class_credentials_email_html(
        lang, enr.get("teacher_name", ""), enr.get("class_name", ""), quiz_name or "", target_url, creds, enr.get("code", "")
    )
    ok = await _send_email(enr["teacher_email"], subject, html, text, lang=lang, context="enrollment_credentials")
    if ok:
        await db.enrollments.update_one(
            {"id": enrollment_id},
            {"$set": {"credentials_sent": True, "credentials_sent_at": _now_iso()}},
        )
    return {"ok": ok, "count": len(creds)}


@api.post("/admin/enrollments/{enrollment_id}/send-credentials")
async def admin_send_enrollment_credentials(enrollment_id: str, request: Request, lang: str = "pt", site_url: Optional[str] = None):
    await _ensure_admin(request)
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    if not enr.get("payment_confirmed"):
        raise HTTPException(400, "Confirme o pagamento antes de enviar as credenciais")
    return await _do_send_enrollment_credentials(enrollment_id, lang, site_url)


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


def _effective_price(quiz: dict, currency: str, settings_doc: dict) -> float:
    """Per-student price: quiz price if > 0, otherwise the global default from settings."""
    cur = (currency or "eur").lower()
    key = "price_gbp" if cur == "gbp" else "price_eur"
    price = float((quiz or {}).get(key, 0) or 0)
    if price <= 0:
        dkey = "enrollment_price_gbp" if cur == "gbp" else "enrollment_price_eur"
        price = float((settings_doc or {}).get(dkey, 0) or 0)
    return round(price, 2)


async def _enrollment_amount(quiz: dict, num_students: int, currency: str) -> float:
    """Server-side amount = per-student price × number of students (price never trusted from frontend)."""
    settings_doc = await get_settings()
    price = _effective_price(quiz, currency, settings_doc)
    return round(price * max(1, int(num_students or 0)), 2)


@api.get("/enrollment/{enrollment_id}/payment-info")
async def enrollment_payment_info(enrollment_id: str):
    enr = await db.enrollments.find_one({"id": enrollment_id}, {"_id": 0})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    quiz = await db.quizzes.find_one({"id": enr.get("quiz_id")}, {"_id": 0}) or {}
    settings_doc = await get_settings()
    n = int(enr.get("num_students", 0))
    eff_eur = _effective_price(quiz, "eur", settings_doc)
    eff_gbp = _effective_price(quiz, "gbp", settings_doc)
    return {
        "id": enr["id"],
        "code": enr.get("code", ""),
        "teacher_name": enr.get("teacher_name", ""),
        "class_name": enr.get("class_name", ""),
        "quiz_name_pt": enr.get("quiz_name_pt", ""),
        "quiz_name_en": enr.get("quiz_name_en", ""),
        "num_students": n,
        "price_eur": eff_eur,
        "price_gbp": eff_gbp,
        "amount_eur": round(eff_eur * n, 2),
        "amount_gbp": round(eff_gbp * n, 2),
        "payment_confirmed": bool(enr.get("payment_confirmed")),
        "credentials_sent": bool(enr.get("credentials_sent")),
        "payment_method": enr.get("payment_method", ""),
        "payment_instructions_pt": settings_doc.get("payment_instructions_pt", ""),
        "payment_instructions_en": settings_doc.get("payment_instructions_en", ""),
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
            oh.netloc == sh.netloc or oh.netloc.endswith(".emergentagent.com")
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
    quiz = await db.quizzes.find_one({"id": enr.get("quiz_id")}, {"_id": 0}) or {}
    currency = "gbp" if (body.currency or "eur").lower() == "gbp" else "eur"
    amount = await _enrollment_amount(quiz, enr.get("num_students", 0), currency)
    if amount <= 0:
        raise HTTPException(400, "Este concurso não tem preço definido para esta moeda.")
    host_url = str(request.base_url)
    webhook_url = f"{host_url.rstrip('/')}/api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=os.environ["STRIPE_API_KEY"], webhook_url=webhook_url)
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
    """Idempotently mark an enrollment paid and email credentials. Shared by all online providers."""
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr or enr.get("credentials_sent"):
        return
    await db.enrollments.update_one(
        {"id": enrollment_id},
        {"$set": {"payment_confirmed": True, "payment_confirmed_at": _now_iso(), "payment_method": provider}},
    )
    try:
        await _do_send_enrollment_credentials(enrollment_id, lang)
    except Exception as e:
        logger.error("Auto-send credentials after payment failed: %s", e)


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
    stripe_checkout = StripeCheckout(api_key=os.environ["STRIPE_API_KEY"], webhook_url=webhook_url)
    cs = await stripe_checkout.get_checkout_status(session_id)
    await _process_paid_session(session_id, cs.payment_status, cs.status)
    return {"status": cs.status, "payment_status": cs.payment_status,
            "amount_total": cs.amount_total, "currency": cs.currency}


@api.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    body = await request.body()
    sig = request.headers.get("Stripe-Signature")
    stripe_checkout = StripeCheckout(api_key=os.environ["STRIPE_API_KEY"], webhook_url="")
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


def _paypal_base() -> str:
    return "https://api-m.paypal.com" if os.environ.get("PAYPAL_MODE", "live") == "live" else "https://api-m.sandbox.paypal.com"


async def _paypal_token() -> str:
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(
            f"{_paypal_base()}/v1/oauth2/token",
            auth=(os.environ["PAYPAL_CLIENT_ID"], os.environ["PAYPAL_SECRET"]),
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
    quiz = await db.quizzes.find_one({"id": enr.get("quiz_id")}, {"_id": 0}) or {}
    currency = "GBP" if (body.currency or "eur").lower() == "gbp" else "EUR"
    amount = await _enrollment_amount(quiz, enr.get("num_students", 0), currency.lower())
    if amount <= 0:
        raise HTTPException(400, "Este concurso não tem preço definido para esta moeda.")
    origin = _safe_origin(body.origin_url)
    token = await _paypal_token()
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(
            f"{_paypal_base()}/v2/checkout/orders",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json={
                "intent": "CAPTURE",
                "purchase_units": [{
                    "reference_id": enrollment_id,
                    "amount": {"currency_code": currency, "value": f"{amount:.2f}"},
                    "description": f"{enr.get('quiz_name_pt', 'Concurso')} - {enr.get('class_name', '')}",
                }],
                "application_context": {
                    "brand_name": "NATALMATICO",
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
            f"{_paypal_base()}/v2/checkout/orders/{order_id}/capture",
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
    if enr.get("payment_confirmed"):
        raise HTTPException(400, "Esta inscrição já foi paga.")
    quiz = await db.quizzes.find_one({"id": enr.get("quiz_id")}, {"_id": 0}) or {}
    amount = await _enrollment_amount(quiz, enr.get("num_students", 0), "eur")
    if amount <= 0:
        raise HTTPException(400, "Este concurso não tem preço definido em EUR.")
    order_id = _ifthenpay_order_id()
    async with httpx.AsyncClient(timeout=25) as client:
        r = await client.post(
            "https://api.ifthenpay.com/spg/payment/mbway",
            json={
                "mbWayKey": os.environ["IFTHENPAY_MBWAY_KEY"],
                "orderId": order_id,
                "amount": f"{amount:.2f}",
                "mobileNumber": body.mobile.strip(),
                "email": enr.get("teacher_email", ""),
                "description": f"NATALMATICO {enr.get('class_name', '')}"[:100],
            },
        )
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


@api.get("/payments/ifthenpay/mbway/status/{request_id}")
async def ifthenpay_mbway_status(request_id: str):
    tx = await db.payment_transactions.find_one({"session_id": request_id, "provider": "mbway"})
    if not tx:
        raise HTTPException(404, "Transação não encontrada")
    async with httpx.AsyncClient(timeout=25) as client:
        r = await client.get(
            "https://api.ifthenpay.com/spg/payment/mbway/status",
            params={"mbWayKey": os.environ["IFTHENPAY_MBWAY_KEY"], "requestId": request_id},
        )
    data = r.json() if r.content else {}
    status_code = str(data.get("Status", ""))
    paid = status_code == "000"
    await db.payment_transactions.update_one(
        {"session_id": request_id}, {"$set": {"payment_status": "paid" if paid else "pending", "updated_at": _now_iso()}}
    )
    if paid and tx.get("payment_status") != "paid":
        await _fulfil_enrollment_payment(tx["enrollment_id"], "mbway", (tx.get("metadata") or {}).get("lang", "pt"))
    return {"paid": paid, "status": status_code, "message": data.get("Message", "")}


@api.post("/payments/enrollment/{enrollment_id}/ifthenpay/multibanco")
async def ifthenpay_multibanco_create(enrollment_id: str, lang: str = "pt"):
    enr = await db.enrollments.find_one({"id": enrollment_id})
    if not enr:
        raise HTTPException(404, "Inscrição não encontrada")
    if enr.get("payment_confirmed"):
        raise HTTPException(400, "Esta inscrição já foi paga.")
    quiz = await db.quizzes.find_one({"id": enr.get("quiz_id")}, {"_id": 0}) or {}
    amount = await _enrollment_amount(quiz, enr.get("num_students", 0), "eur")
    if amount <= 0:
        raise HTTPException(400, "Este concurso não tem preço definido em EUR.")
    order_id = _ifthenpay_order_id()
    async with httpx.AsyncClient(timeout=25) as client:
        r = await client.post(
            "https://ifthenpay.com/api/multibanco/reference/init",
            json={
                "mbKey": os.environ["IFTHENPAY_MB_KEY"],
                "orderId": order_id,
                "amount": f"{amount:.2f}",
                "description": f"NATALMATICO {enr.get('class_name', '')}"[:100],
                "expiryDays": 5,
            },
        )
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


@api.get("/webhook/ifthenpay")
async def ifthenpay_callback(request: Request):
    params = dict(request.query_params)
    anti = os.environ.get("IFTHENPAY_ANTIPHISHING_KEY", "")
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

async def _ifthenpay_is_paid(tx: dict) -> bool:
    """Query Ifthenpay 'List of Payments' (read-only) to check if a tx was paid.
    Filtered strictly by our reference/orderId so it never depends on other sites."""
    bo_key = os.environ.get("IFTHENPAY_BACKOFFICE_KEY", "")
    if not bo_key:
        return False
    payload = {"boKey": bo_key}
    if tx.get("reference"):
        payload["reference"] = tx["reference"]
    elif tx.get("ifthenpay_order_id"):
        payload["orderId"] = tx["ifthenpay_order_id"]
    else:
        return False
    try:
        async with httpx.AsyncClient(timeout=25) as client:
            r = await client.post("https://api.ifthenpay.com/v2/payments/read", json=payload)
        rows = r.json() if r.content else []
        if not isinstance(rows, list):
            rows = rows.get("payments") or rows.get("Data") or rows.get("data") or []
        for row in rows:
            if row.get("paymentDate") or row.get("PaymentDate"):
                return True
    except Exception as e:
        logger.error("Ifthenpay read error: %s", e)
    return False


async def _sync_ifthenpay_payments() -> int:
    """Mark pending Multibanco/PIX transactions as paid if Ifthenpay confirms them. Returns count fulfilled."""
    if not os.environ.get("IFTHENPAY_BACKOFFICE_KEY", ""):
        return 0
    pending = await db.payment_transactions.find(
        {"provider": {"$in": ["multibanco", "pix"]}, "payment_status": "pending"}
    ).to_list(500)
    fulfilled = 0
    for tx in pending:
        if await _ifthenpay_is_paid(tx):
            await db.payment_transactions.update_one(
                {"id": tx["id"]}, {"$set": {"payment_status": "paid", "status": "complete", "updated_at": _now_iso()}}
            )
            await _fulfil_enrollment_payment(tx["enrollment_id"], tx.get("provider", "ifthenpay"),
                                             (tx.get("metadata") or {}).get("lang", "pt"))
            fulfilled += 1
    return fulfilled


async def _ifthenpay_poll_loop():
    """Background loop: confirm Multibanco/PIX payments every few minutes."""
    while True:
        try:
            await asyncio.sleep(300)  # 5 minutes
            n = await _sync_ifthenpay_payments()
            if n:
                logger.info("Ifthenpay poll: confirmed %d payment(s)", n)
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error("Ifthenpay poll loop error: %s", e)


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
    out = []
    for t in txs:
        e = by_id.get(t.get("enrollment_id"), {})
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
            "teacher_name": e.get("teacher_name", ""),
            "teacher_email": e.get("teacher_email", ""),
            "class_name": e.get("class_name", ""),
            "school": e.get("school", ""),
            "quiz_name": e.get("quiz_name_pt", ""),
            "num_students": e.get("num_students", 0),
            "enrollment_code": e.get("code", ""),
            "credentials_sent": bool(e.get("credentials_sent")),
        })
    return out






@api.get("/admin/quizzes/{quiz_id}/credentials/export")
async def admin_export_credentials(quiz_id: str, request: Request):
    await _ensure_admin(request)
    import io
    from openpyxl import Workbook
    rows = await list_credentials(quiz_id, request)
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


# ============= NEWSLETTER =============

class NewsletterSubscribe(BaseModel):
    email: str
    consent: bool = True
    source: Optional[str] = "footer"


@api.post("/newsletter/subscribe")
async def newsletter_subscribe(body: NewsletterSubscribe):
    email = (body.email or "").strip().lower()
    if "@" not in email or "." not in email:
        raise HTTPException(400, "Email inválido")
    if not body.consent:
        raise HTTPException(400, "É necessário aceitar para subscrever")
    existing = await db.newsletter_subscribers.find_one({"email": email})
    if existing:
        return {"ok": True, "already": True}
    await db.newsletter_subscribers.insert_one({
        "id": str(uuid.uuid4()),
        "email": email,
        "source": body.source or "footer",
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"ok": True, "already": False}


@api.get("/admin/newsletter")
async def admin_newsletter_list(request: Request):
    await _ensure_admin(request)
    items = await db.newsletter_subscribers.find({}, {"_id": 0}).sort("created_at", -1).to_list(5000)
    return items



# ============= HOME BUTTONS (custom main-screen buttons) =============

@api.get("/home-buttons")
async def list_home_buttons():
    items = await db.home_buttons.find(
        {"active": {"$ne": False}, "visible": {"$ne": False}}, {"_id": 0}
    ).sort("order", 1).to_list(200)
    return [_clean(d) for d in items]


# ----- Fixed (built-in) main-screen buttons -----
FIXED_BUTTON_DEFS = [
    {"key": "train", "label_pt": "Sou aluno e quero treinar", "label_en": "I'm a student and want to train", "color": "coral", "subtitle_pt": "Pratica quizzes para te divertires", "subtitle_en": "Practice quizzes for fun"},
    {"key": "compete", "label_pt": "Sou aluno e quero participar no NATALMÁTICO 26", "label_en": "I'm a student and want to compete in X-MATHS 26", "color": "teal", "subtitle_pt": "Entra com a tua credencial", "subtitle_en": "Log in with your credential"},
    {"key": "enroll", "label_pt": "Sou professor e quero inscrever a minha turma", "label_en": "I'm a teacher and want to enroll my class", "color": "pine", "subtitle_pt": "Inscreve a turma no concurso", "subtitle_en": "Enroll your class in the contest"},
    {"key": "rules", "label_pt": "Sou professor e quero saber as regras", "label_en": "I'm a teacher and want to know the rules", "color": "gold", "subtitle_pt": "Lê as regras do concurso", "subtitle_en": "Read the contest rules"},
    {"key": "results", "label_pt": "Quero saber os resultados", "label_en": "I want to know the results", "color": "midnight", "subtitle_pt": "Vê o ranking dos melhores", "subtitle_en": "See the top rankings"},
    {"key": "student_diploma", "label_pt": "Sou aluno e quero o meu diploma", "label_en": "I am a student and want my diploma", "color": "gold", "subtitle_pt": "Entra com a tua credencial", "subtitle_en": "Log in with your credential"},
    {"key": "teacher_diploma", "label_pt": "Sou professor e quero os diplomas dos meus alunos", "label_en": "I am a teacher and want my students' diplomas", "color": "pine", "subtitle_pt": "Indica o teu email", "subtitle_en": "Enter your email"},
]


async def _fixed_buttons_list():
    out = []
    for i, d in enumerate(FIXED_BUTTON_DEFS):
        cfg = await db.home_fixed_buttons.find_one({"id": d["key"]}, {"_id": 0}) or {}
        out.append({
            "key": d["key"],
            "label_pt": cfg.get("label_pt") or d["label_pt"],
            "label_en": cfg.get("label_en") or d["label_en"],
            "subtitle_pt": cfg.get("subtitle_pt") if cfg.get("subtitle_pt") is not None else d["subtitle_pt"],
            "subtitle_en": cfg.get("subtitle_en") if cfg.get("subtitle_en") is not None else d["subtitle_en"],
            "color": cfg.get("color") or d["color"],
            "format": cfg.get("format") or "clay",
            "effect": cfg.get("effect") or "lift",
            "icon": cfg.get("icon") or "",
            "active": cfg.get("active", True),
            "visible": cfg.get("visible", True),
            "order": cfg.get("order", i),
        })
    out.sort(key=lambda x: x["order"])
    return out


@api.get("/home-fixed-buttons")
async def list_home_fixed_buttons():
    return await _fixed_buttons_list()


@api.put("/admin/home-fixed-buttons/{key}")
async def admin_update_fixed_button(key: str, body: FixedButtonUpdate, request: Request):
    await _ensure_admin(request)
    if key not in [d["key"] for d in FIXED_BUTTON_DEFS]:
        raise HTTPException(404, "Botão fixo inválido")
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    upd["id"] = key
    await db.home_fixed_buttons.update_one({"id": key}, {"$set": upd}, upsert=True)
    return {"ok": True}


@api.get("/admin/home-buttons")
async def admin_list_home_buttons(request: Request):
    await _ensure_admin(request)
    items = await db.home_buttons.find({}, {"_id": 0}).sort("order", 1).to_list(200)
    return [_clean(d) for d in items]


@api.post("/admin/home-buttons")
async def admin_create_home_button(body: HomeButtonCreate, request: Request):
    await _ensure_admin(request)
    doc = body.model_dump()
    doc["id"] = _gen_id()
    doc["created_at"] = _now_iso()
    await db.home_buttons.insert_one(doc)
    return _clean(doc)


@api.put("/admin/home-buttons/{btn_id}")
async def admin_update_home_button(btn_id: str, body: HomeButtonUpdate, request: Request):
    await _ensure_admin(request)
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    if upd:
        await db.home_buttons.update_one({"id": btn_id}, {"$set": upd})
    doc = await db.home_buttons.find_one({"id": btn_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Not found")
    return _clean(doc)


@api.delete("/admin/home-buttons/{btn_id}")
async def admin_delete_home_button(btn_id: str, request: Request):
    await _ensure_admin(request)
    await db.home_buttons.delete_one({"id": btn_id})
    return {"ok": True}


# ----- Side buttons ("Botões X") — corner columns on the home page -----
@api.get("/side-buttons")
async def list_side_buttons():
    items = await db.side_buttons.find(
        {"active": {"$ne": False}}, {"_id": 0}
    ).sort("order", 1).to_list(200)
    return [_clean(d) for d in items]


@api.get("/admin/side-buttons")
async def admin_list_side_buttons(request: Request):
    await _ensure_admin(request)
    items = await db.side_buttons.find({}, {"_id": 0}).sort("order", 1).to_list(200)
    return [_clean(d) for d in items]


@api.post("/admin/side-buttons")
async def admin_create_side_button(body: SideButtonCreate, request: Request):
    await _ensure_admin(request)
    doc = body.model_dump()
    doc["id"] = _gen_id()
    doc["created_at"] = _now_iso()
    await db.side_buttons.insert_one(doc)
    return _clean(doc)


@api.put("/admin/side-buttons/{btn_id}")
async def admin_update_side_button(btn_id: str, body: SideButtonUpdate, request: Request):
    await _ensure_admin(request)
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    if upd:
        await db.side_buttons.update_one({"id": btn_id}, {"$set": upd})
    doc = await db.side_buttons.find_one({"id": btn_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Not found")
    return _clean(doc)


@api.post("/admin/side-buttons/{btn_id}/duplicate")
async def admin_duplicate_side_button(btn_id: str, request: Request):
    await _ensure_admin(request)
    src = await db.side_buttons.find_one({"id": btn_id}, {"_id": 0})
    if not src:
        raise HTTPException(404, "Not found")
    src.pop("id", None)
    src["id"] = _gen_id()
    src["order"] = (src.get("order", 0) or 0) + 1
    src["created_at"] = _now_iso()
    src["label_pt"] = (src.get("label_pt") or "") + " (cópia)"
    src["label_en"] = (src.get("label_en") or "") + " (copy)"
    await db.side_buttons.insert_one(src)
    return _clean(src)


@api.delete("/admin/side-buttons/{btn_id}")
async def admin_delete_side_button(btn_id: str, request: Request):
    await _ensure_admin(request)
    await db.side_buttons.delete_one({"id": btn_id})
    return {"ok": True}


@api.put("/admin/settings")
async def admin_update_settings(body: SettingsUpdate, request: Request):
    await _ensure_admin(request)
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    if upd:
        await db.settings.update_one({"id": "global"}, {"$set": upd}, upsert=True)
    return await get_settings()


@api.get("/admin/settings/base")
async def admin_get_base_settings(request: Request):
    """Raw base settings (without the 'Definições X' overlay) for the legacy editor."""
    await _ensure_admin(request)
    return await _base_settings()


@api.get("/admin/settings_x")
async def admin_get_settings_x(request: Request):
    """The 'Definições X' overlay (sparse: only fields explicitly set override the base)."""
    await _ensure_admin(request)
    overlay = await db.settings.find_one({"id": "x_overlay"}, {"_id": 0})
    if not overlay:
        return {}
    overlay.pop("id", None)
    return overlay


@api.put("/admin/settings_x")
async def admin_update_settings_x(request: Request):
    """Merge provided fields into the overlay. Only fields sent here override the base settings."""
    await _ensure_admin(request)
    body = await request.json()
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Corpo inválido")
    upd = {k: v for k, v in body.items() if k not in ("id", "_id")}
    if upd:
        await db.settings.update_one({"id": "x_overlay"}, {"$set": upd}, upsert=True)
    return await admin_get_settings_x(request)


# --- Configuration Export / Import (preview -> production migration) ---------
CONFIG_COLLECTIONS = ["settings", "site_texts", "side_buttons", "home_buttons",
                      "home_fixed_buttons", "diploma_configs", "enrollment_config"]
CONTENT_COLLECTIONS = ["quizzes", "questions"]


def _collect_storage_paths(value, out: set):
    """Recursively gather all storage object paths (start with APP_NAME/) inside a doc."""
    if isinstance(value, str):
        if value.startswith(f"{APP_NAME}/"):
            out.add(value)
    elif isinstance(value, dict):
        for v in value.values():
            _collect_storage_paths(v, out)
    elif isinstance(value, list):
        for v in value:
            _collect_storage_paths(v, out)


@api.get("/admin/config/export")
async def admin_config_export(request: Request, include_content: bool = True):
    """Export all site configuration (+ optional quizzes/questions) and the referenced
    media files (base64) as a single JSON bundle for importing into another environment."""
    await _ensure_admin(request)
    import base64
    cols = list(CONFIG_COLLECTIONS) + (CONTENT_COLLECTIONS if include_content else [])
    collections: dict = {}
    paths: set = set()
    for name in cols:
        docs = await db[name].find({}, {"_id": 0}).to_list(10000)
        collections[name] = docs
        for d in docs:
            _collect_storage_paths(d, paths)
    files: dict = {}
    for p in sorted(paths):
        try:
            data, ct = get_object(p)
        except Exception:
            continue
        rec = await db.files.find_one({"storage_path": p}, {"_id": 0})
        files[p] = {
            "content_type": (rec or {}).get("content_type") or ct or "application/octet-stream",
            "original_filename": (rec or {}).get("original_filename", ""),
            "data_b64": base64.b64encode(data).decode("ascii"),
        }
    bundle = {
        "version": 1,
        "app_name": APP_NAME,
        "exported_at": _now_iso(),
        "include_content": include_content,
        "collections": collections,
        "files": files,
    }
    import json as _json
    payload = _json.dumps(bundle).encode("utf-8")
    return Response(content=payload, media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="natalmatico-config-{_now_iso()[:10]}.json"'})


@api.post("/admin/config/import")
async def admin_config_import(request: Request, file: UploadFile = File(...)):
    """Import a configuration bundle: re-upload media files to this environment's storage
    and apply the configuration. Config collections are replaced; quizzes/questions are
    upserted by id (production-only content is preserved)."""
    await _ensure_admin(request)
    import base64, json as _json
    raw = await file.read()
    try:
        bundle = _json.loads(raw.decode("utf-8"))
    except Exception:
        raise HTTPException(400, "Ficheiro inválido (não é JSON)")
    if not isinstance(bundle, dict) or "collections" not in bundle:
        raise HTTPException(400, "Bundle de configuração inválido")

    report = {"files": 0, "files_failed": 0, "collections": {}}

    # 1) Restore media files into this environment's storage + db.files index.
    for path, meta in (bundle.get("files") or {}).items():
        try:
            data = base64.b64decode(meta["data_b64"])
            ct = meta.get("content_type") or "application/octet-stream"
            put_object(path, data, ct)
            await db.files.update_one(
                {"storage_path": path},
                {"$set": {
                    "id": _gen_id(),
                    "storage_path": path,
                    "original_filename": meta.get("original_filename", ""),
                    "content_type": ct,
                    "size": len(data),
                    "is_deleted": False,
                    "created_at": _now_iso(),
                }},
                upsert=True,
            )
            report["files"] += 1
        except Exception as e:
            logger.error(f"Import file failed {path}: {e}")
            report["files_failed"] += 1

    # 2) Apply configuration collections.
    for name, docs in (bundle.get("collections") or {}).items():
        if not isinstance(docs, list):
            continue
        clean = [{k: v for k, v in d.items() if k != "_id"} for d in docs]
        if name in CONFIG_COLLECTIONS:
            await db[name].delete_many({})
            if clean:
                await db[name].insert_many(clean)
        elif name in CONTENT_COLLECTIONS:
            for d in clean:
                if d.get("id"):
                    await db[name].update_one({"id": d["id"]}, {"$set": d}, upsert=True)
        else:
            continue
        report["collections"][name] = len(clean)

    return {"ok": True, "report": report}



@api.post("/admin/i18n/sync-pt-to-en")
async def sync_i18n_pt_to_en(request: Request):
    """Copy the whole Home configuration PT -> EN: AI-translate every text field,
    copy non-logo media assets, keep links and EN logo images. Idempotent."""
    await _ensure_admin(request)
    from i18n_sync import collect_translatable, translate_strings

    text_jobs = []        # (node, en_key, pt_value)
    docs_to_write = []    # (collection_name, filter, doc)

    base = await db.settings.find_one({"id": "global"})
    if base:
        text_jobs += collect_translatable(base)
        docs_to_write.append(("settings", {"id": "global"}, base))
    overlay = await db.settings.find_one({"id": "x_overlay"})
    if overlay:
        text_jobs += collect_translatable(overlay)
        docs_to_write.append(("settings", {"id": "x_overlay"}, overlay))
    side = await db.side_buttons.find({}).to_list(1000)
    for sb in side:
        text_jobs += collect_translatable(sb)
        docs_to_write.append(("side_buttons", {"id": sb.get("id")}, sb))

    texts = await db.site_texts.find({}).to_list(2000)
    text_text_jobs = []   # (text_doc, pt_value)
    for tdoc in texts:
        pt = tdoc.get("pt")
        if isinstance(pt, str) and pt.strip():
            text_text_jobs.append((tdoc, pt))

    all_strings = [pt for (_n, _ek, pt) in text_jobs] + [pt for (_t, pt) in text_text_jobs]
    translations = await translate_strings(all_strings)

    i = 0
    for (node, ek, _pt) in text_jobs:
        node[ek] = translations[i]
        i += 1
    for (tdoc, _pt) in text_text_jobs:
        tdoc["en"] = translations[i]
        i += 1

    for (coll, filt, doc) in docs_to_write:
        d = {k: v for k, v in doc.items() if k != "_id"}
        await db[coll].update_one(filt, {"$set": d}, upsert=True)
    for (tdoc, _pt) in text_text_jobs:
        await db.site_texts.update_one({"key": tdoc.get("key")}, {"$set": {"en": tdoc.get("en")}})

    return {
        "ok": True,
        "translated_fields": len(text_jobs),
        "translated_texts": len(text_text_jobs),
        "side_buttons": len(side),
    }



# ============= EMAIL LOGS (audit) =============

@api.get("/admin/email-logs")
async def admin_email_logs(request: Request, limit: int = 200):
    await _ensure_admin(request)
    items = await db.email_logs.find({}, {"_id": 0}).sort("created_at", -1).to_list(min(max(limit, 1), 1000))
    total = await db.email_logs.count_documents({})
    failed = await db.email_logs.count_documents({"ok": False})
    return {"items": items, "total": total, "failed": failed}


class EmailLogDelete(BaseModel):
    ids: List[str]


@api.post("/admin/email-logs/delete")
async def admin_email_logs_delete(body: EmailLogDelete, request: Request):
    await _ensure_admin(request)
    if not body.ids:
        return {"deleted": 0}
    r = await db.email_logs.delete_many({"id": {"$in": body.ids}})
    return {"deleted": r.deleted_count}


@api.delete("/admin/email-logs/{log_id}")
async def admin_email_log_delete_one(log_id: str, request: Request):
    await _ensure_admin(request)
    r = await db.email_logs.delete_one({"id": log_id})
    return {"deleted": r.deleted_count}


# ============= DIPLOMA CONFIGS (per category) =============

class DiplomaConfigUpdate(BaseModel):
    active: Optional[bool] = None
    template_path: Optional[str] = None
    logo_path: Optional[str] = None
    title_pt: Optional[str] = None
    title_en: Optional[str] = None
    subtitle_pt: Optional[str] = None
    subtitle_en: Optional[str] = None
    footer_pt: Optional[str] = None
    footer_en: Optional[str] = None
    message_pt: Optional[str] = None
    message_en: Optional[str] = None
    text_color: Optional[str] = None


@api.get("/admin/diploma-configs")
async def admin_get_diploma_configs(request: Request):
    await _ensure_admin(request)
    out = []
    for cat in DIPLOMA_CATEGORIES:
        cfg = await db.diploma_configs.find_one({"id": cat}, {"_id": 0}) or {}
        out.append({
            "category": cat,
            "label_pt": CATEGORY_DEFS[cat]["pt"],
            "label_en": CATEGORY_DEFS[cat]["en"],
            "active": cfg.get("active", True),
            "template_path": cfg.get("template_path", ""),
            "logo_path": cfg.get("logo_path", ""),
            "title_pt": cfg.get("title_pt", ""), "title_en": cfg.get("title_en", ""),
            "subtitle_pt": cfg.get("subtitle_pt", ""), "subtitle_en": cfg.get("subtitle_en", ""),
            "footer_pt": cfg.get("footer_pt", ""), "footer_en": cfg.get("footer_en", ""),
            "message_pt": cfg.get("message_pt", ""), "message_en": cfg.get("message_en", ""),
            "text_color": cfg.get("text_color", ""),
        })
    return out


@api.put("/admin/diploma-configs/{category}")
async def admin_put_diploma_config(category: str, body: DiplomaConfigUpdate, request: Request):
    await _ensure_admin(request)
    if category not in DIPLOMA_CATEGORIES:
        raise HTTPException(404, "Categoria inválida")
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    upd["id"] = category
    await db.diploma_configs.update_one({"id": category}, {"$set": upd}, upsert=True)
    return await db.diploma_configs.find_one({"id": category}, {"_id": 0})


# ============= SMTP CONFIG (admin-managed email credentials) =============

class SmtpConfigUpdate(BaseModel):
    provider: Optional[str] = None
    sendgrid_api_key: Optional[str] = None
    sendgrid_region: Optional[str] = None
    host: Optional[str] = None
    port: Optional[int] = None
    use_ssl: Optional[bool] = None
    pt_user: Optional[str] = None
    pt_pass: Optional[str] = None
    pt_from: Optional[str] = None
    en_user: Optional[str] = None
    en_pass: Optional[str] = None
    en_from: Optional[str] = None


class SmtpTestReq(BaseModel):
    to: str
    lang: str = "pt"


@api.get("/admin/smtp-config")
async def admin_get_smtp_config(request: Request):
    await _ensure_admin(request)
    cfg = await db.smtp_config.find_one({"id": "smtp"}, {"_id": 0}) or {}
    # Never expose stored passwords; only report whether they are set.
    return {
        "provider": cfg.get("provider") or os.environ.get("EMAIL_PROVIDER", "smtp"),
        "sendgrid_key_set": bool(cfg.get("sendgrid_api_key") or os.environ.get("SENDGRID_API_KEY")),
        "sendgrid_region": cfg.get("sendgrid_region") or os.environ.get("SENDGRID_REGION", "global"),
        "host": cfg.get("host", "") or os.environ.get("SMTP_HOST", ""),
        "port": cfg.get("port") or int(os.environ.get("SMTP_PORT", "465") or 465),
        "use_ssl": cfg.get("use_ssl", True),
        "pt_user": cfg.get("pt_user", "") or os.environ.get("SMTP_PT_USER", ""),
        "pt_from": cfg.get("pt_from", "") or os.environ.get("SMTP_PT_FROM", ""),
        "en_user": cfg.get("en_user", "") or os.environ.get("SMTP_EN_USER", ""),
        "en_from": cfg.get("en_from", "") or os.environ.get("SMTP_EN_FROM", ""),
        "pt_pass_set": bool(cfg.get("pt_pass") or os.environ.get("SMTP_PT_PASS")),
        "en_pass_set": bool(cfg.get("en_pass") or os.environ.get("SMTP_EN_PASS")),
        "using_db_config": bool(cfg),
    }


@api.put("/admin/smtp-config")
async def admin_put_smtp_config(body: SmtpConfigUpdate, request: Request):
    await _ensure_admin(request)
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    # Keep existing secrets when the field is left blank.
    for pw in ("pt_pass", "en_pass", "sendgrid_api_key"):
        if pw in upd and upd[pw] == "":
            upd.pop(pw)
    upd["id"] = "smtp"
    await db.smtp_config.update_one({"id": "smtp"}, {"$set": upd}, upsert=True)
    return await admin_get_smtp_config(request)


@api.post("/admin/smtp-config/test")
async def admin_test_smtp(body: SmtpTestReq, request: Request):
    await _ensure_admin(request)
    smtp_cfg = await db.smtp_config.find_one({"id": "smtp"}, {"_id": 0}) or {}
    subject = "Teste SMTP — NATALMÁTICO" if body.lang != "en" else "SMTP test — X-MATHS Challenge"
    html = ("<div style='font-family:Arial,sans-serif'><h2 style='color:#FF6B6B'>NATALMÁTICO</h2>"
            "<p>Este é um email de teste. Se o recebeu, a configuração SMTP está a funcionar! 🎉</p></div>")
    ok, error = send_email(body.to, subject, html, "Teste de configuração SMTP.", lang=body.lang, config=smtp_cfg)
    try:
        await db.email_logs.insert_one({
            "id": _gen_id(), "to": body.to, "cc": "", "subject": subject,
            "lang": body.lang, "context": "smtp_test", "ok": bool(ok),
            "error": error or "", "created_at": _now_iso(),
        })
    except Exception:
        pass
    return {"ok": bool(ok), "error": error or ""}


# ============= HEALTH =============

@api.get("/")
async def root():
    return {"name": "NATALMATICO API", "ok": True}


@api.get("/admin/metrics")
async def admin_metrics(request: Request):
    """Live health & metrics dashboard data (admin-only)."""
    await _ensure_admin(request)
    import time as _time

    # DB ping latency
    db_ok = True
    t0 = _time.perf_counter()
    try:
        await db.command("ping")
    except Exception:
        db_ok = False
    ping_ms = round((_time.perf_counter() - t0) * 1000, 1)

    now = datetime.now(timezone.utc)
    iso_1h = (now - timedelta(hours=1)).isoformat()
    iso_24h = (now - timedelta(hours=24)).isoformat()
    iso_5m = (now - timedelta(minutes=5)).isoformat()
    iso_1m = (now - timedelta(minutes=1)).isoformat()

    totals = {
        "participations": await db.participations.count_documents({}),
        "credentials": await db.credentials.count_documents({}),
        "enrollments": await db.enrollments.count_documents({}),
        "quizzes": await db.quizzes.count_documents({}),
    }
    activity = {
        "last_1m": await db.participations.count_documents({"submitted_at": {"$gte": iso_1m}}),
        "last_5m": await db.participations.count_documents({"submitted_at": {"$gte": iso_5m}}),
        "last_1h": await db.participations.count_documents({"submitted_at": {"$gte": iso_1h}}),
        "last_24h": await db.participations.count_documents({"submitted_at": {"$gte": iso_24h}}),
    }

    # Hourly submission histogram for the last 24h (always 24 buckets, zero-filled)
    hour_now = now.replace(minute=0, second=0, microsecond=0)
    pipeline = [
        {"$match": {"submitted_at": {"$gte": iso_24h}}},
        {"$addFields": {"_dt": {"$toDate": "$submitted_at"}}},
        {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%dT%H", "date": "$_dt"}}, "count": {"$sum": 1}}},
    ]
    raw = {}
    try:
        async for row in db.participations.aggregate(pipeline):
            raw[row["_id"]] = row["count"]
    except Exception:
        raw = {}
    timeline = []
    for i in range(24):
        bucket = hour_now - timedelta(hours=23 - i)
        key = bucket.strftime("%Y-%m-%dT%H")
        timeline.append({"hour": bucket.strftime("%H:00"), "count": raw.get(key, 0)})

    quizzes = await db.quizzes.find(
        {}, {"_id": 0, "id": 1, "name_pt": 1, "name_en": 1, "type": 1, "active": 1}
    ).sort("order", 1).to_list(500)
    per_quiz = []
    for q in quizzes:
        qid = q["id"]
        total = await db.participations.count_documents({"quiz_id": qid})
        completed = await db.participations.count_documents({"quiz_id": qid, "timed_out": {"$ne": True}})
        timed_out = await db.participations.count_documents({"quiz_id": qid, "timed_out": True})
        creds = await db.credentials.count_documents({"quiz_id": qid})
        avg = await _quiz_avg_seconds(qid)
        per_quiz.append({
            "quiz_id": qid,
            "name_pt": q.get("name_pt", ""),
            "name_en": q.get("name_en", ""),
            "type": q.get("type", ""),
            "active": bool(q.get("active")),
            "credentials": creds,
            "participations": total,
            "completed": completed,
            "timed_out": timed_out,
            "avg_seconds": avg,
        })

    return {
        "ok": db_ok,
        "server_time": now.isoformat(),
        "db": {"ok": db_ok, "ping_ms": ping_ms},
        "totals": totals,
        "activity": activity,
        "timeline": timeline,
        "per_quiz": per_quiz,
    }


# ============= STARTUP =============

async def ensure_indexes():
    """Create indexes for hot-path queries (idempotent). Critical for the December
    peak (~2000 concurrent users taking timed quizzes)."""
    try:
        # users — auth lookups by email
        await db.users.create_index("email")
        # teacher/parent accounts
        await db.accounts.create_index("email")
        await db.accounts.create_index("id")
        await db.accounts.create_index("google_sub")
        await db.accounts.create_index("facebook_sub")
        # quizzes — fetched by id constantly; listed by type/active and ordered
        await db.quizzes.create_index("id")
        await db.quizzes.create_index([("type", 1), ("active", 1)])
        await db.quizzes.create_index("order")
        # questions — loaded per quiz
        await db.questions.create_index("quiz_id")
        await db.questions.create_index("id")
        # credentials — HOT during contest login/start/submit
        await db.credentials.create_index([("quiz_id", 1), ("username", 1)])
        await db.credentials.create_index([("username", 1), ("password", 1)])
        await db.credentials.create_index("id")
        await db.credentials.create_index("email")
        await db.credentials.create_index("enrollment_id")
        await db.credentials.create_index([("quiz_id", 1), ("is_test", 1)])
        # participations — HOTTEST during contest (submit + ranking)
        await db.participations.create_index([("quiz_id", 1), ("username", 1)])
        await db.participations.create_index([("quiz_id", 1), ("timed_out", 1), ("final_seconds", 1)])
        await db.participations.create_index([("quiz_id", 1), ("submitted_at", 1)])
        await db.participations.create_index([("username", 1), ("submitted_at", -1)])
        await db.participations.create_index("id")
        # participants — looked up by id on submit
        await db.participants.create_index("id")
        # enrollments
        await db.enrollments.create_index("quiz_id")
        await db.enrollments.create_index("id")
        await db.enrollments.create_index("created_at")
        # payments
        await db.payment_transactions.create_index("session_id")
        await db.payment_transactions.create_index("ifthenpay_order_id")
        await db.payment_transactions.create_index("reference")
        await db.payment_transactions.create_index("created_at")
        # misc
        await db.home_buttons.create_index("order")
        await db.side_buttons.create_index([("group", 1), ("order", 1)])
        await db.site_texts.create_index("key")
        await db.newsletter_subscribers.create_index("email")
        logger.info("Indexes ensured")
    except Exception as e:
        logger.warning(f"ensure_indexes failed (non-fatal): {e}")


@app.on_event("startup")
async def on_startup():
    # Seed admin
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@natalmatico.pt").lower()
    admin_password = os.environ.get("ADMIN_PASSWORD", "Natal2026!")
    existing = await db.users.find_one({"email": admin_email})
    if not existing:
        await db.users.insert_one({
            "id": _gen_id(),
            "email": admin_email,
            "password_hash": hash_password(admin_password),
            "role": "admin",
            "created_at": _now_iso(),
        })
        logger.info(f"Seeded admin: {admin_email}")
    elif not verify_password(admin_password, existing["password_hash"]):
        await db.users.update_one(
            {"email": admin_email},
            {"$set": {"password_hash": hash_password(admin_password)}},
        )
        logger.info("Admin password updated from .env")

    # Seed default site texts (idempotent: only insert missing keys)
    for key, vals in DEFAULT_TEXTS.items():
        existing = await db.site_texts.find_one({"key": key})
        if not existing:
            await db.site_texts.insert_one({
                "key": key, "pt": vals["pt"], "en": vals["en"], "updated_at": _now_iso(),
            })

    # Seed default GERAL side buttons (idempotent: only if none exist yet)
    if await db.side_buttons.count_documents({"group": "geral"}) == 0:
        for i, (pt, en, color, icon) in enumerate([
            ("Novidades", "News", "coral", "sparkles"),
            ("Passatempo", "Giveaway", "teal", "gift"),
        ]):
            await db.side_buttons.insert_one({
                "id": _gen_id(), "group": "geral",
                "label_pt": pt, "label_en": en, "subtitle_pt": "", "subtitle_en": "",
                "icon": icon, "color": color, "format": "clay", "effect": "lift", "size": "sm",
                "title_size": 0, "subtitle_size": 0,
                "link_type": "internal", "link_url": "/", "active": True, "order": i,
                "created_at": _now_iso(),
            })
        logger.info("Seeded default GERAL side buttons")

    # Seed settings
    await get_settings()

    # Ensure DB indexes (critical for high-concurrency December peak)
    await ensure_indexes()

    # Init storage (non-fatal)
    init_storage()
    # Start Ifthenpay payment poller (Multibanco/PIX confirmation without callback)
    asyncio.create_task(_ifthenpay_poll_loop())
    logger.info("Startup complete")


@app.on_event("shutdown")
async def on_shutdown():
    client.close()


app.include_router(api)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)
