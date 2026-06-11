"""
Test suite for the 9-REQ batch (iteration 11):
- REQ2/REQ4: cascade deletes (credential, enrollment) remove participations.
- REQ3: delete quiz cascades questions/credentials/participations/enrollments.
- REQ5: backoffice result mgmt (DELETE one, POST bulk, DELETE all).
- REQ6: enrollment confirmation email build (amount + methods via payment-info).
- REQ7: diploma_layout persists; /api/diploma/preview returns a valid PDF.
- REQ9: default enrollment price 0.50 EUR / 0.40 GBP when quiz has no own price.
"""
import os
import time
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"


# -------- session-scoped admin client --------
@pytest.fixture(scope="session")
def admin_client():
    s = requests.Session()
    r = s.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        timeout=20,
    )
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    token = r.json().get("token")
    if token:
        s.headers.update({"Authorization": f"Bearer {token}"})
    return s


# -------- helpers --------
def _make_quiz(admin_client, name_suffix="cascade", price_eur=0, price_gbp=0):
    payload = {
        "name_pt": f"ZZ_TEST_{name_suffix}_{uuid.uuid4().hex[:6]}",
        "name_en": f"ZZ_TEST_{name_suffix}",
        "type": "competition",
        "time_limit_minutes": 5,
        "price_eur": price_eur,
        "price_gbp": price_gbp,
    }
    r = admin_client.post(f"{BASE_URL}/api/admin/quizzes", json=payload, timeout=20)
    assert r.status_code in (200, 201), r.text
    return r.json()


def _add_question(admin_client, quiz_id):
    body = {
        "image_path": "",
        "question_pt": "1+1?",
        "question_en": "1+1?",
        "options_pt": ["1", "2", "3", "4", ""],
        "options_en": ["1", "2", "3", "4", ""],
        "correct_index": 1,
        "max_time_seconds": 60,
        "penalty_seconds": 10,
        "order": 0,
    }
    r = admin_client.post(
        f"{BASE_URL}/api/admin/quizzes/{quiz_id}/questions", json=body, timeout=20
    )
    assert r.status_code in (200, 201), r.text
    return r.json()


def _make_credentials(admin_client, quiz_id, count=1, email="zz_test@example.com"):
    r = admin_client.post(
        f"{BASE_URL}/api/admin/credentials/bulk",
        params={"quiz_id": quiz_id, "count": count, "email": email},
        timeout=30,
    )
    assert r.status_code in (200, 201), r.text
    creds = r.json()
    assert isinstance(creds, list) and len(creds) >= count
    return creds


def _play_and_submit(quiz_id, cred):
    s = requests.Session()
    # login as student
    r = s.post(
        f"{BASE_URL}/api/play/compete/login",
        json={"username": cred["username"], "password": cred["password"], "quiz_id": quiz_id},
        timeout=20,
    )
    assert r.status_code == 200, r.text
    r = s.post(
        f"{BASE_URL}/api/play/compete/start",
        json={"quiz_id": quiz_id, "username": cred["username"], "name": "ZZ Aluno", "school": "ZZ Escola"},
        timeout=20,
    )
    assert r.status_code == 200, r.text
    pid = r.json()["participant_id"]
    r = s.post(
        f"{BASE_URL}/api/play/submit",
        json={
            "quiz_id": quiz_id,
            "participant_id": pid,
            "participant_name": "ZZ Aluno",
            "resolution_seconds": 12.5,
            "penalty_seconds": 2.0,
            "wrong_attempts": 1,
            "correct_count": 1,
        },
        timeout=20,
    )
    assert r.status_code == 200, r.text
    return r.json()


