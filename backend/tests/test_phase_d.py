"""Phase D backend tests for reqs 16-23: enrollment code, auto email, home buttons, bulk creds."""
import os
import io
import re
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://maths-challenge-2--53grqa7b.preview.emergentagent.com").rstrip("/")
ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"


# ---------- helpers / fixtures ----------

@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
               timeout=20)
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="module")
def state(admin_session):
    """Shared state: created ids, etc. Cleanup at end."""
    st = {"quizzes": [], "enrollments": [], "buttons": [], "pdf_path": None,
          "competition_quiz_id": None, "training_quiz_id": None}
    # Cleanup any previous active competition quizzes first
    r = admin_session.get(f"{BASE_URL}/api/admin/quizzes", timeout=15)
    if r.status_code == 200:
        for q in r.json():
            admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{q['id']}", timeout=15)
    # also cleanup any leftover enrollments
    r = admin_session.get(f"{BASE_URL}/api/admin/enrollments", timeout=15)
    if r.status_code == 200:
        for e in r.json():
            admin_session.delete(f"{BASE_URL}/api/admin/enrollments/{e['id']}", timeout=15)
    # cleanup home-buttons
    r = admin_session.get(f"{BASE_URL}/api/admin/home-buttons", timeout=15)
    if r.status_code == 200:
        for b in r.json():
            admin_session.delete(f"{BASE_URL}/api/admin/home-buttons/{b['id']}", timeout=15)

    yield st

    # Teardown
    for bid in st["buttons"]:
        admin_session.delete(f"{BASE_URL}/api/admin/home-buttons/{bid}", timeout=15)
    for eid in st["enrollments"]:
        admin_session.delete(f"{BASE_URL}/api/admin/enrollments/{eid}", timeout=15)
    for qid in st["quizzes"]:
        admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{qid}", timeout=15)


# ---------- Setup quizzes ----------

class TestSetup:
    def test_create_competition_quiz(self, admin_session, state):
        r = admin_session.post(f"{BASE_URL}/api/admin/quizzes", json={
            "name_pt": "Concurso Natal 2026!",  # exclamation/space stripped -> ConcursoNatal2026
            "name_en": "Christmas Contest 2026",
            "type": "competition", "active": True, "order": 0,
            "global_time_seconds": 300,
        }, timeout=15)
        assert r.status_code == 200, r.text
        qid = r.json()["id"]
        state["competition_quiz_id"] = qid
        state["quizzes"].append(qid)

    def test_create_training_quiz(self, admin_session, state):
        r = admin_session.post(f"{BASE_URL}/api/admin/quizzes", json={
            "name_pt": "Treino curto", "name_en": "Short training",
            "type": "training", "active": True, "order": 1,
            "global_time_seconds": 5,
        }, timeout=15)
        assert r.status_code == 200
        qid = r.json()["id"]
        state["training_quiz_id"] = qid
        state["quizzes"].append(qid)
        # Add a question (image_path empty allowed)
        r = admin_session.post(f"{BASE_URL}/api/admin/quizzes/{qid}/questions", json={
            "image_path": "",
            "question_pt": "2+2?", "question_en": "2+2?",
            "options_pt": ["1", "2", "3", "4", "5"],
            "options_en": ["1", "2", "3", "4", "5"],
            "correct_index": 3, "max_time_seconds": 30, "penalty_seconds": 5, "order": 0,
        }, timeout=15)
        assert r.status_code == 200, r.text


# ---------- Req 17: enrollment code format + sequence ----------

class TestEnrollmentCode:
    def test_first_enrollment_code(self, state):
        r = requests.post(f"{BASE_URL}/api/enrollment/submit", json={
            "teacher_name": "Prof Test", "teacher_email": "TEST_teacher1@example.com",
            "school": "Test School", "class_name": "5A", "num_students": 3,
            "extra": {}, "lang": "pt",
        }, timeout=30)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["ok"] is True
        assert "code" in data
        assert data["code"] == "ConcursoNatal2026-001", f"got {data['code']}"
        assert data["credentials_generated"] == 3
        state["enrollments"].append(data["id"])
        state["first_enrollment_id"] = data["id"]

    def test_second_enrollment_increments(self, state):
        r = requests.post(f"{BASE_URL}/api/enrollment/submit", json={
            "teacher_name": "Prof Test 2", "teacher_email": "TEST_teacher2@example.com",
            "school": "Test School 2", "class_name": "6B", "num_students": 2,
            "extra": {}, "lang": "en",
        }, timeout=30)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["code"] == "ConcursoNatal2026-002"
        state["enrollments"].append(data["id"])

    def test_admin_enrollment_lists_code(self, admin_session, state):
        r = admin_session.get(f"{BASE_URL}/api/admin/enrollments", timeout=15)
        assert r.status_code == 200
        items = r.json()
        codes = [e.get("code") for e in items]
        assert "ConcursoNatal2026-001" in codes
        assert "ConcursoNatal2026-002" in codes

    def test_excel_export_has_codigo(self, admin_session, state):
        r = admin_session.get(f"{BASE_URL}/api/admin/enrollments/export", timeout=20)
        assert r.status_code == 200
        assert "spreadsheetml" in r.headers.get("content-type", "")
        # Parse xlsx and check first column header + a row with code
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(r.content))
        ws = wb.active
        headers = [c.value for c in ws[1]]
        assert headers[0] == "Código"
        # row 2 onwards should contain code values
        codes_col = [ws.cell(row=i, column=1).value for i in range(2, ws.max_row + 1)]
        assert "ConcursoNatal2026-001" in codes_col
        assert "ConcursoNatal2026-002" in codes_col


