"""Apply the "Olimpíada" visual theme to the site settings (preview DB).

Layout mirrors the production site (natalmatico.eudactica.com): hero with
image on the right, button band with two side characters, "about" block with
4 illustrated cards, info strip and footer. Colours, fonts, images and effects
follow the new youth-olympiad theme (sky blue / deep blue / orange / sage).

A backup of the current settings is stored first in
db.settings {id: "backup_pre_olimpiada"} (overlay + global) so it can be
restored with --restore.

Usage:  python scripts/apply_olimpiada_theme.py [--restore]
"""
import asyncio
import os
import sys
import json
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

IMG = {
    "bg": "natalmatico/images/bd9a17f6-ff9e-47c5-8dfb-57deac253759.jpg",
    "emblem_small": "natalmatico/images/033af37b-3cbf-44b2-a1cf-4e2639c72e20.png",
    "emblem": "natalmatico/images/b0638c30-713e-4273-8992-d699977ddbb9.png",
    "card_desafios": "natalmatico/images/68bc5df3-4a56-456a-80e4-a11fcb3f3226.png",
    "card_aprender": "natalmatico/images/9cdfdc39-76d1-41e4-adef-d990d5db5ef6.png",
    "card_equipa": "natalmatico/images/a88769ad-1cd3-4579-a39c-0f30348c614a.png",
    "card_premios": "natalmatico/images/6974731a-1aa2-4962-97a0-cca0a813cb23.png",
    "side_left": "natalmatico/images/3571ee59-d60d-4832-b0b3-178faec8dfcb.png",
    "side_right": "natalmatico/images/a172ec23-f777-4568-8e15-6f5398dcf441.png",
}

SKY, BLUE, INK, ORANGE, AMBER, SAGE, TEAL, CREAM = (
    "#3FA0D8", "#10609F", "#0E2A47", "#F08A1C", "#F2A93B", "#6FAF80", "#3BB0B0", "#FBF6EC")

TXT_PT = ("Uma olimpíada para jovens curiosos! Perguntas sobre história, cultura, valores e as grandes "
          "histórias que atravessam os séculos, pensadas para desafiar e fazer pensar. Treina sozinho, "
          "participa com a tua turma e descobre até onde chega o teu conhecimento — com espírito de "
          "equipa, respeito e muita diversão.")
TXT_BR = ("Uma olimpíada para jovens curiosos! Perguntas sobre história, cultura, valores e as grandes "
          "histórias que atravessam os séculos, pensadas para desafiar e fazer pensar. Treine sozinho, "
          "participe com sua turma e descubra até onde vai o seu conhecimento — com espírito de equipe, "
          "respeito e muita diversão.")
TXT_EN = ("An olympiad for curious young minds! Questions about history, culture, values and the great "
          "stories that have crossed the centuries, designed to challenge and make you think. Practise on "
          "your own, take part with your class and find out how far your knowledge can go — with team "
          "spirit, respect and lots of fun.")


