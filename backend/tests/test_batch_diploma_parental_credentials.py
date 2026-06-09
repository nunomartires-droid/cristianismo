"""Backend tests for batch:
- Parental PDF settings + auto-attach on enrollment confirmation
- Built-in diploma template (PT/EN) renders configured texts
- Credentials list endpoint (search/sort/export tested in frontend)
"""
import io
import os
import time
import requests
import pytest

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"


@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=15)
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def test_quiz(admin_session):
    """Create active competition quiz + 1 question; cleanup after."""
    # Deactivate any existing competition quizzes to ensure ours is THE active one for enrollment_submit
    existing = admin_session.get(f"{BASE_URL}/api/admin/quizzes").json()
    deactivated = []
    for q in existing:
        if q.get("type") == "competition" and q.get("active"):
            admin_session.put(f"{BASE_URL}/api/admin/quizzes/{q['id']}", json={"active": False})
            deactivated.append(q["id"])

    qr = admin_session.post(f"{BASE_URL}/api/admin/quizzes", json={
        "name_pt": "TEST Batch Quiz PT", "name_en": "TEST Batch Quiz EN",
        "type": "competition", "active": True, "order": 0, "global_time_seconds": 120
    })
    assert qr.status_code == 200, qr.text
    quiz = qr.json()
    quiz_id = quiz["id"]

    qq = admin_session.post(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/questions", json={
        "image_path": "", "question_pt": "1+1?", "question_en": "1+1?",
        "options_pt": ["1", "2", "3", "4", "5"], "options_en": ["1", "2", "3", "4", "5"],
        "correct_index": 1, "max_time_seconds": 30, "penalty_seconds": 5, "order": 0
    })
    assert qq.status_code == 200, qq.text

    yield quiz_id

    # cleanup
    admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{quiz_id}")
    for qid in deactivated:
        admin_session.put(f"{BASE_URL}/api/admin/quizzes/{qid}", json={"active": True})


@pytest.fixture(scope="module")
def participation_id(admin_session, test_quiz):
    """Create a credential + complete competition play -> participation."""
    # Create credential
    cr = admin_session.post(f"{BASE_URL}/api/admin/credentials",
                             json={"quiz_id": test_quiz, "email": "TEST_player@example.com"})
    assert cr.status_code == 200, cr.text
    cred = cr.json()

    # compete login -> start -> submit
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/play/compete/login", json={
        "quiz_id": test_quiz, "username": cred["username"], "password": cred["password"]
    })
    assert r.status_code == 200, r.text
    r = s.post(f"{BASE_URL}/api/play/compete/start", json={
        "quiz_id": test_quiz, "username": cred["username"],
        "name": "TEST Diploma Player", "school": "TEST School"
    })
    assert r.status_code == 200, r.text
    pid = r.json()["participant_id"]
    r = s.post(f"{BASE_URL}/api/play/submit", json={
        "quiz_id": test_quiz, "participant_id": pid,
        "resolution_seconds": 42.5, "penalty_seconds": 7.5,
        "wrong_attempts": 1, "correct_count": 1
    })
    assert r.status_code == 200, r.text
    # Diploma endpoint expects the participation row id, not the participant_id
    return r.json()["id"]


# ---------------- DIPLOMA TESTS ----------------

class TestDiplomaBuiltIn:
    def test_settings_have_diploma_text_defaults(self, admin_session):
        r = admin_session.get(f"{BASE_URL}/api/settings")
        assert r.status_code == 200
        s = r.json()
        for k in ["diploma_title_pt", "diploma_title_en",
                  "diploma_subtitle_pt", "diploma_subtitle_en",
                  "diploma_footer_pt", "diploma_footer_en",
                  "parental_auth_pdf_pt", "parental_auth_pdf_en"]:
            assert k in s, f"missing settings key {k}"

    def test_update_diploma_texts_persist(self, admin_session):
        payload = {
            "diploma_title_pt": "TEST Diploma PT Title",
            "diploma_title_en": "TEST Diploma EN Title",
            "diploma_subtitle_pt": "TEST sub PT",
            "diploma_subtitle_en": "TEST sub EN",
            "diploma_footer_pt": "TEST footer PT",
            "diploma_footer_en": "TEST footer EN",
            "diploma_template_path": "",  # ensure built-in mode
        }
        r = admin_session.put(f"{BASE_URL}/api/admin/settings", json=payload)
        assert r.status_code == 200, r.text
        s = admin_session.get(f"{BASE_URL}/api/settings").json()
        for k, v in payload.items():
            assert s[k] == v, f"{k} not persisted: {s.get(k)}"

    def test_diploma_pdf_pt(self, participation_id):
        r = requests.get(f"{BASE_URL}/api/diploma/{participation_id}?lang=pt", timeout=20)
        assert r.status_code == 200, r.text
        assert r.headers.get("content-type", "").startswith("application/pdf")
        assert r.content.startswith(b"%PDF"), "not a PDF"
        assert len(r.content) > 1024, f"PDF too small ({len(r.content)} bytes)"

    def test_diploma_pdf_en(self, participation_id):
        r = requests.get(f"{BASE_URL}/api/diploma/{participation_id}?lang=en", timeout=20)
        assert r.status_code == 200
        assert r.content.startswith(b"%PDF")
        assert len(r.content) > 1024

    def test_diploma_reflects_title_change(self, admin_session, participation_id):
        # Set unique title and re-fetch
        unique = f"TEST UNIQUE TITLE {int(time.time())}"
        admin_session.put(f"{BASE_URL}/api/admin/settings",
                          json={"diploma_title_pt": unique, "diploma_template_path": ""})
        r1 = requests.get(f"{BASE_URL}/api/diploma/{participation_id}?lang=pt", timeout=20)
        assert r1.status_code == 200
        size1 = len(r1.content)
        admin_session.put(f"{BASE_URL}/api/admin/settings",
                          json={"diploma_title_pt": "X"})
        r2 = requests.get(f"{BASE_URL}/api/diploma/{participation_id}?lang=pt", timeout=20)
        assert r2.status_code == 200
        # PDF bytes differ because title text differs
        assert r1.content != r2.content, "PDF content did not change when title was changed"
        assert size1 > 1024


