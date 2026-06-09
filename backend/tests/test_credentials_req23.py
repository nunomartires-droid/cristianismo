"""
Backend tests for Credentials follow-ups (req 23 batch):
- Single credential email mandatory (POST /api/admin/credentials)
- Bulk credentials require teacher email query param (POST /api/admin/credentials/bulk)
- list credentials joins participation result_* fields
- POST /api/play/submit stores correct_count
- Enrollment-generated credentials carry teacher_email
Cleans up all created data at the end.
"""
import os
import pytest
import requests

BASE_URL = os.environ['REACT_APP_BACKEND_URL'].rstrip('/')
ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"
TEACHER_EMAIL = "teacher_test@example.com"


@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
               timeout=15)
    assert r.status_code == 200, f"Admin login failed: {r.status_code} {r.text}"
    token = r.json().get("token")
    s.headers.update({"Authorization": f"Bearer {token}"})
    return s


@pytest.fixture(scope="module")
def quiz_id(admin_session):
    # Deactivate any existing active competition quiz so the new one is the active comp
    existing = admin_session.get(f"{BASE_URL}/api/admin/quizzes").json()
    deactivated = []
    for q in existing:
        if q.get("type") == "competition" and q.get("active"):
            admin_session.put(f"{BASE_URL}/api/admin/quizzes/{q['id']}", json={"active": False})
            deactivated.append(q["id"])
    r = admin_session.post(f"{BASE_URL}/api/admin/quizzes", json={
        "name_pt": "TEST Quiz Req23",
        "name_en": "TEST Quiz Req23",
        "type": "competition",
        "active": True,
        "order": 999,
        "global_time_seconds": 300,
    })
    assert r.status_code == 200, r.text
    qid = r.json()["id"]
    # Add one question
    rq = admin_session.post(f"{BASE_URL}/api/admin/quizzes/{qid}/questions", json={
        "image_path": "",
        "question_pt": "1+1?",
        "question_en": "1+1?",
        "options_pt": ["2", "3", "4", "5", "6"],
        "options_en": ["2", "3", "4", "5", "6"],
        "correct_index": 0,
        "max_time_seconds": 60,
        "penalty_seconds": 10,
        "order": 0,
    })
    assert rq.status_code == 200, rq.text
    yield qid
    # Cleanup
    admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{qid}")
    for dq in deactivated:
        admin_session.put(f"{BASE_URL}/api/admin/quizzes/{dq}", json={"active": True})


# ===== Single credential email mandatory =====

def test_create_credential_empty_email_400(admin_session, quiz_id):
    r = admin_session.post(f"{BASE_URL}/api/admin/credentials",
                           json={"quiz_id": quiz_id, "email": ""})
    assert r.status_code == 400
    assert "obrigat" in r.json().get("detail", "").lower()


def test_create_credential_no_at_400(admin_session, quiz_id):
    r = admin_session.post(f"{BASE_URL}/api/admin/credentials",
                           json={"quiz_id": quiz_id, "email": "notanemail"})
    assert r.status_code == 400


def test_create_credential_valid_email_200(admin_session, quiz_id):
    r = admin_session.post(f"{BASE_URL}/api/admin/credentials",
                           json={"quiz_id": quiz_id, "email": TEACHER_EMAIL})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["email"] == TEACHER_EMAIL
    assert len(d["username"]) == 8 and d["username"].isdigit()
    assert len(d["password"]) == 4 and d["password"].isdigit()


# ===== Bulk credentials require teacher email =====

def test_bulk_missing_email_query_422(admin_session, quiz_id):
    r = admin_session.post(f"{BASE_URL}/api/admin/credentials/bulk",
                           params={"quiz_id": quiz_id, "count": 3})
    assert r.status_code == 422, r.text


def test_bulk_empty_email_400(admin_session, quiz_id):
    r = admin_session.post(f"{BASE_URL}/api/admin/credentials/bulk",
                           params={"quiz_id": quiz_id, "count": 3, "email": ""})
    # empty string passes 422 check but fails business check
    assert r.status_code == 400


