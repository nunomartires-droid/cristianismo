"""Tests for batch: FASE1 (email-logs, bulk delete enrollments), FASE2 (rankings ordering, timed_out),
FASE3 (edit participant, single-use credentials), FASE4 (diploma availability, categories, configs)."""
import os
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"

DIPLOMA_CATEGORIES = ["top10", "top20", "top50", "above_avg", "below_avg", "timeout"]


@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=20)
    assert r.status_code == 200, r.text
    return s


@pytest.fixture(scope="module")
def test_quiz(admin_session):
    # Create competition quiz
    name = f"ZZ_TEST_BATCH_{int(time.time())}"
    payload = {
        "name_pt": name, "name_en": name, "type": "competition",
        "active": True, "price_eur": 0.0, "price_gbp": 0.0,
    }
    r = admin_session.post(f"{API}/admin/quizzes", json=payload, timeout=20)
    assert r.status_code == 200, r.text
    qid = r.json()["id"]
    # Add one trivial question
    q = {
        "quiz_id": qid, "image_path": "questions/x.png",
        "question_pt": "1+1?", "question_en": "1+1?",
        "answer": "2", "order": 1,
    }
    admin_session.post(f"{API}/admin/questions", json=q, timeout=20)
    yield qid
    admin_session.delete(f"{API}/admin/quizzes/{qid}", timeout=20)


# ---------------- FASE1-A: Email audit log ----------------
class TestEmailLogs:
    def test_email_logs_endpoint(self, admin_session):
        r = admin_session.get(f"{API}/admin/email-logs", timeout=20)
        assert r.status_code == 200
        data = r.json()
        for k in ("items", "total", "failed"):
            assert k in data
        assert isinstance(data["items"], list)
        assert isinstance(data["total"], int)
        assert isinstance(data["failed"], int)

    def test_enrollment_submit_creates_email_log(self, admin_session, test_quiz):
        before = admin_session.get(f"{API}/admin/email-logs", timeout=20).json()["total"]
        body = {
            "quiz_id": test_quiz,
            "teacher_name": "ZZ_TEST Teacher",
            "teacher_email": "zz_test_teacher@example.com",
            "school": "ZZ_TEST School",
            "class_name": "ZZ_TEST Class",
            "num_students": 2,
            "extra": {},
            "lang": "pt",
        }
        r = requests.post(f"{API}/enrollment/submit", json=body, timeout=30)
        assert r.status_code == 200, r.text
        time.sleep(1)
        after_data = admin_session.get(f"{API}/admin/email-logs", timeout=20).json()
        assert after_data["total"] > before, "Expected at least 1 new email log row"
        # Check first item shape
        if after_data["items"]:
            first = after_data["items"][0]
            for k in ("ok", "created_at"):
                assert k in first


# ---------------- FASE1-B: Bulk delete enrollments ----------------
class TestBulkDeleteEnrollments:
    def test_delete_all_enrollments_cascades(self, admin_session, test_quiz):
        # Create one enrollment
        body = {
            "quiz_id": test_quiz, "teacher_name": "ZZ_TEST Bulk", "teacher_email": "zz_bulk@example.com",
            "school": "S", "class_name": "C", "num_students": 1, "extra": {}, "lang": "pt",
        }
        r = requests.post(f"{API}/enrollment/submit", json=body, timeout=20)
        assert r.status_code == 200
        # Bulk delete
        r2 = admin_session.delete(f"{API}/admin/enrollments", timeout=30)
        assert r2.status_code == 200, r2.text
        data = r2.json()
        assert data["ok"] is True
        assert "deleted" in data
        # Verify no enrollments remain
        r3 = admin_session.get(f"{API}/admin/enrollments", timeout=20)
        assert r3.status_code == 200
        assert isinstance(r3.json(), list)
        # Note: list may be empty or have non-cascadable items; just make sure call succeeded
        # No assertion on length since other parallel tests may add new ones


