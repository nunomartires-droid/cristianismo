# Iter47: Olimpíada diploma v2 config/preview/fonts + intro settings (read-only, no changes saved)
import os
import io
import pytest
import requests
import fitz  # PyMuPDF

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASS = "Natal2026!"
TEMPLATE = "natalmatico/images/571ceb43-cfcd-44c1-a469-1f96fb9fd355.jpg"
TIERS = ["diamond", "sapphire", "amethyst", "quartz"]
LANGS = ["pt", "br", "en"]
OLIMP_FONTS = {"dosis-extrabold", "dosis-semibold", "lexend", "lexend-semibold"}


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASS})
    if r.status_code != 200:
        pytest.skip(f"admin login failed {r.status_code}")
    tok = r.json().get("token") or r.json().get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


@pytest.fixture(scope="module")
def cfg(admin):
    r = admin.get(f"{API}/admin/diplomas-v2")
    assert r.status_code == 200, r.text
    return r.json()


# Fonts endpoint
def test_fonts_include_olimpiada():
    r = requests.get(f"{API}/diploma-v2/fonts")
    assert r.status_code == 200
    keys = {f["key"] for f in r.json()["fonts"]}
    assert OLIMP_FONTS <= keys, keys


# Diploma config — template + 6 fields per tier/lang
@pytest.mark.parametrize("tier", TIERS)
@pytest.mark.parametrize("lang", LANGS)
def test_tier_lang_config(cfg, tier, lang):
    t = cfg["tiers"][tier][lang]
    assert t.get("template_path") == TEMPLATE
    fields = [f for f in t.get("fields", []) if (f.get("text") or "").strip()]
    assert len(fields) == 6, [f.get("text") for f in fields]
    texts = [f["text"] for f in fields]
    joined = " | ".join(texts)
    assert ("DIPLOMA" in joined) or ("CERTIFICATE" in joined), joined
    assert "{nome}" in joined and "{escola}" in joined, joined
    fonts = {f.get("font") for f in fields}
    assert fonts <= {"dosis-extrabold", "lexend", "lexend-semibold"}, fonts
    print(tier, lang, texts, fonts)


# Preview PDF for every tier/lang renders with template image + text
@pytest.mark.parametrize("tier", TIERS)
@pytest.mark.parametrize("lang", LANGS)
def test_preview_pdf(admin, tier, lang):
    r = admin.get(f"{API}/admin/diplomas-v2/preview", params={"tier": tier, "lang": lang}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    assert "application/pdf" in r.headers.get("content-type", "")
    assert r.content[:4] == b"%PDF"
    doc = fitz.open(stream=r.content, filetype="pdf")
    page = doc[0]
    assert len(page.get_images()) >= 1, "template image not embedded"
    txt = page.get_text()
    assert txt.strip(), "no text rendered"
    fonts = " ".join(f[3] for f in page.get_fonts())
    assert ("Dosis" in fonts or "dosis" in fonts) and ("Lexend" in fonts or "lexend" in fonts), fonts
    if tier == "diamond" and lang == "pt":
        os.makedirs("/app/test_reports/pytest", exist_ok=True)
        page.get_pixmap(dpi=50).save("/app/test_reports/pytest/diploma_preview_diamond_pt.png")


def test_preview_requires_admin():
    r = requests.get(f"{API}/admin/diplomas-v2/preview", params={"tier": "diamond", "lang": "pt"})
    assert r.status_code in (401, 403)


def test_preview_invalid_tier(admin):
    r = admin.get(f"{API}/admin/diplomas-v2/preview", params={"tier": "gold", "lang": "pt"})
    assert r.status_code == 400


# Public settings — intro olimpiada configured
def test_settings_intro_olimpiada():
    r = requests.get(f"{API}/settings")
    assert r.status_code == 200
    s = r.json()
    print({k: v for k, v in s.items() if k.startswith("intro_")})
    assert s.get("intro_enabled") is True
    assert s.get("intro_enter_effect") == "olimpiada"
    assert s.get("intro_language_select") is True