def main_hero() -> dict:
    return {
        "enabled": True, "max_width": 1120, "align": "left",
        "main_img": IMG["emblem"], "main_img_en": IMG["emblem"], "main_img_show": True,
        "main_img_w": 430, "main_img_x": 60, "main_img_y": 0,
        "top_show": True, "top_pt": "★ BEM-VINDO À", "top_en": "★ WELCOME TO THE", "top_br": "★ BEM-VINDO À",
        "top_font": "lexend", "top_size": 17, "top_color": ORANGE, "top_effect": "none",
        "top_align": "left", "top_x": 0, "top_y": 0, "top_lh": 1.25,
        "l1_show": True, "l1_pt": "OLIMPÍADA", "l1_en": "OLYMPIAD", "l1_br": "OLIMPÍADA",
        "l1_font": "dosis", "l1_size": 64, "l1_color": BLUE, "l1_effect": "none",
        "l1_align": "left", "l1_x": 0, "l1_y": 0, "l1_lh": 1.0,
        "l1_colors_pt": [], "l1_colors_en": [], "l1_colors_br": [],
        "l2_show": True, "l2_pt": "CONCURSO 2026", "l2_en": "CHALLENGE 2026", "l2_br": "CONCURSO 2026",
        "l2_font": "dosis", "l2_size": 50, "l2_color": SKY, "l2_effect": "none",
        "l2_align": "left", "l2_x": 0, "l2_y": 0, "l2_lh": 1.05,
        "l2_colors_pt": [], "l2_colors_en": [], "l2_colors_br": [],
        "l3_show": True, "l3_pt": "1.º e 2.º Ciclos", "l3_en": "For young students", "l3_br": "Ensino Fundamental",
        "l3_font": "lexend", "l3_size": 24, "l3_color": INK, "l3_effect": "none",
        "l3_align": "left", "l3_x": 0, "l3_y": 0, "l3_lh": 1.3,
        "l3_colors_pt": [], "l3_colors_en": [], "l3_colors_br": [],
        "txt_show": True, "txt_pt": TXT_PT, "txt_en": TXT_EN, "txt_br": TXT_BR,
        "txt_font": "lexend", "txt_size": 19, "txt_color": "#3B4A5C", "txt_effect": "none",
        "txt_align": "left", "txt_x": 0, "txt_y": 0, "txt_lh": 1.55,
        "b1_show": True, "b1_pt": "INSCRIÇÃO DE ALUNOS", "b1_en": "REGISTER STUDENTS", "b1_br": "INSCRIÇÃO DE ALUNOS",
        "b1_sub_pt": "ATÉ 30 DE NOVEMBRO", "b1_sub_en": "Deadline: 30 November", "b1_sub_br": "ATÉ 30 DE NOVEMBRO",
        "b1_font": "dosis", "b1_size": 20, "b1_color": "#FFFFFF", "b1_bg": ORANGE, "b1_shape": "pill",
        "b1_icon": "users", "b1_effect": "none", "b1_x": 0, "b1_y": 0,
        "b1_action": "route", "b1_route": "/enroll", "b1_link": "", "b1_popup_pt": "", "b1_popup_en": "", "b1_video": "",
        "b2_show": False, "b2_pt": "RANKING", "b2_en": "RANKING", "b2_sub_pt": "", "b2_sub_en": "",
        "b2_font": "dosis", "b2_size": 16, "b2_color": BLUE, "b2_bg": "#FFFFFF", "b2_shape": "pill",
        "b2_icon": "book", "b2_effect": "none", "b2_x": 0, "b2_y": 0,
        "b2_action": "route", "b2_route": "/results", "b2_link": "", "b2_popup_pt": "", "b2_popup_en": "", "b2_video": "",
        # Button band with the two side characters
        "band_show": True, "btn_columns": 3, "band_gap": 64,
        "left_img": IMG["side_left"], "left_img_show": True, "left_img_w": 140, "left_img_x": 0, "left_img_y": 0,
        "right_img": IMG["side_right"], "right_img_show": True, "right_img_w": 140, "right_img_x": 0, "right_img_y": 0,
        "buttons": [
            {"id": "b1", "show": True, "label_pt": "SOU ALUNO", "label_en": "I AM A STUDENT", "label_br": "SOU ALUNO",
             "sub_pt": "QUERO PARTICIPAR!", "sub_en": "I WANT TO COMPETE!", "sub_br": "QUERO PARTICIPAR!",
             "bg": ORANGE, "color": "#FFFFFF", "icon": "users", "action": "route", "route": "/compete", "size": 16, "state": "active"},
            {"id": "b2", "show": True, "label_pt": "DIPLOMAS EM MASSA", "label_en": "BULK DIPLOMAS", "label_br": "DIPLOMAS EM LOTE",
             "sub_pt": "PARA PROFESSORES", "sub_en": "FOR TEACHERS", "sub_br": "PARA PROFESSORES",
             "bg": SKY, "color": "#FFFFFF", "icon": "diploma", "action": "diploma_teacher", "route": "/results", "size": 16, "state": "dimmed"},
            {"id": "b4", "show": True, "label_pt": "PARTICIPAR É FÁCIL!", "label_en": "RULES", "label_br": "PARTICIPAR É FÁCIL!",
             "sub_pt": "REGULAMENTO", "sub_en": "IT'S EASY TO TAKE PART!", "sub_br": "REGULAMENTO",
             "bg": BLUE, "color": "#FFFFFF", "icon": "book", "action": "route", "route": "/rules", "size": 16},
            {"id": "b5", "show": True, "label_pt": "TREINAR", "label_en": "PRACTICE", "label_br": "PRATICAR",
             "sub_pt": "DESAFIOS PARA PRATICAR", "sub_en": "PRACTICE CHALLENGES", "sub_br": "DESAFIOS PARA PRATICAR",
             "bg": SAGE, "color": "#FFFFFF", "icon": "game", "action": "route", "route": "/train", "size": 16},
            {"id": "b6", "show": True, "label_pt": "RESULTADOS", "label_en": "RESULTS", "label_br": "RESULTADOS",
             "sub_pt": "RANKING DOS MELHORES", "sub_en": "TOP RANKING", "sub_br": "RANKING DOS MELHORES",
             "bg": AMBER, "color": INK, "icon": "trophy", "action": "route", "route": "/results", "size": 16},
        ],
        # "About" block
        "about_show": True, "about_bg": "#EAF4FB", "about_max_width": 1180, "about_gap": 96,
        "about_label_pt": "A OLIMPÍADA", "about_label_en": "THE OLYMPIAD", "about_label_br": "A OLIMPÍADA",
        "about_label_star": True, "about_label_color": ORANGE, "about_label_font": "lexend",
        "about_title_pt": "Aprender, pensar e crescer juntos!", "about_title_en": "Learn, think and grow together!",
        "about_title_br": "Aprender, pensar e crescer juntos!",
        "about_title_color": BLUE, "about_title_font": "dosis", "about_title_size": 30, "about_title_lh": 1.1,
        "about_text_pt": ("Mais do que uma competição, a olimpíada é um convite a descobrir, questionar e ligar ideias. "
                          "Cada desafio junta conhecimento, raciocínio e trabalho em equipa, num ambiente de jogo "
                          "saudável onde todos podem brilhar."),
        "about_text_br": ("Mais do que uma competição, a olimpíada é um convite para descobrir, questionar e ligar ideias. "
                          "Cada desafio junta conhecimento, raciocínio e trabalho em equipe, num ambiente de jogo "
                          "saudável onde todos podem brilhar."),
        "about_text_en": ("More than a competition, the olympiad is an invitation to discover, ask questions and connect "
                          "ideas. Every challenge brings together knowledge, reasoning and teamwork in a healthy game "
                          "where everyone can shine."),
        "about_text_color": INK, "about_text_font": "lexend", "about_text_size": 17, "about_text_align": "left",
        "about_text_lh": 1.65, "about_align": "left",
        "about_btn_show": True, "about_btn_pt": "VER REGULAMENTO", "about_btn_en": "SEE THE RULES", "about_btn_br": "VER REGULAMENTO",
        "about_btn_bg": BLUE, "about_btn_color": "#FFFFFF", "about_btn_font": "dosis",
        "about_btn_action": "route", "about_btn_route": "/rules", "about_btn_link": "",
        "about_btn_popup_pt": "", "about_btn_popup_en": "", "about_btn_video": "",
        "about_cols": 4, "about_card_title_color": BLUE, "about_card_text_color": INK,
        "about_card_accent": ORANGE, "about_card_bg": "#FFFFFF",
        "about_cards": [
            {"id": "ac1", "show": True, "img": IMG["card_desafios"], "title_pt": "DESAFIOS DIVERTIDOS", "title_en": "FUN CHALLENGES",
             "title_br": "DESAFIOS DIVERTIDOS", "desc_pt": "Perguntas que fazem pensar.", "desc_en": "Questions that make you think.",
             "desc_br": "Perguntas que fazem pensar."},
            {"id": "ac2", "show": True, "img": IMG["card_aprender"], "title_pt": "APRENDIZAGEM ATIVA", "title_en": "ACTIVE LEARNING",
             "title_br": "APRENDIZAGEM ATIVA", "desc_pt": "Descobrir histórias e culturas.", "desc_en": "Discover stories and cultures.",
             "desc_br": "Descobrir histórias e culturas."},
            {"id": "ac3", "show": True, "img": IMG["card_equipa"], "title_pt": "TRABALHO EM EQUIPA", "title_en": "TEAMWORK",
             "title_br": "TRABALHO EM EQUIPE", "desc_pt": "Juntos chegamos mais longe.", "desc_en": "Together we go further.",
             "desc_br": "Juntos chegamos mais longe."},
            {"id": "ac4", "show": True, "img": IMG["card_premios"], "title_pt": "COMPETIÇÃO SAUDÁVEL", "title_en": "HEALTHY COMPETITION",
             "title_br": "COMPETIÇÃO SAUDÁVEL", "desc_pt": "Valorizar o esforço e o progresso.", "desc_en": "Celebrate effort and progress.",
             "desc_br": "Valorizar o esforço e o progresso."},
        ],
        # Info strip
        "strip_show": True, "strip_bg": BLUE, "strip_max_width": 1180, "strip_gap": 60, "strip_radius": 80,
        "strip_icon_color": AMBER, "strip_title_color": AMBER, "strip_title_font": "dosis", "strip_text_color": "#FFFFFF",
        "strip_cols": 3, "strip_cta_show": True, "strip_cta_action": "route", "strip_cta_route": "/enroll",
        "strip_cta_link": "", "strip_cta_popup_pt": "", "strip_cta_popup_en": "", "strip_cta_video": "",
        "strip_items": [
            {"id": "si1", "show": True, "icon": "calendar", "title_pt": "INSCRIÇÕES", "title_en": "REGISTRATIONS",
             "title_br": "INSCRIÇÕES", "sub_pt": "até 30 de novembro de 2026", "sub_en": "until 30 November 2026",
             "sub_br": "até 30 de novembro de 2026"},
            {"id": "si2", "show": True, "icon": "trophy", "title_pt": "PARTICIPA E GANHA", "title_en": "JOIN AND WIN",
             "title_br": "PARTICIPE E GANHE", "sub_pt": "Prémios e diplomas oficiais!", "sub_en": "Prizes and official diplomas!",
             "sub_br": "Prêmios e diplomas oficiais!"},
            {"id": "si3", "show": True, "icon": "info", "title_pt": "DÚVIDAS?", "title_en": "QUESTIONS?",
             "title_br": "DÚVIDAS?", "sub_pt": "Fala connosco", "sub_en": "Get in touch", "sub_br": "Fale conosco"},
        ],
    }


