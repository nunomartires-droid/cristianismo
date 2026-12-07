"""Effective site settings: base config overlaid with the 'Definições X' overlay."""
from fastapi import Request, Response
from pydantic import BaseModel
from core import api, db, _clean, _ensure_admin
from cache_util import ttl_cache, invalidate

# Raw secret keys that must NEVER be exposed in the public /settings response.
_TEACHER_PW_KEYS = ("teacher_pw_training", "teacher_pw_competition")


async def _load_effective_settings():
    """Fetch base + overlay and return the sanitized public payload."""
    base = await _base_settings()
    overlay = await db.settings.find_one({"id": "x_overlay"})
    if overlay:
        for k, v in overlay.items():
            if k in ("id", "_id"):
                continue
            if v is None or v == "":
                continue
            base[k] = v
    # Never leak the raw teacher passwords; expose only whether one is required.
    base["teacher_pw_training_required"] = bool((base.get("teacher_pw_training") or "").strip())
    base["teacher_pw_competition_required"] = bool((base.get("teacher_pw_competition") or "").strip())
    for k in _TEACHER_PW_KEYS:
        base.pop(k, None)
    return _clean(base)


@api.get("/settings")
async def get_settings(response: Response = None):
    """Public/effective settings: base overlaid with 'Definições X' (X wins per non-empty field).

    A 5 s in-process TTL cache absorbs traffic spikes (thousands of concurrent
    page loads only hit Mongo once every 5 s per worker). CDN layer on top adds
    a 10 s edge cache with stale-while-revalidate, so a single admin change
    propagates within ~5–15 s.
    """
    payload = await ttl_cache("settings-effective", 5, _load_effective_settings)
    if response is not None:
        response.headers["Cache-Control"] = "public, max-age=10, stale-while-revalidate=30"
    return payload


class TeacherPwReq(BaseModel):
    teacher_pw_training: str = ""
    teacher_pw_competition: str = ""
    teacher_pw_prompt_training_pt: str = ""
    teacher_pw_prompt_training_br: str = ""
    teacher_pw_prompt_training_en: str = ""
    teacher_pw_prompt_competition_pt: str = ""
    teacher_pw_prompt_competition_br: str = ""
    teacher_pw_prompt_competition_en: str = ""


@api.get("/admin/teacher-passwords")
async def admin_get_teacher_passwords(request: Request):
    await _ensure_admin(request)
    s = await _base_settings()
    keys = list(_TEACHER_PW_KEYS) + [
        "teacher_pw_prompt_training_pt", "teacher_pw_prompt_training_br", "teacher_pw_prompt_training_en",
        "teacher_pw_prompt_competition_pt", "teacher_pw_prompt_competition_br", "teacher_pw_prompt_competition_en",
    ]
    return {k: s.get(k, "") for k in keys}


@api.put("/admin/teacher-passwords")
async def admin_set_teacher_passwords(body: TeacherPwReq, request: Request):
    await _ensure_admin(request)
    upd = {k: (v or "").strip() if "prompt" not in k else (v or "") for k, v in body.model_dump().items()}
    await db.settings.update_one({"id": "global"}, {"$set": upd}, upsert=True)
    invalidate("settings-effective")
    return {"ok": True}


class VerifyPwReq(BaseModel):
    type: str  # "training" | "competition"
    password: str = ""


@api.post("/quiz/verify-teacher-password")
async def verify_teacher_password(body: VerifyPwReq):
    s = await _base_settings()
    key = "teacher_pw_training" if body.type == "training" else "teacher_pw_competition"
    stored = (s.get(key) or "").strip()
    if not stored:
        return {"ok": True}  # no password set → access allowed
    return {"ok": (body.password or "").strip() == stored}


