"""
Tests for the new "Partilhar o meu diploma" feature (REQ 34):
- POST /api/diploma/student/lookup
- GET  /api/diploma/{participation_id}/image
- GET  /api/diploma/{participation_id}/info
+ regression: GET /api/diploma/{id}, POST /api/diploma/teacher merged PDF

Run with:
    pytest /app/backend/tests/test_diploma_share_req34.py -v
"""
import os
import io
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"

ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASS = "Natal2026!"
TEACHER_EMAIL = "TEST_teacher_req34@example.com"


# ---------- fixtures ----------
@pytest.fixture(scope="session")
def admin_session():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASS})
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="session")
def seed_data(admin_session):
    """Create quiz + 3 credentials, play 2 of them so we have completed participations."""
    qr = admin_session.post(f"{API}/admin/quizzes", json={
        "name_pt": "TEST_REQ34_Concurso",
        "name_en": "TEST_REQ34_Contest",
        "type": "competition",
        "duration_seconds": 600,
    })
    assert qr.status_code in (200, 201), qr.text
    quiz_id = qr.json()["id"]

    admin_session.post(f"{API}/admin/quizzes/{quiz_id}/questions", json={
        "title_pt": "2+2?", "title_en": "2+2?",
        "answer": "4", "points": 1, "order": 1,
    })

    br = admin_session.post(
        f"{API}/admin/credentials/bulk",
        params={"quiz_id": quiz_id, "count": 3, "email": TEACHER_EMAIL},
    )
    assert br.status_code in (200, 201), br.text
    creds = br.json()

    def play(cred, resolution, penalty, correct, wrong, school):
        lr = requests.post(f"{API}/play/compete/login", json={
            "username": cred["username"], "password": cred["password"], "quiz_id": quiz_id,
        })
        assert lr.status_code == 200, lr.text
        sr = requests.post(f"{API}/play/compete/start", json={
            "quiz_id": quiz_id, "username": cred["username"],
            "name": f"TEST Aluno {cred['username'][-2:]}",
            "school": school,
        })
        assert sr.status_code == 200, sr.text
        pid = sr.json()["participant_id"]
        subr = requests.post(f"{API}/play/submit", json={
            "quiz_id": quiz_id, "participant_id": pid,
            "participant_name": "",
            "resolution_seconds": resolution,
            "penalty_seconds": penalty,
            "wrong_attempts": wrong,
            "correct_count": correct,
        })
        assert subr.status_code == 200, subr.text
        return subr.json()

    sub_a = play(creds[0], 30.0, 0.0, 5, 0, "TEST Escola A")  # best ranking=1
    sub_b = play(creds[1], 60.0, 5.0, 3, 1, "TEST Escola B")  # ranking=2

    return {"quiz_id": quiz_id, "creds": creds, "participations": [sub_a, sub_b]}


@pytest.fixture(scope="session", autouse=True)
def cleanup(admin_session, seed_data):
    yield
    try:
        admin_session.delete(f"{API}/admin/quizzes/{seed_data['quiz_id']}")
    except Exception:
        pass


# ---------- REQ 34a: POST /diploma/student/lookup ----------
class TestStudentLookup:
    def test_valid_creds_returns_participation_id(self, seed_data):
        c = seed_data["creds"][0]
        r = requests.post(f"{API}/diploma/student/lookup", params={"lang": "pt"},
                          json={"username": c["username"], "password": c["password"]})
        assert r.status_code == 200, r.text
        data = r.json()
        assert "participation_id" in data and isinstance(data["participation_id"], str)
        assert data["participation_id"] == seed_data["participations"][0]["id"]
        assert "name" in data
        assert data["name"].startswith("TEST Aluno")

    def test_invalid_creds_401(self):
        r = requests.post(f"{API}/diploma/student/lookup",
                          json={"username": "00000000", "password": "0000"})
        assert r.status_code == 401

    def test_valid_creds_no_participation_404(self, seed_data):
        c = seed_data["creds"][2]  # not played
        r = requests.post(f"{API}/diploma/student/lookup",
                          json={"username": c["username"], "password": c["password"]})
        assert r.status_code == 404

    def test_lookup_en(self, seed_data):
        c = seed_data["creds"][1]
        r = requests.post(f"{API}/diploma/student/lookup", params={"lang": "en"},
                          json={"username": c["username"], "password": c["password"]})
        assert r.status_code == 200
        assert r.json()["participation_id"] == seed_data["participations"][1]["id"]