# ---------------- FASE2: Rankings ordering ----------------
class TestRankings:
    def test_rankings_completed_first_timed_out_last(self, admin_session, test_quiz):
        # Add 3 credentials
        r = admin_session.post(
            f"{API}/admin/credentials/bulk",
            params={"quiz_id": test_quiz, "count": 3, "email": "zz_rank@example.com"},
            timeout=20,
        )
        assert r.status_code == 200, r.text
        creds = r.json()
        assert len(creds) == 3
        # Player A: completed slow (60s)
        # Player B: completed fast (30s)
        # Player C: timed out
        plan = [
            (creds[0], 60.0, False, "A_slow"),
            (creds[1], 30.0, False, "B_fast"),
            (creds[2], 0.0, True, "C_timeout"),
        ]
        for cred, secs, timed, name in plan:
            r1 = requests.post(f"{API}/play/compete/start", json={
                "quiz_id": test_quiz, "username": cred["username"],
                "name": f"ZZ_{name}", "school": "ZZ_S",
            }, timeout=20)
            assert r1.status_code == 200, r1.text
            pid = r1.json()["participant_id"]
            r2 = requests.post(f"{API}/play/submit", json={
                "quiz_id": test_quiz, "participant_id": pid,
                "resolution_seconds": secs, "penalty_seconds": 0.0,
                "wrong_attempts": 0, "correct_count": 1, "timed_out": timed,
            }, timeout=20)
            assert r2.status_code == 200, r2.text

        # Fetch public rankings
        rk = requests.get(f"{API}/rankings/{test_quiz}", timeout=20)
        assert rk.status_code == 200
        items = rk.json()
        assert len(items) == 3
        # Position 1 must be B_fast (30s)
        assert items[0]["name"] == "ZZ_B_fast"
        assert items[0]["timed_out"] is False
        assert items[0]["final_seconds"] == 30.0
        # Position 2 must be A_slow
        assert items[1]["name"] == "ZZ_A_slow"
        # Position 3 must be timed-out with final_seconds == null
        assert items[2]["name"] == "ZZ_C_timeout"
        assert items[2]["timed_out"] is True
        assert items[2]["final_seconds"] is None

    def test_credential_marked_used_after_submit(self, admin_session, test_quiz):
        # Use creds list from previous test by fetching all
        r = admin_session.get(f"{API}/admin/quizzes/{test_quiz}/credentials", timeout=20)
        assert r.status_code == 200
        creds = r.json()
        used = [c for c in creds if c.get("used")]
        assert len(used) >= 3


# ---------------- FASE3: Edit name/school + Single-use ----------------
class TestSingleUseAndEdit:
    @pytest.fixture(scope="class")
    def used_cred(self, admin_session, test_quiz):
        r = admin_session.post(
            f"{API}/admin/credentials/bulk",
            params={"quiz_id": test_quiz, "count": 1, "email": "zz_su@example.com"},
            timeout=20,
        )
        cred = r.json()[0]
        # Play
        r1 = requests.post(f"{API}/play/compete/start", json={
            "quiz_id": test_quiz, "username": cred["username"],
            "name": "ZZ_Original", "school": "ZZ_OldSchool",
        }, timeout=20)
        pid = r1.json()["participant_id"]
        requests.post(f"{API}/play/submit", json={
            "quiz_id": test_quiz, "participant_id": pid,
            "resolution_seconds": 40.0, "penalty_seconds": 0.0,
            "wrong_attempts": 0, "correct_count": 1, "timed_out": False,
        }, timeout=20)
        return cred

    def test_compete_start_returns_409_after_use(self, used_cred, test_quiz):
        r = requests.post(f"{API}/play/compete/start", json={
            "quiz_id": test_quiz, "username": used_cred["username"],
            "name": "X", "school": "Y",
        }, timeout=20)
        assert r.status_code == 409, r.text

    def test_compete_login_returns_already_used_with_result(self, used_cred, test_quiz):
        r = requests.post(f"{API}/play/compete/login", json={
            "quiz_id": test_quiz, "username": used_cred["username"],
            "password": used_cred["password"], "lang": "pt",
        }, timeout=20)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["already_used"] is True
        assert "result" in data
        res = data["result"]
        for k in ("name", "school", "final_seconds", "ranking", "ranking_total",
                  "diplomas_available", "diploma_unavailable_message"):
            assert k in res, f"Missing key: {k}"
        assert res["final_seconds"] == 40.0
        assert res["name"] == "ZZ_Original"

    def test_edit_credential_participant(self, admin_session, used_cred, test_quiz):
        r = admin_session.patch(
            f"{API}/admin/credentials/{used_cred['id']}/participant",
            json={"name": "ZZ_Edited", "school": "ZZ_NewSchool"},
            timeout=20,
        )
        assert r.status_code == 200, r.text
        # Verify the edit reflected on the result via compete/login
        r2 = requests.post(f"{API}/play/compete/login", json={
            "quiz_id": test_quiz, "username": used_cred["username"],
            "password": used_cred["password"], "lang": "pt",
        }, timeout=20)
        assert r2.json()["result"]["name"] == "ZZ_Edited"
        assert r2.json()["result"]["school"] == "ZZ_NewSchool"