def test_bulk_with_email_creates_n_with_email(admin_session, quiz_id):
    r = admin_session.post(f"{BASE_URL}/api/admin/credentials/bulk",
                           params={"quiz_id": quiz_id, "count": 5, "email": TEACHER_EMAIL})
    assert r.status_code == 200, r.text
    out = r.json()
    assert len(out) == 5
    for c in out:
        assert c["email"] == TEACHER_EMAIL
        assert len(c["username"]) == 8
        assert len(c["password"]) == 4


# ===== List credentials joins participation =====

def test_list_credentials_columns_dash_initially(admin_session, quiz_id):
    r = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/credentials")
    assert r.status_code == 200
    items = r.json()
    assert len(items) >= 1
    # No participation yet -> no result_* fields (or None)
    for it in items:
        assert "result_time" not in it or it.get("result_time") is None


def test_play_submit_correct_count_and_list(admin_session, quiz_id):
    # Pick a credential
    creds = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/credentials").json()
    cred = creds[0]
    # login
    rl = requests.post(f"{BASE_URL}/api/play/compete/login", json={
        "quiz_id": quiz_id, "username": cred["username"], "password": cred["password"]
    }, timeout=15)
    assert rl.status_code == 200, rl.text
    # start
    rs = requests.post(f"{BASE_URL}/api/play/compete/start", json={
        "quiz_id": quiz_id, "username": cred["username"],
        "name": "TEST Player", "school": "TEST School"
    }, timeout=15)
    assert rs.status_code == 200, rs.text
    pid = rs.json()["participant_id"]
    # submit
    rsub = requests.post(f"{BASE_URL}/api/play/submit", json={
        "quiz_id": quiz_id,
        "participant_id": pid,
        "resolution_seconds": 30.0,
        "penalty_seconds": 20.0,
        "wrong_attempts": 2,
        "correct_count": 5,
    }, timeout=15)
    assert rsub.status_code == 200, rsub.text
    d = rsub.json()
    assert d["correct_count"] == 5
    assert d["wrong_attempts"] == 2
    assert abs(d["final_seconds"] - 50.0) < 0.001

    # Re-list -> should now show result_*
    items = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/credentials").json()
    match = [it for it in items if it["username"] == cred["username"]]
    assert len(match) == 1
    it = match[0]
    assert it.get("result_name") == "TEST Player"
    assert it.get("result_school") == "TEST School"
    assert abs(it.get("result_time") - 50.0) < 0.001
    assert it.get("result_wrong") == 2
    assert it.get("result_correct") == 5


# ===== Enrollment regression: teacher_email on generated credentials =====

def test_enrollment_credentials_have_teacher_email(admin_session, quiz_id):
    # quiz_id fixture ensures it's the only active competition quiz
    payload = {
        "teacher_name": "TEST Teacher",
        "teacher_email": "Enroll_TEST@example.com",
        "school": "TEST School",
        "class_name": "TEST Class",
        "num_students": 3,
        "extra": {},
        "lang": "pt",
    }
    r = requests.post(f"{BASE_URL}/api/enrollment/submit", json=payload, timeout=20)
    assert r.status_code == 200, r.text
    enr_id = r.json()["id"]
    # fetch credentials list for the quiz -> ensure 3 new ones with this email exist
    creds = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/credentials").json()
    matching = [c for c in creds if c.get("email") == "enroll_test@example.com"]
    assert len(matching) == 3, f"Expected 3 enrollment credentials, got {len(matching)}"
    # cleanup enrollment (also deletes those credentials)
    admin_session.delete(f"{BASE_URL}/api/admin/enrollments/{enr_id}")


# ===== Final cleanup of all credentials remaining =====

def test_zz_cleanup(admin_session, quiz_id):
    admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/credentials")
    # delete all participations for this quiz directly via repeated submit? No API; quiz deletion handles it
    # Cascade happens on quiz deletion in fixture teardown.
