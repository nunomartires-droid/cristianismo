"""Regression tests after the 7-phase modular refactor of server.py.
Verifies every domain still responds correctly (no import errors / no 500s)
without changing behavior. Uses the public REACT_APP_BACKEND_URL.

Admin: admin@natalmatico.pt / Natal2026!
"""
import os
import time
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"

# =================== Fixtures ===================

@pytest.fixture(scope="session")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="session")
def admin_token(session):
    r = session.post(f"{API}/auth/login",
                     json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200, f"Admin login failed: {r.status_code} {r.text}"
    data = r.json()
    assert "token" in data or "access_token" in data
    return data.get("token") or data.get("access_token")


@pytest.fixture(scope="session")
def admin_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}


# =================== Health / root ===================

class TestHealthAndRoot:
    def test_root(self, session):
        r = session.get(f"{API}/")
        assert r.status_code == 200

    def test_admin_metrics(self, session, admin_headers):
        r = session.get(f"{API}/admin/metrics", headers=admin_headers)
        assert r.status_code == 200, r.text
        data = r.json()
        # Should contain DB/health fields
        assert isinstance(data, dict)


# =================== Admin auth ===================

class TestAdminAuth:
    def test_login_returns_token(self, session):
        r = session.post(f"{API}/auth/login",
                         json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
        assert r.status_code == 200
        d = r.json()
        assert d.get("token") or d.get("access_token")

    def test_login_invalid(self, session):
        r = session.post(f"{API}/auth/login",
                         json={"email": ADMIN_EMAIL, "password": "wrong"})
        assert r.status_code in (400, 401, 403)

    def test_admin_endpoint_requires_token(self):
        # Use fresh session (no cookies) — admin endpoints must reject anonymous calls.
        r = requests.get(f"{API}/admin/metrics")
        assert r.status_code in (401, 403)


# =================== Account (teacher/parent) ===================

class TestAccount:
    @pytest.fixture(scope="class")
    def new_account(self, session):
        email = f"TEST_{uuid.uuid4().hex[:8]}@example.com"
        payload = {
            "name": "Test User",
            "email": email,
            "password": "Teste123",
            "role": "teacher",
            "accept_terms": True,
        }
        r = session.post(f"{API}/account/register", json=payload)
        assert r.status_code in (200, 201), f"register: {r.status_code} {r.text}"
        return {"email": email, "password": "Teste123", "reg": r.json()}

    def test_register_login_me(self, new_account):
        # Use fresh session (no admin cookie carryover) — account tokens are role-scoped.
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        r = s.post(f"{API}/account/login",
                   json={"email": new_account["email"], "password": new_account["password"]})
        assert r.status_code == 200, r.text
        token = r.json().get("token") or r.json().get("access_token")
        assert token
        r2 = s.get(f"{API}/account/me",
                   headers={"Authorization": f"Bearer {token}"})
        assert r2.status_code == 200, r2.text
        assert r2.json().get("email") == new_account["email"].lower()


# =================== Quizzes / questions ===================

class TestQuizzes:
    def test_list_quizzes(self, session):
        r = session.get(f"{API}/quizzes")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_list_questions_of_first_quiz(self, session):
        quizzes = session.get(f"{API}/quizzes").json()
        if not quizzes:
            pytest.skip("No quizzes seeded")
        qid = quizzes[0]["id"]
        r = session.get(f"{API}/quizzes/{qid}/questions")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_admin_quiz_crud_cycle(self, session, admin_headers):
        # CREATE
        payload = {
            "name_pt": "TEST_RegressionQuiz",
            "name_en": "TEST_RegressionQuiz",
            "type": "training",
            "active": False,
            "order": 999,
            "duration_seconds": 600,
            "category": "infantil_pre",
        }
        r = session.post(f"{API}/admin/quizzes", json=payload, headers=admin_headers)
        assert r.status_code in (200, 201), r.text
        quiz = r.json()
        qid = quiz["id"]
        try:
            # READ
            r = session.get(f"{API}/quizzes/{qid}")
            assert r.status_code == 200
            # UPDATE
            r = session.put(f"{API}/admin/quizzes/{qid}",
                            json={"name_pt": "TEST_RegressionQuiz_v2"},
                            headers=admin_headers)
            assert r.status_code == 200, r.text
            assert r.json().get("name_pt") == "TEST_RegressionQuiz_v2"
            # QUESTION CREATE
            qpayload = {
                "image_path": "test/placeholder.png",
                "question_pt": "1+1?",
                "question_en": "1+1?",
                "options_pt": ["1", "2", "3", "4", "5"],
                "options_en": ["1", "2", "3", "4", "5"],
                "correct_index": 1,
                "order": 1,
            }
            r = session.post(f"{API}/admin/quizzes/{qid}/questions", json=qpayload, headers=admin_headers)
            assert r.status_code in (200, 201), r.text
            qq = r.json()
            qqid = qq["id"]
            # QUESTION UPDATE
            r = session.put(f"{API}/admin/questions/{qqid}",
                            json={"question_pt": "2+2?"}, headers=admin_headers)
            assert r.status_code == 200
            # QUESTION DELETE
            r = session.delete(f"{API}/admin/questions/{qqid}", headers=admin_headers)
            assert r.status_code in (200, 204)
        finally:
            # cleanup quiz
            session.delete(f"{API}/admin/quizzes/{qid}", headers=admin_headers)


# =================== Rankings ===================

class TestRankings:
    def test_rankings_endpoint(self, session):
        quizzes = session.get(f"{API}/quizzes").json()
        if not quizzes:
            pytest.skip("no quizzes")
        qid = quizzes[0]["id"]
        r = session.get(f"{API}/rankings/{qid}")
        assert r.status_code == 200
        assert isinstance(r.json(), list)


# =================== Settings (overlay) ===================

class TestSettings:
    def test_get_settings_returns_dict(self, session):
        r = session.get(f"{API}/settings")
        assert r.status_code == 200
        d = r.json()
        assert isinstance(d, dict)
        # Should have many keys (~315)
        assert len(d) >= 100, f"only {len(d)} keys"

    def test_admin_base_settings(self, session, admin_headers):
        r = session.get(f"{API}/admin/settings/base", headers=admin_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), dict)

    def test_settings_x_overlay_persist(self, session, admin_headers):
        # Get current X overlay
        r = session.get(f"{API}/admin/settings_x", headers=admin_headers)
        assert r.status_code == 200
        original = r.json() if isinstance(r.json(), dict) else {}
        # Write an overlay value
        test_key = "TEST_overlay_regression"
        test_val = f"val_{uuid.uuid4().hex[:6]}"
        new_overlay = {**original, test_key: test_val}
        r = session.put(f"{API}/admin/settings_x", json=new_overlay, headers=admin_headers)
        assert r.status_code in (200, 204), r.text
        # Verify it reflects in /api/settings
        time.sleep(0.3)
        r = session.get(f"{API}/settings")
        assert r.status_code == 200
        assert r.json().get(test_key) == test_val
        # Cleanup
        session.put(f"{API}/admin/settings_x", json=original, headers=admin_headers)


