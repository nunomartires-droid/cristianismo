"""Phase C: Class Enrollment tests"""
import os
import io
import pytest
import requests
from openpyxl import load_workbook

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
if not BASE_URL:
    # Read from frontend env
    with open('/app/frontend/.env') as f:
        for line in f:
            if line.startswith('REACT_APP_BACKEND_URL='):
                BASE_URL = line.split('=', 1)[1].strip().rstrip('/')
                break

ADMIN_EMAIL = 'admin@natalmatico.pt'
ADMIN_PASSWORD = 'Natal2026!'


@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200, f"Admin login failed: {r.status_code} {r.text}"
    token = r.json().get("token")
    s.headers.update({"Authorization": f"Bearer {token}"})
    return s


@pytest.fixture(scope="module")
def active_quiz(admin_session):
    """Create an active competition quiz"""
    r = admin_session.post(f"{BASE_URL}/api/admin/quizzes", json={
        "name_pt": "TEST_FaseC Concurso PT",
        "name_en": "TEST_FaseC Contest EN",
        "type": "competition",
        "active": True,
        "order": 1,
        "global_time_seconds": 300,
    })
    assert r.status_code == 200, r.text
    quiz = r.json()
    yield quiz
    # Cleanup
    admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{quiz['id']}")


@pytest.fixture(scope="module", autouse=True)
def cleanup_after_all(admin_session):
    yield
    # Reset enrollment config and delete any TEST_ quizzes / leftover enrollments
    admin_session.put(f"{BASE_URL}/api/admin/enrollment/config", json={"extra_fields": []})
    enrs = admin_session.get(f"{BASE_URL}/api/admin/enrollments").json()
    for e in enrs:
        admin_session.delete(f"{BASE_URL}/api/admin/enrollments/{e['id']}")
    quizzes = admin_session.get(f"{BASE_URL}/api/admin/quizzes").json()
    for q in quizzes:
        if q.get('name_pt', '').startswith('TEST_'):
            admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{q['id']}")


# 1) ENROLLMENT CONFIG public
class TestEnrollmentConfigPublic:
    def test_closed_when_no_active_competition(self, admin_session):
        # Ensure no active competition exists
        quizzes = admin_session.get(f"{BASE_URL}/api/admin/quizzes").json()
        for q in quizzes:
            if q.get('type') == 'competition' and q.get('active'):
                admin_session.put(f"{BASE_URL}/api/admin/quizzes/{q['id']}", json={"active": False})
        r = requests.get(f"{BASE_URL}/api/enrollment/config")
        assert r.status_code == 200
        data = r.json()
        assert data["open"] is False
        # restore
        for q in quizzes:
            if q.get('type') == 'competition' and q.get('active'):
                admin_session.put(f"{BASE_URL}/api/admin/quizzes/{q['id']}", json={"active": True})

    def test_open_when_active_competition(self, active_quiz):
        r = requests.get(f"{BASE_URL}/api/enrollment/config")
        assert r.status_code == 200
        data = r.json()
        assert data["open"] is True
        assert "quiz_name_pt" in data
        assert "quiz_name_en" in data
        assert "extra_fields" in data
        assert isinstance(data["extra_fields"], list)


# 2) ADMIN FORM CONFIG
class TestAdminEnrollmentConfig:
    def test_put_and_get_extra_fields(self, admin_session, active_quiz):
        fields = [
            {"key": "morada", "label_pt": "Morada", "label_en": "Address", "type": "text", "required": False},
            {"key": "telefone", "label_pt": "Telefone", "label_en": "Phone", "type": "text", "required": True},
        ]
        r = admin_session.put(f"{BASE_URL}/api/admin/enrollment/config", json={"extra_fields": fields})
        assert r.status_code == 200
        assert len(r.json()["extra_fields"]) == 2

        r = admin_session.get(f"{BASE_URL}/api/admin/enrollment/config")
        assert r.status_code == 200
        got = r.json()["extra_fields"]
        keys = sorted([f["key"] for f in got])
        assert keys == ["morada", "telefone"]

        # Public config reflects them
        r = requests.get(f"{BASE_URL}/api/enrollment/config")
        pub_keys = sorted([f["key"] for f in r.json()["extra_fields"]])
        assert pub_keys == ["morada", "telefone"]

        # Cleanup
        admin_session.put(f"{BASE_URL}/api/admin/enrollment/config", json={"extra_fields": []})


