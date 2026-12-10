"""Shared Pydantic request/response models used across route modules."""
from typing import Optional, List
from pydantic import BaseModel, ConfigDict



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
    model_config = ConfigDict(extra="allow")
    name_pt: str
    name_en: str
    type: str  # "training" or "competition"
    active: bool = True
    order: int = 0
    global_time_seconds: int = 300  # total time for the whole quiz
    penalty_seconds: int = 90        # penalty per wrong answer (applies to every question in this quiz)
    question_order: str = "created"  # "created" | "random"
    questions_count: int = 0         # questions drawn per play (0 = all)
    pdf_path: str = ""               # downloadable quiz PDF
    icon: str = ""                   # lucide icon name for the card
    icon_color: str = ""             # hex color for the card icon (empty = auto-cycle)
    price_eur: float = 0
    price_gbp: float = 0
    ranking_enabled: bool = True
    ranking_top_n: int = 10


class QuizUpdate(BaseModel):
    model_config = ConfigDict(extra="allow")
    name_pt: Optional[str] = None
    name_en: Optional[str] = None
    active: Optional[bool] = None
    order: Optional[int] = None
    global_time_seconds: Optional[int] = None
    penalty_seconds: Optional[int] = None
    question_order: Optional[str] = None
    questions_count: Optional[int] = None
    pdf_path: Optional[str] = None
    icon: Optional[str] = None
    icon_color: Optional[str] = None
    price_eur: Optional[float] = None
    price_gbp: Optional[float] = None
    ranking_enabled: Optional[bool] = None
    ranking_top_n: Optional[int] = None


class QuestionCreate(BaseModel):
    model_config = ConfigDict(extra="allow")
    image_path: str
    question_pt: str
    question_en: str
    options_pt: List[str]  # 5
    options_en: List[str]
    correct_index: int
    order: int = 0
    active: bool = True
    identification: str = ""


class QuestionUpdate(BaseModel):
    model_config = ConfigDict(extra="allow")
    image_path: Optional[str] = None
    question_pt: Optional[str] = None
    question_en: Optional[str] = None
    options_pt: Optional[List[str]] = None
    options_en: Optional[List[str]] = None
    correct_index: Optional[int] = None
    order: Optional[int] = None
    active: Optional[bool] = None
    identification: Optional[str] = None


class QuestionImport(BaseModel):
    source_question_id: str


class QuizQuestionAdd(BaseModel):
    question_id: str


class QuizQuestionReorder(BaseModel):
    ids: List[str]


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
    br: Optional[str] = ""


class SettingsUpdate(BaseModel):
    model_config = ConfigDict(extra="allow")
    snow_enabled: Optional[bool] = None
    light_motes_enabled: Optional[bool] = None
    # Site languages offered to visitors (subset of pt, br, en) + main language
    active_langs: Optional[List[str]] = None
    default_lang: Optional[str] = None
    light_motes_count: Optional[int] = None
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
    header_logo_ring_enabled: Optional[bool] = None
    header_logo_ring_thickness: Optional[int] = None
    header_logo_ring_gap: Optional[int] = None
    header_logo_ring_animation: Optional[str] = None
    header_logo_ring_speed: Optional[float] = None
    header_logo_ring_direction: Optional[str] = None
    header_logo_ring_intensity: Optional[int] = None
    header_logo_ring_color: Optional[str] = None
    header_logo_ring_color2: Optional[str] = None
    header_logo_ring_glow_color: Optional[str] = None
    header_logo_link: Optional[str] = None
    header_logo_size: Optional[int] = None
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
    intro_overlay_color: Optional[str] = None
    intro_anim_speed: Optional[float] = None
    intro_language_select: Optional[bool] = None
    intro_caption_pt: Optional[str] = None
    intro_caption_en: Optional[str] = None
    header_ticker_enabled: Optional[bool] = None
    header_ticker_pt: Optional[str] = None
    header_ticker_en: Optional[str] = None
    header_ticker_speed: Optional[int] = None
    header_ticker_bg: Optional[str] = None
    header_ticker_color: Optional[str] = None
    header_ticker_font: Optional[str] = None
    header_ticker_size: Optional[int] = None
    header_extra_text_pt: Optional[str] = None
    header_extra_text_en: Optional[str] = None
    header_brand_title_pt: Optional[str] = None
    header_brand_title_en: Optional[str] = None
    header_brand_subtitle_pt: Optional[str] = None
    header_brand_subtitle_en: Optional[str] = None
    header_brand_subtitle_link: Optional[str] = None
    header_extra_text_link: Optional[str] = None
    header_brand_url: Optional[str] = None  # legacy; kept for backwards compatibility, no longer surfaced in admin UI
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
    enrollment_price_pt: Optional[float] = None
    enrollment_price_br: Optional[float] = None
    enrollment_price_en: Optional[float] = None
    enrollment_currency_pt: Optional[str] = None
    enrollment_currency_br: Optional[str] = None
    enrollment_currency_en: Optional[str] = None
    parental_auth_pdf_pt: Optional[str] = None
    parental_auth_pdf_en: Optional[str] = None
    payment_instructions_pt: Optional[str] = None
    payment_instructions_en: Optional[str] = None
    payment_instructions_br: Optional[str] = None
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
    music_path_br: Optional[str] = None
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
    label_en: str = ""
    label_br: str = ""
    type: str = "text"  # text | textarea | email | number
    required: bool = False


class EnrollmentConfigUpdate(BaseModel):
    extra_fields: List[EnrollmentField]


class FormConfigUpdate(BaseModel):
    title_pt: str = ""
    title_en: str = ""
    title_br: str = ""
    subtitle_pt: str = ""
    subtitle_en: str = ""
    subtitle_br: str = ""
    success_pt: str = ""
    success_en: str = ""
    success_br: str = ""
    fields: List[EnrollmentField] = []


class EnrollmentItem(BaseModel):
    quiz_id: str
    num_students: int


class EnrollmentSubmit(BaseModel):
    quiz_id: Optional[str] = None
    teacher_name: str
    teacher_email: str
    school: str
    class_name: str = ""
    num_students: int = 0
    items: List[EnrollmentItem] = []
    country: str = "Portugal"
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
    btn_width: Optional[int] = None
    btn_height: Optional[int] = None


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
    btn_width: Optional[int] = None
    btn_height: Optional[int] = None