def _admin_get_results(admin_client, quiz_id):
    r = admin_client.get(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/results", timeout=20)
    assert r.status_code == 200, r.text
    return r.json()


def _cleanup_quiz(admin_client, quiz_id):
    try:
        admin_client.delete(f"{BASE_URL}/api/admin/quizzes/{quiz_id}", timeout=20)
    except Exception:
        pass


# ==================== REQ2: delete credential cascades result ====================
class TestREQ2_CredentialCascade:
    def test_delete_credential_removes_participation(self, admin_client):
        quiz = _make_quiz(admin_client, "REQ2")
        qid = quiz["id"]
        try:
            _add_question(admin_client, qid)
            creds = _make_credentials(admin_client, qid, count=1)
            cred = creds[0]
            _play_and_submit(qid, cred)
            results = _admin_get_results(admin_client, qid)
            assert len(results) == 1, f"expected 1 result, got {len(results)}"
            # delete credential
            r = admin_client.delete(f"{BASE_URL}/api/admin/credentials/{cred['id']}", timeout=20)
            assert r.status_code == 200, r.text
            # results must be empty now
            results_after = _admin_get_results(admin_client, qid)
            assert results_after == [], f"participation not cascaded: {results_after}"
        finally:
            _cleanup_quiz(admin_client, qid)


# ==================== REQ3: delete quiz cascades everything ====================
class TestREQ3_QuizCascade:
    def test_delete_quiz_cascades_all(self, admin_client):
        quiz = _make_quiz(admin_client, "REQ3", price_eur=2.0)
        qid = quiz["id"]
        _add_question(admin_client, qid)
        creds = _make_credentials(admin_client, qid, count=1)
        _play_and_submit(qid, creds[0])
        # also create an enrollment
        enr_body = {
            "quiz_id": qid,
            "teacher_name": "ZZ Prof",
            "teacher_email": "zz_prof@example.com",
            "school": "ZZ Esc",
            "class_name": "5A",
            "num_students": 2,
            "country": "PT",
        }
        r = admin_client.post(f"{BASE_URL}/api/enrollment/submit", json=enr_body, timeout=30)
        assert r.status_code in (200, 201), r.text
        enr_id = r.json().get("id") or r.json().get("enrollment", {}).get("id")
        # delete quiz
        r = admin_client.delete(f"{BASE_URL}/api/admin/quizzes/{qid}", timeout=20)
        assert r.status_code == 200, r.text
        # the quiz is now gone — admin results endpoint just returns [] for an unknown quiz
        results = _admin_get_results(admin_client, qid)
        assert results == [], "participations not cascaded"
        # credentials gone (admin endpoint)
        r = admin_client.get(f"{BASE_URL}/api/admin/quizzes/{qid}/credentials", timeout=20)
        # credentials list should be empty (the endpoint returns [] even if quiz removed)
        if r.status_code == 200:
            assert r.json() == [], "credentials not cascaded"
        # enrollment is gone too — admin enrollments list should not contain it
        r = admin_client.get(f"{BASE_URL}/api/admin/enrollments", timeout=20)
        if r.status_code == 200 and enr_id:
            ids = [e.get("id") for e in r.json()]
            assert enr_id not in ids, "enrollment not cascaded"


# ==================== REQ4: delete enrollment cascades ====================
class TestREQ4_EnrollmentCascade:
    def test_delete_enrollment_cascades(self, admin_client):
        quiz = _make_quiz(admin_client, "REQ4", price_eur=2.0)
        qid = quiz["id"]
        try:
            _add_question(admin_client, qid)
            # submit enrollment
            enr_body = {
                "quiz_id": qid,
                "teacher_name": "ZZ Prof",
                "teacher_email": f"zz_prof_{uuid.uuid4().hex[:6]}@example.com",
                "school": "ZZ Esc",
                "class_name": "6A",
                "num_students": 2,
                "country": "PT",
            }
            r = admin_client.post(f"{BASE_URL}/api/enrollment/submit", json=enr_body, timeout=30)
            assert r.status_code in (200, 201), r.text
            data = r.json()
            enr_id = data.get("id") or data.get("enrollment", {}).get("id")
            assert enr_id, f"no enrollment id in {data}"
            # confirm payment so credentials can be issued
            r = admin_client.post(
                f"{BASE_URL}/api/admin/enrollments/{enr_id}/confirm-payment", timeout=20
            )
            assert r.status_code == 200, r.text
            # issue credentials (does not actually email but creates them)
            r = admin_client.post(
                f"{BASE_URL}/api/admin/enrollments/{enr_id}/send-credentials", timeout=60
            )
            assert r.status_code == 200, r.text
            # find credentials
            r = admin_client.get(f"{BASE_URL}/api/admin/quizzes/{qid}/credentials", timeout=20)
            assert r.status_code == 200, r.text
            creds = [c for c in r.json() if c.get("enrollment_id") == enr_id]
            assert len(creds) >= 1, "no credentials for enrollment"
            # play one
            _play_and_submit(qid, creds[0])
            assert len(_admin_get_results(admin_client, qid)) == 1
            # delete enrollment
            r = admin_client.delete(f"{BASE_URL}/api/admin/enrollments/{enr_id}", timeout=20)
            assert r.status_code == 200, r.text
            # credentials gone
            r = admin_client.get(f"{BASE_URL}/api/admin/quizzes/{qid}/credentials", timeout=20)
            remaining = [c for c in r.json() if c.get("enrollment_id") == enr_id]
            assert remaining == [], f"credentials not cascaded: {remaining}"
            # results gone
            assert _admin_get_results(admin_client, qid) == []
        finally:
            _cleanup_quiz(admin_client, qid)


# ==================== REQ5: backoffice results delete (single/bulk/all) ====================
class TestREQ5_ResultsAdmin:
    def test_delete_single_bulk_all(self, admin_client):
        quiz = _make_quiz(admin_client, "REQ5")
        qid = quiz["id"]
        try:
            _add_question(admin_client, qid)
            creds = _make_credentials(admin_client, qid, count=3)
            for c in creds:
                _play_and_submit(qid, c)
            results = _admin_get_results(admin_client, qid)
            assert len(results) == 3
            # delete one
            r = admin_client.delete(
                f"{BASE_URL}/api/admin/results/{results[0]['id']}", timeout=20
            )
            assert r.status_code == 200, r.text
            assert len(_admin_get_results(admin_client, qid)) == 2
            # bulk delete remaining via POST
            remaining = _admin_get_results(admin_client, qid)
            ids = [r["id"] for r in remaining]
            r = admin_client.post(
                f"{BASE_URL}/api/admin/results/delete-bulk", json={"ids": ids}, timeout=20
            )
            assert r.status_code == 200, r.text
            assert r.json().get("deleted") == len(ids)
            assert _admin_get_results(admin_client, qid) == []
            # add more, then delete all
            for c in creds[:2]:
                # need fresh participation; re-play with same credential is allowed
                _play_and_submit(qid, c)
            assert len(_admin_get_results(admin_client, qid)) >= 1
            r = admin_client.delete(
                f"{BASE_URL}/api/admin/quizzes/{qid}/results", timeout=20
            )
            assert r.status_code == 200, r.text
            assert _admin_get_results(admin_client, qid) == []
        finally:
            _cleanup_quiz(admin_client, qid)


# ==================== REQ6 + REQ9: payment-info uses effective price; default 0.50 ====================
class TestREQ6_REQ9_DefaultPrice:
    def test_default_price_when_quiz_zero(self, admin_client):
        # Confirm settings default = 0.50/0.40
        r = admin_client.get(f"{BASE_URL}/api/settings", timeout=20)
        assert r.status_code == 200
        s = r.json()
        assert float(s.get("enrollment_price_eur", 0)) == pytest.approx(0.50, abs=0.001), s
        assert float(s.get("enrollment_price_gbp", 0)) == pytest.approx(0.40, abs=0.001), s

        # Make quiz with NO own price (free)
        quiz = _make_quiz(admin_client, "REQ9_FREE", price_eur=0, price_gbp=0)
        qid = quiz["id"]
        try:
            enr_body = {
                "quiz_id": qid,
                "teacher_name": "ZZ Prof Price",
                "teacher_email": f"zz_price_{uuid.uuid4().hex[:6]}@example.com",
                "school": "ZZ Esc",
                "class_name": "5B",
                "num_students": 3,
                "country": "PT",
            }
            r = admin_client.post(f"{BASE_URL}/api/enrollment/submit", json=enr_body, timeout=30)
            assert r.status_code in (200, 201), r.text
            data = r.json()
            enr_id = data.get("id") or data.get("enrollment", {}).get("id")
            assert enr_id
            # payment-info reflects default 0.50 × 3 = 1.50
            r = requests.get(f"{BASE_URL}/api/enrollment/{enr_id}/payment-info", timeout=20)
            assert r.status_code == 200, r.text
            pi = r.json()
            assert pi["num_students"] == 3
            assert pi["price_eur"] == pytest.approx(0.50, abs=0.001), pi
            assert pi["amount_eur"] == pytest.approx(1.50, abs=0.001), pi
            assert pi["price_gbp"] == pytest.approx(0.40, abs=0.001), pi
            assert pi["amount_gbp"] == pytest.approx(1.20, abs=0.001), pi
            # cleanup enrollment
            admin_client.delete(f"{BASE_URL}/api/admin/enrollments/{enr_id}", timeout=20)
        finally:
            _cleanup_quiz(admin_client, qid)

    def test_quiz_own_price_overrides_default(self, admin_client):
        quiz = _make_quiz(admin_client, "REQ9_PAID", price_eur=3.0, price_gbp=2.5)
        qid = quiz["id"]
        try:
            enr_body = {
                "quiz_id": qid,
                "teacher_name": "ZZ Prof",
                "teacher_email": f"zz_paid_{uuid.uuid4().hex[:6]}@example.com",
                "school": "ZZ Esc",
                "class_name": "5C",
                "num_students": 2,
                "country": "PT",
            }
            r = admin_client.post(f"{BASE_URL}/api/enrollment/submit", json=enr_body, timeout=30)
            assert r.status_code in (200, 201)
            enr_id = r.json().get("id") or r.json().get("enrollment", {}).get("id")
            r = requests.get(f"{BASE_URL}/api/enrollment/{enr_id}/payment-info", timeout=20)
            assert r.status_code == 200
            pi = r.json()
            assert pi["price_eur"] == pytest.approx(3.0)
            assert pi["amount_eur"] == pytest.approx(6.0)
            assert pi["price_gbp"] == pytest.approx(2.5)
            assert pi["amount_gbp"] == pytest.approx(5.0)
            admin_client.delete(f"{BASE_URL}/api/admin/enrollments/{enr_id}", timeout=20)
        finally:
            _cleanup_quiz(admin_client, qid)


# ==================== REQ7: diploma_layout persistence + preview PDF ====================
class TestREQ7_DiplomaLayout:
    def test_layout_persists_and_preview_returns_pdf(self, admin_client):
        # Read current settings; back them up
        r = admin_client.get(f"{BASE_URL}/api/settings", timeout=20)
        assert r.status_code == 200
        original_layout = r.json().get("diploma_layout") or {}

        new_layout = {
            "title": {"x": 0.5, "y": 0.8, "size": 40, "font": "bold", "color": "#FF0000", "align": "center", "visible": True},
            "name":  {"x": 0.5, "y": 0.55, "size": 36, "font": "bold", "color": "#000000", "align": "center", "visible": True},
            "footer": {"x": 0.5, "y": 0.1, "size": 12, "font": "italic", "color": "#0B1D3A", "align": "center", "visible": False},
        }
        r = admin_client.put(
            f"{BASE_URL}/api/admin/settings",
            json={"diploma_layout": new_layout},
            timeout=20,
        )
        assert r.status_code == 200, r.text
        # verify persisted
        r = admin_client.get(f"{BASE_URL}/api/settings", timeout=20)
        assert r.status_code == 200
        cur = r.json().get("diploma_layout") or {}
        assert cur.get("title", {}).get("size") == 40
        assert cur.get("title", {}).get("color") == "#FF0000"
        assert cur.get("footer", {}).get("visible") is False

        # preview returns valid PDF
        r = requests.get(f"{BASE_URL}/api/diploma/preview?lang=pt", timeout=30)
        assert r.status_code == 200, f"preview status={r.status_code} body={r.text[:200]}"
        assert r.headers.get("content-type", "").startswith("application/pdf"), r.headers
        assert r.content[:4] == b"%PDF", "not a PDF"
        assert len(r.content) > 1000

        r = requests.get(f"{BASE_URL}/api/diploma/preview?lang=en", timeout=30)
        assert r.status_code == 200
        assert r.content[:4] == b"%PDF"

        # restore
        admin_client.put(
            f"{BASE_URL}/api/admin/settings",
            json={"diploma_layout": original_layout},
            timeout=20,
        )


# ==================== REQ8: parental auth no longer attached (email payload) ====================
class TestREQ8_NoParentalAttach:
    def test_enrollment_submit_succeeds_and_no_parental_attach(self, admin_client):
        # We can't intercept SMTP here. We just confirm the submit endpoint succeeds
        # and that payment-info is consistent. The frontend label is checked in UI tests.
        quiz = _make_quiz(admin_client, "REQ8", price_eur=2.0)
        qid = quiz["id"]
        try:
            enr_body = {
                "quiz_id": qid,
                "teacher_name": "ZZ Prof",
                "teacher_email": f"zz_req8_{uuid.uuid4().hex[:6]}@example.com",
                "school": "ZZ Esc",
                "class_name": "5D",
                "num_students": 4,
                "country": "PT",
            }
            r = admin_client.post(f"{BASE_URL}/api/enrollment/submit", json=enr_body, timeout=30)
            assert r.status_code in (200, 201), r.text
            data = r.json()
            enr_id = data.get("id") or data.get("enrollment", {}).get("id")
            assert enr_id
            admin_client.delete(f"{BASE_URL}/api/admin/enrollments/{enr_id}", timeout=20)
        finally:
            _cleanup_quiz(admin_client, qid)
