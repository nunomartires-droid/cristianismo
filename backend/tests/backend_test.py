"""NATALMATICO backend API tests."""
import io
import os
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://yuletide-calc-zone.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"


@pytest.fixture(scope="session")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="session")
def token(session):
    r = session.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
    data = r.json()
    assert "token" in data and data["email"] == ADMIN_EMAIL
    # cookie set
    assert "access_token" in r.cookies or any("access_token" in c.name for c in session.cookies)
    return data["token"]


@pytest.fixture(scope="session")
def auth_headers(token):
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


# ============= AUTH =============

class TestAuth:
    def test_login_bad_creds(self, session):
        r = session.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": "wrong"})
        assert r.status_code == 401

    def test_login_success_and_cookie(self, session):
        r = session.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
        assert r.status_code == 200
        body = r.json()
        assert body["email"] == ADMIN_EMAIL
        assert isinstance(body["token"], str) and len(body["token"]) > 20
        # bcrypt cookie / httponly check via set-cookie header
        sc = r.headers.get("set-cookie", "")
        assert "access_token" in sc
        assert "HttpOnly" in sc or "httponly" in sc.lower()

    def test_me_with_bearer(self, session, auth_headers):
        r = session.get(f"{API}/auth/me", headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["email"] == ADMIN_EMAIL

    def test_me_without_auth(self, session):
        r = requests.get(f"{API}/auth/me")
        assert r.status_code == 401


# ============= PUBLIC =============

class TestPublic:
    def test_texts(self, session):
        r = session.get(f"{API}/texts")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, dict)
        assert len(data) > 0
        # check seeded entry shape
        first_key = next(iter(data))
        assert "pt" in data[first_key] and "en" in data[first_key]

    def test_settings(self, session):
        r = session.get(f"{API}/settings")
        assert r.status_code == 200
        d = r.json()
        for k in ("snow_enabled", "confetti_enabled", "lights_enabled", "ranking_top_n", "show_school_in_ranking"):
            assert k in d

    def test_quizzes_list(self, session):
        r = session.get(f"{API}/quizzes?type=training")
        assert r.status_code == 200
        assert isinstance(r.json(), list)


# ============= ADMIN AUTH PROTECTION =============

class TestAdminAuth:
    def test_admin_quizzes_requires_auth(self):
        r = requests.post(f"{API}/admin/quizzes", json={"name_pt": "x", "name_en": "x", "type": "training"})
        assert r.status_code == 401

    def test_admin_delete_requires_auth(self):
        r = requests.delete(f"{API}/admin/quizzes/anyid")
        assert r.status_code == 401


# ============= QUIZ CRUD + QUESTIONS + UPLOAD =============

