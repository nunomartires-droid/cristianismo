"""
Iteration 20 backend tests:
1. /api/admin/side-buttons title_size_en independence from title_size (PUT + GET round-trip).
2. /api/admin/settings hero_logo persistence with nested `en` overrides (independence).
"""
import os
import pytest
import requests

from dotenv import load_dotenv
load_dotenv("/app/frontend/.env")
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"


@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    r = s.post(f"{BASE}/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=20)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    tok = r.json().get("token")
    if tok:
        s.headers.update({"Authorization": f"Bearer {tok}"})
    return s


# ---------- A. Side-buttons title_size_en independence ----------
class TestSideButtonsTitleSizeEn:
    def test_create_and_update_title_size_en(self, admin_session):
        # Create
        payload = {
            "group": "alunos",
            "label_pt": "TEST_PT", "label_en": "TEST_EN",
            "subtitle_pt": "sub PT", "subtitle_en": "sub EN",
            "icon": "star", "color": "coral",
            "title_size": 22, "title_size_en": 30,
        }
        r = admin_session.post(f"{BASE}/api/admin/side-buttons", json=payload, timeout=15)
        assert r.status_code == 200, r.text
        created = r.json()
        bid = created["id"]
        assert created.get("title_size") == 22
        assert created.get("title_size_en") == 30

        try:
            # GET list and verify
            r = admin_session.get(f"{BASE}/api/admin/side-buttons", timeout=15)
            assert r.status_code == 200
            found = next((b for b in r.json() if b["id"] == bid), None)
            assert found is not None
            assert found["title_size"] == 22
            assert found["title_size_en"] == 30

            # PUT only title_size_en -- title_size must remain unchanged
            r = admin_session.put(f"{BASE}/api/admin/side-buttons/{bid}", json={"title_size_en": 36}, timeout=15)
            assert r.status_code == 200, r.text
            updated = r.json()
            assert updated["title_size_en"] == 36, f"title_size_en should be 36, got {updated.get('title_size_en')}"
            assert updated["title_size"] == 22, f"title_size must remain 22, got {updated.get('title_size')}"

            # GET again to ensure persistence
            r = admin_session.get(f"{BASE}/api/admin/side-buttons", timeout=15)
            found = next((b for b in r.json() if b["id"] == bid), None)
            assert found["title_size_en"] == 36
            assert found["title_size"] == 22

            # PUT only title_size -- title_size_en must remain
            r = admin_session.put(f"{BASE}/api/admin/side-buttons/{bid}", json={"title_size": 18}, timeout=15)
            assert r.status_code == 200, r.text
            u2 = r.json()
            assert u2["title_size"] == 18
            assert u2["title_size_en"] == 36
        finally:
            admin_session.delete(f"{BASE}/api/admin/side-buttons/{bid}", timeout=15)


# ---------- B. hero_logo persistence + PT/EN independence ----------
class TestHeroLogoIndependence:
    def test_hero_logo_en_overrides_independent_via_settings_x(self, admin_session):
        """settings_x accepts arbitrary dict — verify hero_logo + en override round-trip there."""
        original = admin_session.get(f"{BASE}/api/admin/settings_x", timeout=15).json() or {}
        orig_hl = (original.get("hero_logo") or {}).copy()

        new_hl = {**orig_hl, "logo_width": 555, "en": {**(orig_hl.get("en") or {}), "logo_width": 333}}
        r = admin_session.put(f"{BASE}/api/admin/settings_x", json={"hero_logo": new_hl}, timeout=20)
        assert r.status_code == 200, r.text
        back = admin_session.get(f"{BASE}/api/admin/settings_x", timeout=15).json() or {}
        hl = back.get("hero_logo") or {}
        try:
            assert hl.get("logo_width") == 555
            assert (hl.get("en") or {}).get("logo_width") == 333
            # Independence: change EN only, PT must stay
            new_hl2 = {**hl, "en": {**(hl.get("en") or {}), "logo_width": 222}}
            admin_session.put(f"{BASE}/api/admin/settings_x", json={"hero_logo": new_hl2}, timeout=20)
            hl2 = (admin_session.get(f"{BASE}/api/admin/settings_x", timeout=15).json() or {}).get("hero_logo") or {}
            assert hl2.get("logo_width") == 555, "Changing EN must NOT change PT base width"
            assert (hl2.get("en") or {}).get("logo_width") == 222
        finally:
            admin_session.put(f"{BASE}/api/admin/settings_x", json={"hero_logo": orig_hl}, timeout=20)

    def test_hero_logo_persistence_via_admin_settings_BASE(self, admin_session):
        """BUG REPRO: PUT /admin/settings drops hero_logo because SettingsUpdate has no hero_logo field."""
        r = admin_session.get(f"{BASE}/api/admin/settings/base", timeout=15)
        assert r.status_code == 200
        base = r.json()
        original_hero = (base.get("hero_logo") or {}).copy()
        orig_pt_width = original_hero.get("logo_width")

        new_pt_width = 555
        new_en_width = 333
        new_hero = {**original_hero, "logo_width": new_pt_width,
                    "en": {**(original_hero.get("en") or {}), "logo_width": new_en_width}}
        body = {**base, "hero_logo": new_hero}
        r = admin_session.put(f"{BASE}/api/admin/settings", json=body, timeout=20)
        assert r.status_code == 200, r.text
        try:
            r2 = admin_session.get(f"{BASE}/api/admin/settings/base", timeout=15)
            hl = r2.json().get("hero_logo") or {}
            assert hl.get("logo_width") == new_pt_width, (
                f"BUG: PUT /admin/settings did NOT persist hero_logo.logo_width — "
                f"expected {new_pt_width}, got {hl.get('logo_width')}. SettingsUpdate model is missing 'hero_logo' field."
            )
            assert (hl.get("en") or {}).get("logo_width") == new_en_width
        finally:
            if orig_pt_width is not None:
                restore = {**base, "hero_logo": original_hero}
                admin_session.put(f"{BASE}/api/admin/settings", json=restore, timeout=20)
