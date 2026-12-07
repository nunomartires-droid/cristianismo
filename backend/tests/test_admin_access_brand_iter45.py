# Iter45: Admin own access (GET/PUT /api/admin/access) + brand preview + branded_sender
import os
import sys
import time
import subprocess
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    for line in open("/app/frontend/.env"):
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = line.split("=", 1)[1].strip()
BASE_URL = BASE_URL.rstrip("/")

ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PW = "Natal2026!"
NEW_EMAIL = "test_admin_iter45@example.com"
NEW_PW = "TestPass45x"


def login(email, pw):
    return requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw})


def hdr(tok):
    return {"Authorization": f"Bearer {tok}"}


@pytest.fixture(scope="module")
def token():
    r = login(ADMIN_EMAIL, ADMIN_PW)
    if r.status_code != 200:
        pytest.skip("admin login failed")
    return r.json()["token"]


# --- GET /admin/access
def test_get_access(token):
    r = requests.get(f"{BASE_URL}/api/admin/access", headers=hdr(token))
    assert r.status_code == 200
    d = r.json()
    assert d["email"] == ADMIN_EMAIL
    assert "managed_in_app" in d and "updated_at" in d
    assert "password_hash" not in d


def test_get_access_unauth():
    r = requests.get(f"{BASE_URL}/api/admin/access")
    assert r.status_code == 401


# --- PUT /admin/access validations
@pytest.mark.parametrize("payload", [
    {"current_password": "wrong", "new_password": "Abcdefg12"},
    {"current_password": ADMIN_PW, "new_email": "not-an-email"},
    {"current_password": ADMIN_PW, "new_password": "Ab1"},
    {"current_password": ADMIN_PW, "new_password": "abcdefghij"},
    {"current_password": ADMIN_PW},
    {"current_password": ADMIN_PW, "new_email": ADMIN_EMAIL},
])
def test_put_access_invalid(token, payload):
    r = requests.put(f"{BASE_URL}/api/admin/access", json=payload, headers=hdr(token))
    assert r.status_code == 400, r.text
    assert r.json().get("detail")


# --- Full change, restart persistence, restore
def test_full_change_restart_restore(token):
    r = requests.put(f"{BASE_URL}/api/admin/access", headers=hdr(token),
                     json={"current_password": ADMIN_PW, "new_email": NEW_EMAIL, "new_password": NEW_PW})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["email"] == NEW_EMAIL and d["token"]
    new_tok = d["token"]
    try:
        assert login(ADMIN_EMAIL, ADMIN_PW).status_code == 401
        assert login(NEW_EMAIL, NEW_PW).status_code == 200
        g = requests.get(f"{BASE_URL}/api/admin/access", headers=hdr(new_tok)).json()
        assert g["email"] == NEW_EMAIL and g["managed_in_app"] is True and g["updated_at"]
        # restart backend: seed must not reset
        subprocess.run(["sudo", "supervisorctl", "restart", "backend"], check=False, timeout=60)
        ok = False
        for _ in range(40):
            time.sleep(2)
            try:
                rr = login(NEW_EMAIL, NEW_PW)
                if rr.status_code in (200, 401):
                    ok = rr.status_code == 200
                    break
            except Exception:
                pass
        assert ok, "new credentials stopped working after restart"
        assert login(ADMIN_EMAIL, ADMIN_PW).status_code == 401, "seed recreated/reset old admin after restart"
        new_tok = login(NEW_EMAIL, NEW_PW).json()["token"]
    finally:
        rs = requests.put(f"{BASE_URL}/api/admin/access", headers=hdr(new_tok),
                          json={"current_password": NEW_PW, "new_email": ADMIN_EMAIL, "new_password": ADMIN_PW})
        assert rs.status_code == 200, rs.text
    assert login(ADMIN_EMAIL, ADMIN_PW).status_code == 200
    assert login(NEW_EMAIL, NEW_PW).status_code == 401


# --- Brand preview
def test_brand_preview(token):
    tok = login(ADMIN_EMAIL, ADMIN_PW).json()["token"]
    r = requests.post(f"{BASE_URL}/api/admin/brand/preview", headers=hdr(tok),
                      json={"pt": "Cristianismo", "en": "Christ Quiz", "br": ""})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["names"] == {"pt": "Cristianismo", "en": "Christ Quiz", "br": "Cristianismo"}
    for lg in ("pt", "br", "en"):
        L = d["langs"][lg]
        assert len(L["subjects"]) == 4
        for s in L["subjects"]:
            assert "NATALMÁTICO" not in s["subject"] and "X-MATHS Challenge" not in s["subject"]
        print(lg, L["sender"], L["diploma_title"], [s["subject"] for s in L["subjects"]])
    assert d["langs"]["pt"]["sender"] == "Cristianismo <natalmatico@eudactica.com>"
    assert d["langs"]["en"]["sender"] == "Christ Quiz <x-maths@eudactica.com>"
    assert d["langs"]["pt"]["diploma_title"] == "Cristianismo 2026"
    t = requests.get(f"{BASE_URL}/api/texts").json()["app_name"]
    assert t["pt"] == "NATALMÁTICO" and t["en"] == "X-MATHS Challenge"


def test_brand_preview_unauth():
    r = requests.post(f"{BASE_URL}/api/admin/brand/preview", json={"pt": "X"})
    assert r.status_code == 401


# --- branded_sender unit
def test_branded_sender_unit():
    sys.path.insert(0, "/app/backend")
    import brand
    from email_service import branded_sender
    try:
        brand.set_values("Cristianismo", "Christ Quiz", "")
        assert branded_sender("NATALMÁTICO <a@b.pt>", "pt") == "Cristianismo <a@b.pt>"
        assert branded_sender("X-MATHS Challenge <a@b.pt>", "en") == "Christ Quiz <a@b.pt>"
        assert branded_sender("a@b.pt", "br") == "Cristianismo <a@b.pt>"
        assert branded_sender("Equipa X <a@b.pt>", "pt") == "Equipa X <a@b.pt>"
        brand.set_values(None, None, None)
        assert branded_sender("NATALMÁTICO <a@b.pt>", "pt") == "NATALMÁTICO <a@b.pt>"
    finally:
        brand.set_values(None, None, None)