async def _base_settings():
    doc = await db.settings.find_one({"id": "global"})
    defaults = {
        "id": "global", "snow_enabled": False, "light_motes_enabled": True, "light_motes_count": 34, "confetti_enabled": True,
        "lights_enabled": False, "fireworks_enabled": False, "sparkles_enabled": True,
        "ranking_top_n": 10, "show_school_in_ranking": True,
        "background_image_path": "", "background_image_path_en": "",
        "logo_image_path_pt": "", "logo_image_path_en": "",
        "header_logo_path_pt": "", "header_logo_path_en": "",
        "header_logo_ring_variant": "rainbow",
        "header_logo_ring_enabled": True,
        "header_logo_ring_thickness": 3,
        "header_logo_ring_gap": 2,
        "header_logo_ring_animation": "glow",
        "header_logo_ring_speed": 6,
        "header_logo_ring_direction": "normal",
        "header_logo_ring_intensity": 25,
        "header_logo_ring_color": "#000000",
        "header_logo_ring_color2": "",
        "header_logo_ring_glow_color": "#ff00c8",
        "header_logo_link": "",
        "header_logo_size": 56,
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
        "header_ticker_speed": 40,
        "header_ticker_bg": "#0B1D3A",
        "header_ticker_color": "#C8A24B",
        "header_ticker_font": "Nunito",
        "header_ticker_size": 16,
        "header_extra_text_pt": "",
        "header_extra_text_en": "",
        "share_button_enabled": True,
        "share_button_url": "https://app.emergent.sh/showcase/builderfest-kevin/e272523d-2e13-40ca-9a82-2daa22c323cc?ref=nuno406061&utm_source=share",
        "share_button_label": "Builder Fest",
        "header_brand_title_pt": "",
        "header_brand_title_en": "",
        "header_brand_subtitle_pt": "",
        "header_brand_subtitle_en": "",
        "header_brand_subtitle_link": "",
        "header_extra_text_link": "",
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
        "enrollment_price_pt": 0.50,
        "enrollment_price_br": 2.50,
        "enrollment_price_en": 0.40,
        "enrollment_currency_pt": "eur",
        "enrollment_currency_br": "brl",
        "enrollment_currency_en": "gbp",
        "parental_auth_pdf_pt": "",
        "parental_auth_pdf_en": "",
        "payment_instructions_pt": "Pagamento por transferência bancária:\nSWIFT/BIC: BBPIPTPL\nIBAN (EUDACTICA): PT50 0010 0000 3967 6720 0015 0\nMoeda: EUR\n\nIndique o código da inscrição na descrição da transferência. As credenciais são enviadas após a confirmação do pagamento.",
        "payment_instructions_en": "Bank transfer payment:\nSWIFT/BIC: BBPIPTPL\nIBAN (EUDACTICA): PT50 0010 0000 3967 6720 0015 0\nCurrency: EUR\n\nPlease include your enrollment code in the transfer description. Credentials are sent after the payment is confirmed.",
        "payment_instructions_br": "Pagamento via PIX ou transferência:\nChave PIX: (a definir)\n\nInforme o código da inscrição na descrição. As credenciais são enviadas após a confirmação do pagamento.",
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
        "side_centro_top_pct": 42,
        "side_centro_width_pct": 24,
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
        "quiz_image_width_pct": 70,
        "quiz_image_aspect": "auto",
        "quiz_image_fit": "contain",
        "quiz_question_text_px": 22,
        "quiz_answer_text_px": 16,
        "quiz_answer_color": "snow",
        "quiz_answer_format": "soft",
        "quiz_answer_effect": "lift",
        "quiz_answer_font": "fredoka",
        "quiz_col_left": 2,
        "quiz_col_center": 11,
        "quiz_col_right": 5,
        "quiz_side_vcenter": False,
        "main_hero": {"enabled": False},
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
        "music_path_br": "",
        "teacher_pw_training": "",
        "teacher_pw_competition": "",
        "teacher_pw_prompt_training_pt": "Introduza a senha de professor por favor!",
        "teacher_pw_prompt_training_br": "Introduza a senha de professor por favor!",
        "teacher_pw_prompt_training_en": "Please enter the teacher password!",
        "teacher_pw_prompt_competition_pt": "Introduza a senha de professor por favor!",
        "teacher_pw_prompt_competition_br": "Introduza a senha de professor por favor!",
        "teacher_pw_prompt_competition_en": "Please enter the teacher password!",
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