# ---------- REQ 34b: GET /diploma/{id}/image ----------
class TestDiplomaImage:
    def test_image_pt_is_png(self, seed_data):
        pid = seed_data["participations"][0]["id"]
        r = requests.get(f"{API}/diploma/{pid}/image", params={"lang": "pt"})
        assert r.status_code == 200, r.text
        assert r.headers["content-type"].startswith("image/png")
        # PNG magic bytes
        assert r.content[:8] == b"\x89PNG\r\n\x1a\n"
        assert len(r.content) > 1000

    def test_image_en_is_png(self, seed_data):
        pid = seed_data["participations"][1]["id"]
        r = requests.get(f"{API}/diploma/{pid}/image", params={"lang": "en"})
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("image/png")
        assert r.content[:8] == b"\x89PNG\r\n\x1a\n"

    def test_image_unknown_id_404(self):
        r = requests.get(f"{API}/diploma/non-existent-id-xyz/image")
        assert r.status_code == 404


# ---------- REQ 34c: GET /diploma/{id}/info ----------
class TestDiplomaInfo:
    def test_info_returns_expected_fields(self, seed_data):
        pid = seed_data["participations"][0]["id"]
        r = requests.get(f"{API}/diploma/{pid}/info", params={"lang": "pt"})
        assert r.status_code == 200, r.text
        data = r.json()
        for key in ("name", "school", "quiz_name", "final_seconds", "score", "ranking", "ranking_total"):
            assert key in data, f"missing {key} in info response"
        assert data["name"].startswith("TEST Aluno")
        assert data["school"] == "TEST Escola A"
        assert "TEST_REQ34_Concurso" in data["quiz_name"]
        assert isinstance(data["final_seconds"], (int, float))
        assert data["final_seconds"] == 30.0
        # Best player => ranking=1, ranking_total=2
        assert data["ranking"] == 1
        assert data["ranking_total"] == 2

    def test_info_en_uses_english_quiz_name(self, seed_data):
        pid = seed_data["participations"][1]["id"]
        r = requests.get(f"{API}/diploma/{pid}/info", params={"lang": "en"})
        assert r.status_code == 200
        data = r.json()
        assert "TEST_REQ34_Contest" in data["quiz_name"]
        assert data["ranking"] == 2
        assert data["ranking_total"] == 2

    def test_info_unknown_id_404(self):
        r = requests.get(f"{API}/diploma/non-existent-id-xyz/info")
        assert r.status_code == 404


# ---------- REGRESSION ----------
class TestRegression:
    def test_diploma_pdf_still_works(self, seed_data):
        pid = seed_data["participations"][0]["id"]
        r = requests.get(f"{API}/diploma/{pid}", params={"lang": "pt"})
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("application/pdf")
        assert r.content[:4] == b"%PDF"

    def test_teacher_merged_pdf_still_works(self):
        r = requests.post(f"{API}/diploma/teacher", params={"lang": "pt"},
                          json={"email": TEACHER_EMAIL})
        assert r.status_code == 200, r.text
        assert r.headers["content-type"].startswith("application/pdf")
        assert r.content[:4] == b"%PDF"
        try:
            from pypdf import PdfReader
        except Exception:
            from PyPDF2 import PdfReader  # type: ignore
        reader = PdfReader(io.BytesIO(r.content))
        assert len(reader.pages) == 2