# =================== Site texts ===================

class TestTexts:
    def test_get_texts(self, session):
        r = session.get(f"{API}/texts")
        assert r.status_code == 200
        assert isinstance(r.json(), (list, dict))

    def test_admin_update_text(self, session, admin_headers):
        r = session.get(f"{API}/texts")
        texts = r.json()
        # Pick the first key
        if isinstance(texts, list) and texts:
            key = texts[0].get("key")
            orig_pt = texts[0].get("pt", "")
        elif isinstance(texts, dict) and texts:
            key = next(iter(texts.keys()))
            orig_pt = texts[key].get("pt", "") if isinstance(texts[key], dict) else ""
        else:
            pytest.skip("No texts")
        # Update via admin endpoint (try common paths)
        new_pt = orig_pt + " "
        for path in [f"/admin/texts/{key}", "/admin/texts"]:
            r = session.put(f"{API}{path}",
                            json={"key": key, "pt": new_pt, "en": "EN"},
                            headers=admin_headers)
            if r.status_code in (200, 201):
                # restore
                session.put(f"{API}{path}", json={"key": key, "pt": orig_pt, "en": "EN"},
                            headers=admin_headers)
                return
        pytest.fail(f"No admin text update endpoint worked, last status={r.status_code}")


# =================== Diplomas ===================

class TestDiplomas:
    def test_diploma_preview_pdf(self, session):
        r = session.get(f"{API}/diploma/preview")
        assert r.status_code == 200, r.text[:200]
        ct = r.headers.get("content-type", "")
        assert "pdf" in ct.lower(), f"content-type={ct}"

    def test_diploma_configs_list(self, session, admin_headers):
        r = session.get(f"{API}/admin/diploma-configs", headers=admin_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)


# =================== Enrollments / payments ===================

class TestEnrollmentsPayments:
    def test_enrollment_config_public(self, session):
        r = session.get(f"{API}/enrollment/config")
        assert r.status_code == 200

    def test_admin_enrollment_config(self, session, admin_headers):
        r = session.get(f"{API}/admin/enrollment/config", headers=admin_headers)
        assert r.status_code == 200

    def test_admin_enrollments_list(self, session, admin_headers):
        r = session.get(f"{API}/admin/enrollments", headers=admin_headers)
        assert r.status_code == 200

    def test_payment_endpoint_no_500_on_invalid(self, session):
        # Send invalid payload — must NOT 500 (import-error indicator)
        r = session.post(f"{API}/payments/stripe/create-session", json={})
        assert r.status_code != 500, r.text[:200]
        # Acceptable: 400/404/422
        assert r.status_code in (400, 401, 404, 422)