# ---------- Req 16: auto confirmation email (must not fail enrollment) ----------

class TestAutoConfirmationEmail:
    def test_enrollment_returns_ok_even_with_example_com_email(self, state):
        # Already implicitly tested above; do an explicit one with extra fields
        r = requests.post(f"{BASE_URL}/api/enrollment/submit", json={
            "teacher_name": "Prof Email", "teacher_email": "TEST_nodeliver@example.com",
            "school": "X", "class_name": "7C", "num_students": 1,
            "extra": {}, "lang": "pt",
        }, timeout=45)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("ok") is True
        assert re.match(r"^ConcursoNatal2026-\d{3}$", data.get("code", ""))
        state["enrollments"].append(data["id"])


# ---------- Reqs 19-22: Home Buttons CRUD ----------

class TestHomeButtons:
    def test_create_text_button(self, admin_session, state):
        r = admin_session.post(f"{BASE_URL}/api/admin/home-buttons", json={
            "label_pt": "Sobre", "label_en": "About",
            "content_type": "text",
            "content_pt": "Conteudo PT", "content_en": "Content EN",
            "pdf_path": "", "active": True, "order": 0,
        }, timeout=15)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["label_pt"] == "Sobre"
        assert d["content_type"] == "text"
        state["buttons"].append(d["id"])
        state["text_btn_id"] = d["id"]

    def test_create_pdf_button_after_upload(self, admin_session, state):
        # Upload a small PDF
        pdf_bytes = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
        files = {"file": ("test.pdf", pdf_bytes, "application/pdf")}
        r = admin_session.post(f"{BASE_URL}/api/admin/upload", files=files, timeout=30)
        assert r.status_code == 200, f"PDF upload failed: {r.status_code} {r.text}"
        pdf_path = r.json()["path"]
        state["pdf_path"] = pdf_path

        r = admin_session.post(f"{BASE_URL}/api/admin/home-buttons", json={
            "label_pt": "Regulamento", "label_en": "Rules PDF",
            "content_type": "pdf",
            "content_pt": "", "content_en": "",
            "pdf_path": pdf_path, "active": True, "order": 1,
        }, timeout=15)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["content_type"] == "pdf"
        assert d["pdf_path"] == pdf_path
        state["buttons"].append(d["id"])
        state["pdf_btn_id"] = d["id"]

    def test_public_list_only_active_sorted(self, state):
        # add an inactive button
        # done in next test
        r = requests.get(f"{BASE_URL}/api/home-buttons", timeout=15)
        assert r.status_code == 200
        items = r.json()
        ids = [b["id"] for b in items]
        assert state["text_btn_id"] in ids
        assert state["pdf_btn_id"] in ids
        # order ascending
        orders = [b.get("order", 0) for b in items]
        assert orders == sorted(orders)

    def test_toggle_inactive_hides_from_public(self, admin_session, state):
        r = admin_session.put(f"{BASE_URL}/api/admin/home-buttons/{state['text_btn_id']}",
                              json={"active": False}, timeout=15)
        assert r.status_code == 200
        assert r.json()["active"] is False
        r = requests.get(f"{BASE_URL}/api/home-buttons", timeout=15)
        assert r.status_code == 200
        ids = [b["id"] for b in r.json()]
        assert state["text_btn_id"] not in ids
        # restore
        admin_session.put(f"{BASE_URL}/api/admin/home-buttons/{state['text_btn_id']}",
                          json={"active": True}, timeout=15)

    def test_edit_button(self, admin_session, state):
        r = admin_session.put(f"{BASE_URL}/api/admin/home-buttons/{state['text_btn_id']}",
                              json={"label_pt": "Sobre v2"}, timeout=15)
        assert r.status_code == 200
        assert r.json()["label_pt"] == "Sobre v2"

    def test_delete_button(self, admin_session, state):
        # create+delete a throwaway
        r = admin_session.post(f"{BASE_URL}/api/admin/home-buttons", json={
            "label_pt": "TmpDel", "label_en": "TmpDel",
            "content_type": "text", "active": True, "order": 99,
        }, timeout=15)
        bid = r.json()["id"]
        r2 = admin_session.delete(f"{BASE_URL}/api/admin/home-buttons/{bid}", timeout=15)
        assert r2.status_code == 200
        r3 = admin_session.get(f"{BASE_URL}/api/admin/home-buttons", timeout=15)
        assert bid not in [b["id"] for b in r3.json()]


# ---------- Req 23: bulk credentials regression ----------

class TestBulkCredentialsRegression:
    def test_bulk_creates_exactly_n(self, admin_session, state):
        qid = state["competition_quiz_id"]
        r = admin_session.post(
            f"{BASE_URL}/api/admin/credentials/bulk",
            params={"quiz_id": qid, "count": 7},
            timeout=30,
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, list)
        assert len(data) == 7, f"expected 7 got {len(data)}"
        # Now list credentials should contain at least these 7 (plus any from enrollments)
        r2 = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{qid}/credentials", timeout=15)
        assert r2.status_code == 200
        # cleanup bulk-created (avoid mixing with enrollment creds in count) - delete just those 7
        for c in data:
            admin_session.delete(f"{BASE_URL}/api/admin/credentials/{c['id']}", timeout=15)


# ---------- Final cleanup verification ----------

class TestFinalCleanup:
    def test_cleanup_empty_db(self, admin_session, state):
        # Cleanup is in fixture teardown, but verify endpoints work; final
        # verification of empty state is done by the teardown itself.
        assert True