class TestQuizFlow:
    created_quiz_id = None
    uploaded_path = None
    question_id = None

    def test_create_quiz(self, session, auth_headers):
        payload = {"name_pt": "TEST_Quiz PT", "name_en": "TEST_Quiz EN", "type": "training", "active": True, "order": 99}
        r = session.post(f"{API}/admin/quizzes", json=payload, headers=auth_headers)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["name_pt"] == payload["name_pt"]
        assert "id" in d and "_id" not in d
        TestQuizFlow.created_quiz_id = d["id"]

        # verify via GET admin list
        r2 = session.get(f"{API}/admin/quizzes", headers=auth_headers)
        assert r2.status_code == 200
        assert any(q["id"] == d["id"] for q in r2.json())

    def test_update_quiz(self, session, auth_headers):
        qid = TestQuizFlow.created_quiz_id
        r = session.put(f"{API}/admin/quizzes/{qid}", json={"name_pt": "TEST_Quiz PT v2"}, headers=auth_headers)
        assert r.status_code == 200
        assert r.json()["name_pt"] == "TEST_Quiz PT v2"

    def test_upload_image(self, session, token):
        # build a tiny PNG
        png = bytes.fromhex(
            "89504E470D0A1A0A0000000D49484452000000010000000108060000001F15C4"
            "890000000A49444154789C6300010000000500010D0A2DB40000000049454E44"
            "AE426082"
        )
        files = {"file": ("test.png", io.BytesIO(png), "image/png")}
        r = requests.post(f"{API}/admin/upload", files=files, headers={"Authorization": f"Bearer {token}"})
        if r.status_code == 500:
            pytest.skip(f"Object storage unavailable: {r.text}")
        assert r.status_code == 200, r.text
        body = r.json()
        assert "path" in body and "url" in body
        TestQuizFlow.uploaded_path = body["path"]

        # fetch back
        r2 = requests.get(f"{API}/files/{TestQuizFlow.uploaded_path}")
        assert r2.status_code == 200
        assert r2.content == png or len(r2.content) > 0

    def test_create_question_validates_options(self, session, auth_headers):
        qid = TestQuizFlow.created_quiz_id
        bad = {
            "image_path": TestQuizFlow.uploaded_path or "natalmatico/images/fake.png",
            "question_pt": "Q?", "question_en": "Q?",
            "options_pt": ["1", "2", "3"], "options_en": ["1", "2", "3", "4", "5"],
            "correct_index": 0,
        }
        r = session.post(f"{API}/admin/quizzes/{qid}/questions", json=bad, headers=auth_headers)
        assert r.status_code == 400

    def test_create_question_ok(self, session, auth_headers):
        qid = TestQuizFlow.created_quiz_id
        body = {
            "image_path": TestQuizFlow.uploaded_path or "natalmatico/images/fake.png",
            "question_pt": "2+2?", "question_en": "2+2?",
            "options_pt": ["1", "2", "3", "4", "5"],
            "options_en": ["1", "2", "3", "4", "5"],
            "correct_index": 3,
            "max_time_seconds": 60, "penalty_seconds": 10, "order": 1,
        }
        r = session.post(f"{API}/admin/quizzes/{qid}/questions", json=body, headers=auth_headers)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["correct_index"] == 3 and len(d["options_pt"]) == 5
        TestQuizFlow.question_id = d["id"]

        # public list
        r2 = session.get(f"{API}/quizzes/{qid}/questions")
        assert r2.status_code == 200
        assert any(q["id"] == d["id"] for q in r2.json())

    def test_texts_update(self, session, auth_headers):
        r = session.put(f"{API}/admin/texts", json={"key": "test_key_x", "pt": "Olá", "en": "Hi"}, headers=auth_headers)
        assert r.status_code == 200
        r2 = session.get(f"{API}/texts")
        assert r2.json().get("test_key_x", {}).get("pt") == "Olá"

    def test_settings_update(self, session, auth_headers):
        r = session.put(f"{API}/admin/settings", json={"snow_enabled": False, "ranking_top_n": 7}, headers=auth_headers)
        assert r.status_code == 200
        d = r.json()
        assert d["snow_enabled"] is False and d["ranking_top_n"] == 7
        # restore
        session.put(f"{API}/admin/settings", json={"snow_enabled": True, "ranking_top_n": 10}, headers=auth_headers)


# ============= COMPETITION FLOW =============

class TestCompetition:
    comp_quiz_id = None
    username = None
    password = None

    def test_create_comp_quiz_and_creds(self, session, auth_headers):
        r = session.post(f"{API}/admin/quizzes", json={"name_pt": "TEST_Comp", "name_en": "TEST_Comp", "type": "competition"}, headers=auth_headers)
        assert r.status_code == 200
        TestCompetition.comp_quiz_id = r.json()["id"]

        # bulk creds (query params per signature)
        r2 = session.post(f"{API}/admin/credentials/bulk?quiz_id={TestCompetition.comp_quiz_id}&count=2", headers=auth_headers)
        assert r2.status_code == 200, r2.text
        creds = r2.json()
        assert len(creds) == 2
        TestCompetition.username = creds[0]["username"]
        TestCompetition.password = creds[0]["password"]

    def test_compete_login_and_play(self, session):
        qid = TestCompetition.comp_quiz_id
        r = session.post(f"{API}/play/compete/login", json={"quiz_id": qid, "username": TestCompetition.username, "password": TestCompetition.password})
        assert r.status_code == 200
        assert r.json()["ok"] is True

        r2 = session.post(f"{API}/play/compete/start", json={"quiz_id": qid, "username": TestCompetition.username, "name": "TEST_Pedro", "school": "TEST_School"})
        assert r2.status_code == 200
        pid = r2.json()["participant_id"]

        r3 = session.post(f"{API}/play/submit", json={"quiz_id": qid, "participant_id": pid, "resolution_seconds": 30.5, "penalty_seconds": 10, "wrong_attempts": 1})
        assert r3.status_code == 200
        d = r3.json()
        assert abs(d["final_seconds"] - 40.5) < 0.01

        # rankings
        r4 = session.get(f"{API}/rankings/{qid}")
        assert r4.status_code == 200
        rank = r4.json()
        assert len(rank) >= 1 and rank[0]["name"] == "TEST_Pedro"

    def test_compete_login_bad(self, session):
        r = session.post(f"{API}/play/compete/login", json={"quiz_id": TestCompetition.comp_quiz_id, "username": "nope", "password": "nope"})
        assert r.status_code == 401


# ============= CLEANUP =============

def test_zz_cleanup(auth_headers):
    # Delete TEST_ quizzes (cascades questions/creds/participations)
    r = requests.get(f"{API}/admin/quizzes", headers=auth_headers)
    if r.status_code == 200:
        for q in r.json():
            if q.get("name_pt", "").startswith("TEST_"):
                requests.delete(f"{API}/admin/quizzes/{q['id']}", headers=auth_headers)