def overlay() -> dict:
    return {
        "main_hero": main_hero(),
        # Effects: no snow / Christmas lights; soft rising light particles instead.
        "snow_enabled": False, "blizzard_enabled": False, "lights_enabled": False,
        "sparkles_enabled": False, "fireworks_enabled": False, "confetti_enabled": True,
        "light_motes_enabled": True, "light_motes_count": 34,
        # Background
        "background_image_path": IMG["bg"], "background_image_path_en": IMG["bg"],
        "background_gradient": "olimpiada", "background_gradient_custom": "",
        "background_overlay_opacity": 15, "bg_overlay_color": "#ffffff", "background_effect": "none",
        "bg_fit": "cover", "bg_position": "top", "bg_offset_y": 0, "bg_below_header": True,
        "bg_height_mode": "screen", "bg_overlays": [], "bg2_enabled": False,
        "bg_blur": 0, "bg_zoom": 1, "bg_ken_burns": False, "bg_parallax": False, "bg_fixed": False,
        "home_hero_scene": "day",
        # Header + ticker
        "header_enabled": True, "header_autohide": False,
        "header_logo_path_pt": IMG["emblem_small"], "header_logo_path_en": IMG["emblem_small"], "header_logo_size": 64,
        "header_brand_subtitle_pt": "by ©EUDACTICA", "header_brand_subtitle_en": "by ©EUDACTICA",
        "header_brand_subtitle_link": "https://eudactica.com/",
        "header_logo_ring_enabled": False,
        "header_ticker_enabled": True, "header_ticker_bg": BLUE, "header_ticker_color": "#FFFFFF",
        "header_ticker_font": "Lexend", "header_ticker_size": 17, "header_ticker_speed": 160,
        "header_ticker_pt": "Bem-vindo à Olimpíada 2026! • Inscrições abertas para escolas até 30 de novembro • Treina já com os desafios de prática",
        "header_ticker_en": "Welcome to the 2026 Olympiad! • School registrations open until 30 November • Start practising with the training challenges",
        # Legacy hero pieces hidden (as on the production site)
        "hero_logo": {"enabled": False}, "show_logo_text": False, "show_logo_image": True,
        "logo_image_path_pt": "", "logo_image_path_en": "",
        "header_brand_title_pt": "", "header_brand_title_en": "",
        "hero_badge_bg_color": AMBER, "hero_badge_font": "fredoka", "hero_badge_text_color": INK,
        "hero_tagline_color": INK, "hero_tagline_font": "nunito",
        "home_cta_banner_pt": "Aprende, joga e supera-te na Olimpíada!", "home_cta_banner_en": "Learn, play and excel in the Olympiad!",
        "side_geral_enabled": False,
        # Footer
        "footer_bg_color": BLUE, "footer_text_color": "#FFFFFF", "footer_subscribe_color": "olimp_orange",
        # Intro splash: emblem on white
        "intro_image_path_pt": IMG["emblem"], "intro_image_path_en": IMG["emblem"],
        "intro_image_fullbg": False, "intro_overlay_color": "#ffffff",
        "intro_enabled": True, "intro_enter_effect": "olimpiada", "intro_exit_effect": "fade",
        "intro_language_select": True, "intro_frequency": "session", "intro_duration": 3.5,
        "intro_overlay": 100, "intro_image_size": 46, "intro_feather_enabled": False, "intro_tilt_enabled": False,
        "intro_image_preset": "none", "intro_image_blur": 0, "intro_image_opacity": 1,
        "intro_show_title": False,  # the official logo already carries the name
        "intro_subtitle_pt": "OLIMPÍADA 2026", "intro_subtitle_en": "OLYMPIAD 2026",
        "intro_caption_pt": "Escolhe o teu idioma", "intro_caption_en": "Choose your language",
    }