# 3) ENROLLMENT SUBMIT
class TestEnrollmentSubmit:
    def test_submit_generates_n_credentials(self, admin_session, active_quiz):
        N = 5
        payload = {
            "teacher_name": "TEST_Prof Joao",
            "teacher_email": "TEST_teacher@example.com",
            "school": "TEST_Escola X",
            "class_name": "TEST_5A",
            "num_students": N,
            "extra": {"morada": "Rua Teste"}
        }
        r = requests.post(f"{BASE_URL}/api/enrollment/submit", json=payload)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["ok"] is True
        assert data["credentials_generated"] == N
        eid = data["id"]

        # Verify enrollment listed with payment_confirmed=false, credentials_sent=false
        r = admin_session.get(f"{BASE_URL}/api/admin/enrollments")
        assert r.status_code == 200
        enrs = r.json()
        found = [e for e in enrs if e["id"] == eid]
        assert len(found) == 1
        assert found[0]["payment_confirmed"] is False
        assert found[0]["credentials_sent"] is False
        assert found[0]["num_students"] == N

        # Verify N credentials exist tagged to quiz
        r = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{active_quiz['id']}/credentials")
        assert r.status_code == 200
        creds = r.json()
        ours = [c for c in creds if c.get("enrollment_id") == eid]
        assert len(ours) == N
        for c in ours:
            assert len(c["username"]) == 8 and c["username"].isdigit()
            assert len(c["password"]) == 4 and c["password"].isdigit()

        # Cleanup
        admin_session.delete(f"{BASE_URL}/api/admin/enrollments/{eid}")

    def test_submit_fails_when_no_active_quiz(self, admin_session):
        # Deactivate
        quizzes = admin_session.get(f"{BASE_URL}/api/admin/quizzes").json()
        toggled = []
        for q in quizzes:
            if q.get('type') == 'competition' and q.get('active'):
                admin_session.put(f"{BASE_URL}/api/admin/quizzes/{q['id']}", json={"active": False})
                toggled.append(q['id'])
        try:
            r = requests.post(f"{BASE_URL}/api/enrollment/submit", json={
                "teacher_name": "X", "teacher_email": "x@example.com",
                "school": "S", "class_name": "C", "num_students": 2
            })
            assert r.status_code == 400
        finally:
            for qid in toggled:
                admin_session.put(f"{BASE_URL}/api/admin/quizzes/{qid}", json={"active": True})


# 4) PAYMENT GATING
class TestPaymentGating:
    def test_full_flow(self, admin_session, active_quiz):
        N = 3
        r = requests.post(f"{BASE_URL}/api/enrollment/submit", json={
            "teacher_name": "TEST_Maria", "teacher_email": "TEST_gating@example.com",
            "school": "TEST_S", "class_name": "TEST_C2", "num_students": N
        })
        assert r.status_code == 200
        eid = r.json()["id"]

        # send-credentials BEFORE confirm-payment -> 400
        r = admin_session.post(f"{BASE_URL}/api/admin/enrollments/{eid}/send-credentials")
        assert r.status_code == 400

        # confirm-payment
        r = admin_session.post(f"{BASE_URL}/api/admin/enrollments/{eid}/confirm-payment")
        assert r.status_code == 200
        assert r.json()["ok"] is True

        # Verify state updated
        enrs = admin_session.get(f"{BASE_URL}/api/admin/enrollments").json()
        found = [e for e in enrs if e["id"] == eid][0]
        assert found["payment_confirmed"] is True

        # send-credentials AFTER confirm
        r = admin_session.post(f"{BASE_URL}/api/admin/enrollments/{eid}/send-credentials")
        assert r.status_code == 200, r.text
        data = r.json()
        assert "ok" in data
        assert "count" in data
        assert data["count"] == N

        # Cleanup
        admin_session.delete(f"{BASE_URL}/api/admin/enrollments/{eid}")


# 5) EXCEL EXPORT
class TestExcelExport:
    def test_export_xlsx(self, admin_session, active_quiz):
        # Create one enrollment
        r = requests.post(f"{BASE_URL}/api/enrollment/submit", json={
            "teacher_name": "TEST_ExportProf", "teacher_email": "TEST_export@example.com",
            "school": "TEST_ExportS", "class_name": "TEST_E1", "num_students": 2
        })
        assert r.status_code == 200
        eid = r.json()["id"]

        r = admin_session.get(f"{BASE_URL}/api/admin/enrollments/export")
        assert r.status_code == 200
        ct = r.headers.get("content-type", "")
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in ct

        wb = load_workbook(io.BytesIO(r.content))
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        assert len(rows) >= 2
        headers = list(rows[0])
        expected = ["Data", "Professor", "Email", "Escola", "Turma", "Nº Alunos", "Concurso", "Pagamento", "Envio"]
        assert headers == expected
        # Find our row
        data_rows = [r for r in rows[1:] if r and "TEST_ExportProf" in str(r[1])]
        assert len(data_rows) >= 1

        admin_session.delete(f"{BASE_URL}/api/admin/enrollments/{eid}")


# 6) DELETE removes credentials
class TestDeleteEnrollment:
    def test_delete_removes_creds(self, admin_session, active_quiz):
        r = requests.post(f"{BASE_URL}/api/enrollment/submit", json={
            "teacher_name": "TEST_Del", "teacher_email": "TEST_del@example.com",
            "school": "TEST_DS", "class_name": "TEST_DC", "num_students": 4
        })
        assert r.status_code == 200
        eid = r.json()["id"]

        creds = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{active_quiz['id']}/credentials").json()
        before = [c for c in creds if c.get("enrollment_id") == eid]
        assert len(before) == 4

        r = admin_session.delete(f"{BASE_URL}/api/admin/enrollments/{eid}")
        assert r.status_code == 200

        creds = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{active_quiz['id']}/credentials").json()
        after = [c for c in creds if c.get("enrollment_id") == eid]
        assert len(after) == 0

        enrs = admin_session.get(f"{BASE_URL}/api/admin/enrollments").json()
        assert not any(e["id"] == eid for e in enrs)
