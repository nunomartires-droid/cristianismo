"""Iteration 33: Admin Forms tab + Enrollment form flow (no inline payment)."""
import os
import time
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
API = f"{BASE_URL}/api"
ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"


@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200, r.text
    return s


# ---- Public enrollment config
def test_public_enrollment_config_pt():
    r = requests.get(f"{API}/enrollment/config?lang=pt")
    assert r.status_code == 200
    d = r.json()
    assert "title" in d and "subtitle" in d and "success_message" in d
    assert "extra_fields" in d
    assert "quizzes" in d and len(d["quizzes"]) >= 1
    assert d["open"] is True


def test_public_enrollment_config_en():
    r = requests.get(f"{API}/enrollment/config?lang=en")
    assert r.status_code == 200
    d = r.json()
    # default EN title
    assert d["title"]  # non-empty


def test_public_enrollment_config_br():
    r = requests.get(f"{API}/enrollment/config?lang=br")
    assert r.status_code == 200
    assert r.json()["title"]


# ---- Admin forms endpoints
def test_admin_get_form_enrollment(admin_session):
    r = admin_session.get(f"{API}/admin/forms/enrollment")
    assert r.status_code == 200
    d = r.json()
    for k in ["title_pt", "title_en", "title_br", "subtitle_pt", "success_pt", "fields"]:
        assert k in d


def test_admin_update_form_and_persist(admin_session):
    # GET current
    r = admin_session.get(f"{API}/admin/forms/enrollment")
    cur = r.json()
    original_title_pt = cur.get("title_pt", "")
    # Update
    body = {
        "title_pt": "TEST_Título Inscrição",
        "title_en": "TEST_Enroll Title",
        "title_br": "TEST_Título BR",
        "subtitle_pt": "TEST_Subtítulo PT",
        "subtitle_en": "TEST_Subtitle EN",
        "subtitle_br": "TEST_Subtítulo BR",
        "success_pt": "TEST_Sucesso PT",
        "success_en": "TEST_Success EN",
        "success_br": "TEST_Sucesso BR",
        "fields": cur.get("fields", []),
    }
    r = admin_session.put(f"{API}/admin/forms/enrollment", json=body)
    assert r.status_code == 200, r.text
    # Verify persist via GET admin
    r = admin_session.get(f"{API}/admin/forms/enrollment")
    d = r.json()
    assert d["title_pt"] == "TEST_Título Inscrição"
    assert d["title_en"] == "TEST_Enroll Title"
    # Verify persist via public config (localised)
    r = requests.get(f"{API}/enrollment/config?lang=pt")
    assert r.json()["title"] == "TEST_Título Inscrição"
    r = requests.get(f"{API}/enrollment/config?lang=en")
    assert r.json()["title"] == "TEST_Enroll Title"
    r = requests.get(f"{API}/enrollment/config?lang=br")
    assert r.json()["title"] == "TEST_Título BR"
    # Restore
    body["title_pt"] = original_title_pt or "Inscrever a Minha Turma"
    body["title_en"] = "Enroll My Class"
    body["title_br"] = "Inscrever a Minha Turma"
    body["subtitle_pt"] = "Este formulário apenas deve ser preenchido por professores."
    body["subtitle_en"] = "This registration form must be completed by a teacher."
    body["subtitle_br"] = "Este formulário apenas deve ser preenchido por professores."
    body["success_pt"] = "Inscrição enviada! Verifique a sua caixa de correio."
    body["success_en"] = "Enrollment sent! Please check your inbox."
    body["success_br"] = "Inscrição enviada! Verifique a sua caixa de correio."
    admin_session.put(f"{API}/admin/forms/enrollment", json=body)


def test_admin_add_reorder_remove_field(admin_session):
    r = admin_session.get(f"{API}/admin/forms/enrollment")
    cur = r.json()
    base_fields = [f for f in cur.get("fields", []) if not f.get("key", "").startswith("test_")]
    # add 2 fields
    fields = base_fields + [
        {"key": "test_morada", "label_pt": "Morada", "label_en": "Address", "label_br": "Endereço", "type": "text", "required": False},
        {"key": "test_nif", "label_pt": "NIF", "label_en": "Tax ID", "label_br": "CPF", "type": "text", "required": False},
    ]
    body = {**{k: cur.get(k, "") for k in [
        "title_pt","title_en","title_br","subtitle_pt","subtitle_en","subtitle_br",
        "success_pt","success_en","success_br"]}, "fields": fields}
    r = admin_session.put(f"{API}/admin/forms/enrollment", json=body)
    assert r.status_code == 200
    d = r.json()
    keys = [f["key"] for f in d["fields"]]
    assert "test_morada" in keys and "test_nif" in keys
    # Public should expose them
    r = requests.get(f"{API}/enrollment/config?lang=pt")
    pub_keys = [f["key"] for f in r.json()["extra_fields"]]
    assert "test_morada" in pub_keys
    # Reorder (swap)
    idx_a = keys.index("test_morada"); idx_b = keys.index("test_nif")
    d["fields"][idx_a], d["fields"][idx_b] = d["fields"][idx_b], d["fields"][idx_a]
    body["fields"] = d["fields"]
    r = admin_session.put(f"{API}/admin/forms/enrollment", json=body)
    assert r.status_code == 200
    # Remove test fields
    body["fields"] = base_fields
    r = admin_session.put(f"{API}/admin/forms/enrollment", json=body)
    assert r.status_code == 200
    keys2 = [f["key"] for f in r.json()["fields"]]
    assert "test_morada" not in keys2 and "test_nif" not in keys2


# ---- Submit flow returns no payment info, just ok + id + code
_created_enrollment_id = None


def test_enrollment_submit_no_payment(admin_session):
    global _created_enrollment_id
    cfg = requests.get(f"{API}/enrollment/config?lang=pt").json()
    quiz_id = cfg["quizzes"][0]["id"]
    payload = {
        "quiz_id": quiz_id,
        "teacher_name": "TEST Professor",
        "teacher_email": "test_iter33@example.com",
        "school": "TEST Escola",
        "class_name": "TEST_5A",
        "country": "Portugal",
        "num_students": 3,
        "extra": {},
        "lang": "pt",
    }
    r = requests.post(f"{API}/enrollment/submit", json=payload)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d.get("ok") is True
    assert "id" in d and "code" in d
    _created_enrollment_id = d["id"]
    # Response must NOT include payment/checkout url
    assert "checkout_url" not in d and "payment_url" not in d


def test_admin_enrollments_lists_and_cleanup(admin_session):
    r = admin_session.get(f"{API}/admin/enrollments")
    assert r.status_code == 200
    items = r.json()
    ids = [e["id"] for e in items]
    assert _created_enrollment_id in ids
    found = next(e for e in items if e["id"] == _created_enrollment_id)
    assert found["payment_confirmed"] is False  # pending
    # Cleanup
    r = admin_session.delete(f"{API}/admin/enrollments/{_created_enrollment_id}")
    assert r.status_code == 200