# ---------------- PARENTAL PDF ATTACHMENT ----------------

def _make_dummy_pdf_bytes() -> bytes:
    return (
        b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj\n"
        b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\n"
        b"xref\n0 4\n0000000000 65535 f \ntrailer<</Size 4/Root 1 0 R>>\n%%EOF"
    )


class TestParentalAttachment:
    def test_upload_two_pdfs_and_set_settings(self, admin_session):
        pdf_bytes = _make_dummy_pdf_bytes()
        files1 = {"file": ("parental_pt.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
        r1 = admin_session.post(f"{BASE_URL}/api/admin/upload", files=files1)
        assert r1.status_code == 200, r1.text
        path_pt = r1.json()["path"]

        files2 = {"file": ("parental_en.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
        r2 = admin_session.post(f"{BASE_URL}/api/admin/upload", files=files2)
        assert r2.status_code == 200, r2.text
        path_en = r2.json()["path"]

        upd = admin_session.put(f"{BASE_URL}/api/admin/settings",
                                json={"parental_auth_pdf_pt": path_pt,
                                      "parental_auth_pdf_en": path_en})
        assert upd.status_code == 200
        s = admin_session.get(f"{BASE_URL}/api/settings").json()
        assert s["parental_auth_pdf_pt"] == path_pt
        assert s["parental_auth_pdf_en"] == path_en

    def test_enrollment_submit_with_pdfs_returns_200_and_code(self, test_quiz):
        # ensure parental settings still set (depends on previous test)
        r = requests.post(f"{BASE_URL}/api/enrollment/submit", json={
            "teacher_name": "TEST Teacher",
            "teacher_email": "TEST_teacher@example.com",  # non-deliverable but valid form
            "school": "TEST School",
            "class_name": "TEST Class",
            "num_students": 2,
            "lang": "pt",
            "extra": {}
        }, timeout=30)
        assert r.status_code == 200, r.text
        j = r.json()
        assert j.get("ok") is True
        assert j.get("code"), "no enrollment code returned"
        assert j.get("credentials_generated") == 2

    def test_reset_parental_settings(self, admin_session):
        upd = admin_session.put(f"{BASE_URL}/api/admin/settings",
                                json={"parental_auth_pdf_pt": "",
                                      "parental_auth_pdf_en": ""})
        assert upd.status_code == 200
        s = admin_session.get(f"{BASE_URL}/api/settings").json()
        assert s["parental_auth_pdf_pt"] == ""
        assert s["parental_auth_pdf_en"] == ""


# ---------------- REGRESSION ----------------

class TestRegressions:
    def test_bulk_requires_email(self, admin_session, test_quiz):
        r = admin_session.post(
            f"{BASE_URL}/api/admin/credentials/bulk",
            params={"quiz_id": test_quiz, "count": 2, "email": ""}
        )
        assert r.status_code == 400

    def test_bulk_with_email_creates_n(self, admin_session, test_quiz):
        r = admin_session.post(
            f"{BASE_URL}/api/admin/credentials/bulk",
            params={"quiz_id": test_quiz, "count": 3,
                    "email": "TEST_bulk@example.com"}
        )
        assert r.status_code == 200, r.text
        out = r.json()
        assert len(out) == 3
        for c in out:
            assert c["email"] == "test_bulk@example.com"

    def test_single_create_requires_email(self, admin_session, test_quiz):
        r = admin_session.post(f"{BASE_URL}/api/admin/credentials",
                                json={"quiz_id": test_quiz, "email": ""})
        assert r.status_code == 400

    def test_credentials_list_has_result_columns(self, admin_session, test_quiz, participation_id):
        r = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{test_quiz}/credentials")
        assert r.status_code == 200
        rows = r.json()
        # The participation_id fixture played; that row must show result fields
        played = [c for c in rows if c.get("result_name") == "TEST Diploma Player"]
        assert played, "no row with played result found"
        c = played[0]
        assert c["result_school"] == "TEST School"
        assert c["result_correct"] == 1
        assert c["result_wrong"] == 1
        assert c["result_time"] == 50.0


# ---------------- FINAL CLEANUP (DB empty) ----------------

def test_zzz_final_cleanup(admin_session):
    # delete all enrollments + their credentials
    enrs = admin_session.get(f"{BASE_URL}/api/admin/enrollments").json()
    for e in enrs:
        admin_session.delete(f"{BASE_URL}/api/admin/enrollments/{e['id']}")
    # delete TEST quizzes
    quizzes = admin_session.get(f"{BASE_URL}/api/admin/quizzes").json()
    for q in quizzes:
        if q.get("name_pt", "").startswith("TEST "):
            admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{q['id']}")
    # reset parental settings
    admin_session.put(f"{BASE_URL}/api/admin/settings",
                       json={"parental_auth_pdf_pt": "",
                             "parental_auth_pdf_en": ""})
    # verify
    enrs2 = admin_session.get(f"{BASE_URL}/api/admin/enrollments").json()
    quizzes2 = admin_session.get(f"{BASE_URL}/api/admin/quizzes").json()
    assert len(enrs2) == 0, f"enrollments not empty: {len(enrs2)}"
    assert len(quizzes2) == 0, f"quizzes not empty: {len(quizzes2)}"
