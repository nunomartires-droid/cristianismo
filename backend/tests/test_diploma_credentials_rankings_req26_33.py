"""
Tests for REQs 26, 27, 28, 29, 32, 33 (diploma student/teacher fetch,
diploma preview, credentials enrichment + xlsx export, ranking_top_n=0).

Run with:
    pytest /app/backend/tests/test_diploma_credentials_rankings_req26_33.py -v
"""
import os
import io
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"

ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASS = "Natal2026!"
TEACHER_EMAIL = "TEST_teacher_req2633@example.com"


# ---------- fixtures ----------
@pytest.fixture(scope="session")
def admin_session():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASS})
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="session")
def original_settings(admin_session):
    r = admin_session.get(f"{API}/settings")
    assert r.status_code == 200
    return r.json()


@pytest.fixture(scope="session")
def seed_data(admin_session):
    """Create a competition quiz, 3 credentials (same teacher email),
    play 2 of them to create participations. Returns dict with ids and creds."""
    # create quiz (competition)
    qr = admin_session.post(f"{API}/admin/quizzes", json={
        "name_pt": "TEST_REQ2633_Concurso",
        "name_en": "TEST_REQ2633_Contest",
        "type": "competition",
        "duration_seconds": 600,
    })
    assert qr.status_code in (200, 201), qr.text
    quiz = qr.json()
    quiz_id = quiz["id"]

    # add 1 question so the quiz is valid
    qq = admin_session.post(f"{API}/admin/quizzes/{quiz_id}/questions", json={
        "title_pt": "2+2?", "title_en": "2+2?",
        "answer": "4", "points": 1, "order": 1,
    })
    # not strictly required to succeed for our tests, but log for debug
    if qq.status_code not in (200, 201):
        print("question create:", qq.status_code, qq.text)

    # bulk credentials (3) for one teacher email
    br = admin_session.post(
        f"{API}/admin/credentials/bulk",
        params={"quiz_id": quiz_id, "count": 3, "email": TEACHER_EMAIL},
    )
    assert br.status_code in (200, 201), br.text
    creds = br.json()
    assert isinstance(creds, list) and len(creds) == 3

    # Play 2 of them so they have participations with different final_seconds
    def play(cred, resolution, penalty, correct, wrong):
        # login
        lr = requests.post(f"{API}/play/compete/login", json={
            "username": cred["username"], "password": cred["password"], "quiz_id": quiz_id,
        })
        assert lr.status_code == 200, lr.text
        sr = requests.post(f"{API}/play/compete/start", json={
            "quiz_id": quiz_id, "username": cred["username"],
            "name": f"TEST Student {cred['username'][-2:]}",
            "school": "TEST School",
        })
        assert sr.status_code == 200, sr.text
        pid = sr.json()["participant_id"]
        subr = requests.post(f"{API}/play/submit", json={
            "quiz_id": quiz_id,
            "participant_id": pid,
            "participant_name": "",
            "resolution_seconds": resolution,
            "penalty_seconds": penalty,
            "wrong_attempts": wrong,
            "correct_count": correct,
        })
        assert subr.status_code == 200, subr.text
        return subr.json()

    sub_a = play(creds[0], 30.0, 0.0, 5, 0)   # final 30s, best
    sub_b = play(creds[1], 60.0, 5.0, 3, 1)   # final 65s
    # creds[2] does NOT play

    return {
        "quiz_id": quiz_id,
        "creds": creds,
        "participations": [sub_a, sub_b],
    }


@pytest.fixture(scope="session", autouse=True)
def cleanup(admin_session, original_settings, seed_data):
    yield
    # restore ranking_top_n
    try:
        admin_session.put(f"{API}/admin/settings", json={
            "ranking_top_n": int(original_settings.get("ranking_top_n", 10) or 10),
        })
    except Exception:
        pass
    # delete quiz (cascade should remove credentials/participations if implemented;
    # otherwise leftover TEST_ data is fine — prefixed for identification)
    try:
        admin_session.delete(f"{API}/admin/quizzes/{seed_data['quiz_id']}")
    except Exception:
        pass


# ---------- REQ 28: diploma preview + by-participation ----------
class TestReq28DiplomaPreview:
    def test_preview_pt(self):
        r = requests.get(f"{API}/diploma/preview", params={"lang": "pt"})
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("application/pdf")
        assert r.content[:4] == b"%PDF"
        assert len(r.content) > 1000

    def test_preview_en(self):
        r = requests.get(f"{API}/diploma/preview", params={"lang": "en"})
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("application/pdf")
        assert r.content[:4] == b"%PDF"

    def test_diploma_by_participation(self, seed_data):
        pid = seed_data["participations"][0]["id"]
        r = requests.get(f"{API}/diploma/{pid}", params={"lang": "pt"})
        assert r.status_code == 200, r.text
        assert r.headers["content-type"].startswith("application/pdf")
        assert r.content[:4] == b"%PDF"
        assert len(r.content) > 1000