# =================== Credentials ===================

class TestCredentials:
    def test_admin_list_credentials_for_first_quiz(self, session, admin_headers):
        quizzes = session.get(f"{API}/quizzes").json()
        if not quizzes:
            pytest.skip("no quizzes")
        qid = quizzes[0]["id"]
        r = session.get(f"{API}/admin/quizzes/{qid}/credentials", headers=admin_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)


# =================== Test zone ===================

class TestTestZone:
    def test_count(self, session, admin_headers):
        quizzes = session.get(f"{API}/quizzes").json()
        if not quizzes:
            pytest.skip("no quizzes")
        qid = quizzes[0]["id"]
        r = session.get(f"{API}/admin/test-users/count?quiz_id={qid}", headers=admin_headers)
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, dict)

    def test_generate_and_delete(self, session, admin_headers):
        """Regression test for `_gen_unique_credential` import in test_zone.py."""
        quizzes = session.get(f"{API}/quizzes").json()
        comp = next((q for q in quizzes if q.get("type") == "competition"), None)
        if not comp:
            pytest.skip("no competition quiz")
        qid = comp["id"]
        r = session.post(f"{API}/admin/test-users/generate",
                         json={"quiz_id": qid, "count": 2},
                         headers=admin_headers)
        assert r.status_code != 500, r.text[:300]
        # Acceptable 200/201 or validation errors (4xx); 500 = import regression.
        assert r.status_code in (200, 201, 400, 422), r.text[:300]
        # cleanup
        session.delete(f"{API}/admin/test-users?quiz_id={qid}", headers=admin_headers)


# =================== SMTP config ===================

class TestSMTP:
    def test_get_smtp(self, session, admin_headers):
        r = session.get(f"{API}/admin/smtp-config", headers=admin_headers)
        assert r.status_code == 200

    def test_put_smtp_idempotent(self, session, admin_headers):
        r = session.get(f"{API}/admin/smtp-config", headers=admin_headers)
        cfg = r.json() if r.status_code == 200 else {}
        r2 = session.put(f"{API}/admin/smtp-config", json=cfg, headers=admin_headers)
        assert r2.status_code in (200, 204), r2.text[:200]


# =================== Newsletter ===================

class TestNewsletter:
    def test_subscribe_and_admin_list(self, session, admin_headers):
        email = f"TEST_{uuid.uuid4().hex[:6]}@example.com"
        r = session.post(f"{API}/newsletter/subscribe", json={"email": email})
        assert r.status_code in (200, 201), r.text
        r2 = session.get(f"{API}/admin/newsletter", headers=admin_headers)
        assert r2.status_code == 200
        assert isinstance(r2.json(), list)


# =================== Buttons ===================

class TestButtons:
    def test_home_buttons(self, session):
        r = session.get(f"{API}/home-buttons")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_side_buttons(self, session):
        r = session.get(f"{API}/side-buttons")
        assert r.status_code == 200

    def test_home_fixed_buttons(self, session):
        r = session.get(f"{API}/home-fixed-buttons")
        assert r.status_code == 200


# =================== Config migration ===================

class TestConfigMigration:
    def test_export(self, session, admin_headers):
        r = session.get(f"{API}/admin/config/export", headers=admin_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), dict)


# =================== Competition play flow ===================

class TestPlayFlow:
    def test_compete_endpoints_respond(self, session, admin_headers):
        """Verify compete endpoints aren't broken by refactor. Use an existing
        test credential or fall back to validation errors (NOT 500)."""
        quizzes = session.get(f"{API}/quizzes").json()
        comp_quiz = next((q for q in quizzes if q.get("type") == "competition"), None)
        if not comp_quiz:
            pytest.skip("no competition quiz")
        qid = comp_quiz["id"]
        # Find a test credential for this quiz
        r = session.get(f"{API}/admin/quizzes/{qid}/credentials", headers=admin_headers)
        creds = r.json() if r.status_code == 200 else []
        test_cred = next((c for c in creds if c.get("is_test")), creds[0] if creds else None)
        if not test_cred:
            # Invalid login still must NOT 500
            r = session.post(f"{API}/play/compete/login",
                             json={"username": "x", "password": "y", "quiz_id": qid})
            assert r.status_code != 500
            return
        # Real login
        r = session.post(f"{API}/play/compete/login",
                         json={"username": test_cred["username"],
                               "password": test_cred.get("password", ""),
                               "quiz_id": qid})
        assert r.status_code != 500, r.text[:300]
        # If login worked, test start
        if r.status_code == 200:
            r2 = session.post(f"{API}/play/compete/start",
                              json={"quiz_id": qid,
                                    "username": test_cred["username"],
                                    "name": "TEST_Player",
                                    "school": "TEST_School"})
            assert r2.status_code != 500