async def run(restore: bool):
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    if restore:
        b = await db.settings.find_one({"id": "backup_pre_olimpiada"})
        if not b:
            print("no backup found")
            return
        ov = json.loads(b["overlay"])
        await db.settings.replace_one({"id": "x_overlay"}, {**ov, "id": "x_overlay"}, upsert=True)
        print("restored overlay")
        return
    if not await db.settings.find_one({"id": "backup_pre_olimpiada"}):
        ov = await db.settings.find_one({"id": "x_overlay"}, {"_id": 0}) or {}
        await db.settings.insert_one({"id": "backup_pre_olimpiada", "overlay": json.dumps(ov, default=str),
                                      "created_at": datetime.now(timezone.utc).isoformat()})
        print("backup stored")
    upd = overlay()
    # Only `main_hero` lives in the overlay (Admin → Definições principal edits
    # it there). Everything else goes to the BASE doc, which is what the normal
    # admin pages (Efeitos, Definições, …) edit — an overlay value would
    # override them and their toggles would appear to do nothing.
    hero = upd.pop("main_hero")
    await db.settings.update_one({"id": "x_overlay"},
                                 {"$set": {"main_hero": hero}, "$unset": {k: "" for k in upd}}, upsert=True)
    await db.settings.update_one({"id": "global"}, {"$set": upd}, upsert=True)
    # Legacy home buttons off (production uses the hero button band instead).
    for key in ("train", "compete", "enroll", "rules", "results", "student_diploma", "teacher_diploma"):
        await db.home_fixed_buttons.update_one({"id": key}, {"$set": {"id": key, "active": False}}, upsert=True)
    # Side buttons: theme format/colours.
    await db.side_buttons.update_many({}, {"$set": {"format": "flat", "title_font": "fredoka"}})
    # Hidden legacy texts (tagline / badge), as on production.
    for k in ("tagline", "edition_badge"):
        await db.site_texts.update_one({"key": k}, {"$set": {"pt": "", "en": "", "br": ""}})
    print("theme applied:", len(upd), "settings")


if __name__ == "__main__":
    asyncio.run(run("--restore" in sys.argv))