# ---------- REQ 26: POST /diploma/student ----------
class TestReq26StudentDiploma:
    def test_valid_credentials_returns_pdf(self, seed_data):
        c = seed_data["creds"][0]
        r = requests.post(f"{API}/diploma/student", params={"lang": "pt"},
                          json={"username": c["username"], "password": c["password"]})
        assert r.status_code == 200, r.text
        assert r.headers["content-type"].startswith("application/pdf")
        assert r.content[:4] == b"%PDF"

    def test_invalid_credentials_401(self):
        r = requests.post(f"{API}/diploma/student",
                          json={"username": "00000000", "password": "0000"})
        assert r.status_code == 401

    def test_valid_creds_no_participation_404(self, seed_data):
        c = seed_data["creds"][2]  # not played
        r = requests.post(f"{API}/diploma/student",
                          json={"username": c["username"], "password": c["password"]})
        assert r.status_code == 404


# ---------- REQ 27: POST /diploma/teacher merged PDF ----------
class TestReq27TeacherDiploma:
    def test_unknown_email_404(self):
        r = requests.post(f"{API}/diploma/teacher",
                          json={"email": "TEST_unknown_xyz@example.com"})
        assert r.status_code == 404

    def test_invalid_email_400(self):
        r = requests.post(f"{API}/diploma/teacher", json={"email": "not-an-email"})
        assert r.status_code == 400

    def test_valid_teacher_returns_merged_pdf(self, seed_data):
        r = requests.post(f"{API}/diploma/teacher", params={"lang": "pt"},
                          json={"email": TEACHER_EMAIL})
        assert r.status_code == 200, r.text
        assert r.headers["content-type"].startswith("application/pdf")
        assert r.content[:4] == b"%PDF"
        # Count pages (very rough: count "/Type /Page" occurrences, not /Pages)
        try:
            from pypdf import PdfReader
        except Exception:
            from PyPDF2 import PdfReader  # type: ignore
        reader = PdfReader(io.BytesIO(r.content))
        assert len(reader.pages) == 2, f"expected 2 pages (2 students played), got {len(reader.pages)}"


# ---------- REQ 32: credentials enrichment + xlsx export ----------
class TestReq32Credentials:
    def test_list_credentials_has_quiz_and_ranking(self, admin_session, seed_data):
        qid = seed_data["quiz_id"]
        r = admin_session.get(f"{API}/admin/quizzes/{qid}/credentials")
        assert r.status_code == 200, r.text
        rows = r.json()
        assert len(rows) == 3
        # all rows must have result_quiz key
        for row in rows:
            assert "result_quiz" in row
            assert row["result_quiz"]  # non-empty (quiz name PT)
        # rows that played should have result_ranking
        played = [r for r in rows if r.get("result_time") is not None]
        assert len(played) == 2
        ranks = sorted([r["result_ranking"] for r in played])
        assert ranks == [1, 2], f"rankings: {ranks}"

    def test_export_xlsx(self, admin_session, seed_data):
        qid = seed_data["quiz_id"]
        r = admin_session.get(f"{API}/admin/quizzes/{qid}/credentials/export")
        assert r.status_code == 200, r.text
        ctype = r.headers["content-type"]
        assert "spreadsheetml" in ctype or "xlsx" in ctype.lower(), ctype
        assert r.content[:2] == b"PK"  # xlsx is a zip
        # Validate headers
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(r.content))
        ws = wb.active
        header = [c.value for c in ws[1]]
        expected = ["Username", "Senha", "Email", "Nome", "Escola", "Quiz",
                    "Tempo", "Certas", "Erradas", "Ranking"]
        assert header == expected, f"got: {header}"
        # 3 data rows
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        assert len(rows) == 3
        # Verify at least one row has a ranking number
        ranks = [r[9] for r in rows if r[9] not in ("", None)]
        assert sorted(ranks) == [1, 2], f"xlsx rankings: {ranks}"


# ---------- REQ 29: ranking_top_n=0 means ALL ----------
class TestReq29RankingTopN:
    def test_top_n_zero_returns_all(self, admin_session, seed_data):
        qid = seed_data["quiz_id"]
        # set ranking_top_n = 0
        r = admin_session.put(f"{API}/admin/settings", json={"ranking_top_n": 0})
        assert r.status_code == 200, r.text
        # confirm persisted
        s = admin_session.get(f"{API}/settings").json()
        assert s.get("ranking_top_n") == 0, f"settings not persisted: {s.get('ranking_top_n')}"
        # rankings should include both participants
        rr = requests.get(f"{API}/rankings/{qid}")
        assert rr.status_code == 200
        data = rr.json()
        assert len(data) == 2, f"expected 2, got {len(data)}"

    def test_top_n_one_returns_one(self, admin_session, seed_data):
        qid = seed_data["quiz_id"]
        r = admin_session.put(f"{API}/admin/settings", json={"ranking_top_n": 1})
        assert r.status_code == 200
        rr = requests.get(f"{API}/rankings/{qid}")
        assert rr.status_code == 200
        data = rr.json()
        assert len(data) == 1, f"expected 1, got {len(data)}"