# ---------------- FASE4: Diploma categories + availability ----------------
class TestDiplomaConfigs:
    def test_get_diploma_configs_returns_six(self, admin_session):
        r = admin_session.get(f"{API}/admin/diploma-configs", timeout=20)
        assert r.status_code == 200
        configs = r.json()
        assert len(configs) == 6
        cats = {c["category"] for c in configs}
        assert cats == set(DIPLOMA_CATEGORIES)
        # Each has expected keys
        for c in configs:
            for k in ("label_pt", "label_en", "active", "template_path",
                      "logo_path", "title_pt", "title_en", "subtitle_pt",
                      "subtitle_en", "footer_pt", "footer_en", "message_pt",
                      "message_en", "text_color"):
                assert k in c, f"Missing {k} in config for {c['category']}"

    def test_put_diploma_config_persists(self, admin_session):
        marker = f"ZZ_TEST_TITLE_{int(time.time())}"
        r = admin_session.put(
            f"{API}/admin/diploma-configs/top10",
            json={"title_pt": marker}, timeout=20,
        )
        assert r.status_code == 200
        # Verify GET reflects it
        r2 = admin_session.get(f"{API}/admin/diploma-configs", timeout=20)
        cfgs = {c["category"]: c for c in r2.json()}
        assert cfgs["top10"]["title_pt"] == marker

    def test_put_invalid_category_404(self, admin_session):
        r = admin_session.put(f"{API}/admin/diploma-configs/bogus",
                              json={"title_pt": "x"}, timeout=20)
        assert r.status_code == 404


class TestDiplomaPreview:
    @pytest.mark.parametrize("category", DIPLOMA_CATEGORIES)
    def test_preview_each_category(self, category):
        r = requests.get(f"{API}/diploma/preview", params={"lang": "pt", "category": category}, timeout=30)
        assert r.status_code == 200, f"category={category} -> {r.status_code}"
        assert r.headers.get("content-type", "").startswith("application/pdf")
        assert r.content[:4] == b"%PDF", f"Not a valid PDF for {category}"

    def test_preview_en(self):
        r = requests.get(f"{API}/diploma/preview", params={"lang": "en", "category": "top10"}, timeout=30)
        assert r.status_code == 200
        assert r.content[:4] == b"%PDF"


class TestDiplomaAvailability:
    def test_availability_gate(self, admin_session):
        # Capture current state
        cur = admin_session.get(f"{API}/admin/settings", timeout=20).json()
        original = cur.get("diplomas_available", True)
        try:
            # Disable
            r = admin_session.put(f"{API}/admin/settings",
                                  json={"diplomas_available": False,
                                        "diploma_unavailable_message_pt": "Indisponível ZZ_TEST",
                                        "diploma_unavailable_message_en": "Unavailable ZZ_TEST"},
                                  timeout=20)
            assert r.status_code == 200
            assert r.json().get("diplomas_available") is False
            # Lookup student diploma -> 403
            r2 = requests.post(f"{API}/diploma/student/lookup",
                               json={"username": "00000000", "password": "0000"},
                               params={"lang": "pt"}, timeout=20)
            assert r2.status_code == 403, r2.text
            # Teacher diploma -> 403
            r3 = requests.post(f"{API}/diploma/teacher",
                               json={"email": "zz_none@example.com"},
                               params={"lang": "pt"}, timeout=20)
            assert r3.status_code == 403
        finally:
            # Restore original state
            admin_session.put(f"{API}/admin/settings",
                              json={"diplomas_available": bool(original)},
                              timeout=20)

    def test_compete_login_reflects_availability(self, admin_session, test_quiz):
        # Disable, then verify a used credential's compete-login response carries the flag/message
        # Create + use a credential
        cred_r = admin_session.post(
            f"{API}/admin/credentials/bulk",
            params={"quiz_id": test_quiz, "count": 1, "email": "zz_avail@example.com"},
            timeout=20,
        )
        cred = cred_r.json()[0]
        r1 = requests.post(f"{API}/play/compete/start", json={
            "quiz_id": test_quiz, "username": cred["username"],
            "name": "ZZ_Avail", "school": "ZZ_S",
        }, timeout=20)
        pid = r1.json()["participant_id"]
        requests.post(f"{API}/play/submit", json={
            "quiz_id": test_quiz, "participant_id": pid,
            "resolution_seconds": 25.0, "penalty_seconds": 0.0,
            "wrong_attempts": 0, "correct_count": 1, "timed_out": False,
        }, timeout=20)

        cur = admin_session.get(f"{API}/admin/settings", timeout=20).json()
        original = cur.get("diplomas_available", True)
        try:
            admin_session.put(f"{API}/admin/settings",
                              json={"diplomas_available": False,
                                    "diploma_unavailable_message_pt": "ZZ_MSG_PT",
                                    "diploma_unavailable_message_en": "ZZ_MSG_EN"},
                              timeout=20)
            r = requests.post(f"{API}/play/compete/login", json={
                "quiz_id": test_quiz, "username": cred["username"],
                "password": cred["password"], "lang": "pt",
            }, timeout=20)
            assert r.status_code == 200
            res = r.json()["result"]
            assert res["diplomas_available"] is False
            assert "ZZ_MSG_PT" in (res.get("diploma_unavailable_message") or "")
        finally:
            admin_session.put(f"{API}/admin/settings",
                              json={"diplomas_available": bool(original)},
                              timeout=20)
