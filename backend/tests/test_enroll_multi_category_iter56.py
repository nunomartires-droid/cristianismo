# Multi-category enrollment (one payment for all categories) — iteration 56
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
QA, QB = open("/root/tq.txt").read().split()[:2]
CREATED_TX = []


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@natalmatico.pt", "password": "Natal2026!"})
    if r.status_code != 200:
        pytest.skip("admin login failed")
    tok = r.json().get("token") or r.json().get("access_token")
    s.headers.update({"Authorization": f"Bearer {tok}"})
    yield s
    if CREATED_TX:
        s.post(f"{BASE_URL}/api/admin/payments/delete-bulk", json={"ids": CREATED_TX})


def _body(items=None, **kw):
    b = {"teacher_name": "TEST_Prof Multi", "teacher_email": "test_multi@teste.local",
         "school": "TEST_Escola", "lang": "pt", "country": "Portugal"}
    if items is not None:
        b["items"] = items
    b.update(kw)
    return b


@pytest.fixture(scope="module")
def group(admin):
    r = requests.post(f"{BASE_URL}/api/enrollment/submit",
                      json=_body([{"quiz_id": QA, "num_students": 3}, {"quiz_id": QB, "num_students": 2}]))
    assert r.status_code == 200, r.text
    return r.json()


# Config lists all active competition quizzes
def test_config_lists_both_categories():
    r = requests.get(f"{BASE_URL}/api/enrollment/config?lang=pt")
    assert r.status_code == 200
    ids = [q["id"] for q in r.json()["quizzes"]]
    assert QA in ids and QB in ids and r.json()["open"] is True


# Submit validation
def test_all_zero_400():
    r = requests.post(f"{BASE_URL}/api/enrollment/submit",
                      json=_body([{"quiz_id": QA, "num_students": 0}, {"quiz_id": QB, "num_students": 0}]))
    assert r.status_code == 400


def test_invalid_quiz_400():
    r = requests.post(f"{BASE_URL}/api/enrollment/submit", json=_body([{"quiz_id": "nope", "num_students": 2}]))
    assert r.status_code == 400


def test_group_submit_creates_two(admin, group):
    assert group["group_id"] and len(group["enrollments"]) == 2
    enrs = {e["id"]: e for e in admin.get(f"{BASE_URL}/api/admin/enrollments").json()}
    ids = [e["id"] for e in group["enrollments"]]
    assert group["id"] == ids[0]
    counts = {}
    for i in ids:
        e = enrs[i]
        assert e["group_id"] == group["group_id"]
        assert e["credentials_actual_count"] == e["num_students"]
        assert e["class_name"] == "TEST_Escola"
        counts[e["quiz_id"]] = e["num_students"]
    assert counts == {QA: 3, QB: 2}


def test_payment_info_group(group):
    r = requests.get(f"{BASE_URL}/api/enrollment/{group['id']}/payment-info?lang=pt")
    assert r.status_code == 200
    d = r.json()
    assert len(d["items"]) == 2 and d["num_students"] == 5
    assert d["amount"] == round(sum(i["price"] * i["num_students"] for i in d["items"]), 2)
    assert d["amount"] == 2.5
    # secondary id also resolves the whole group
    r2 = requests.get(f"{BASE_URL}/api/enrollment/{group['enrollments'][1]['id']}/payment-info?lang=pt").json()
    assert r2["amount"] == 2.5


def test_stripe_checkout_group_total(admin, group):
    r = requests.post(f"{BASE_URL}/api/payments/enrollment/{group['id']}/checkout",
                      json={"origin_url": BASE_URL, "lang": "pt"})
    if r.status_code != 200:
        pytest.skip(f"stripe checkout unavailable: {r.status_code} {r.text[:200]}")
    txs = admin.get(f"{BASE_URL}/api/admin/payments").json()
    txs = txs.get("items", txs) if isinstance(txs, dict) else txs
    codes = {e["code"] for e in group["enrollments"]}
    mine = [t for t in txs if t.get("provider") == "stripe" and t.get("enrollment_code") == group["code"]
            and t.get("teacher_email") == "test_multi@teste.local"]
    assert mine, "tx not found"
    CREATED_TX.append(mine[0]["id"])
    assert mine[0]["amount"] == 2.5


def test_confirm_payment_marks_group(admin, group):
    r = admin.post(f"{BASE_URL}/api/admin/enrollments/{group['id']}/confirm-payment")
    assert r.status_code == 200
    enrs = {e["id"]: e for e in admin.get(f"{BASE_URL}/api/admin/enrollments").json()}
    for e in group["enrollments"]:
        assert enrs[e["id"]]["payment_confirmed"] is True
    assert requests.get(f"{BASE_URL}/api/enrollment/{group['id']}/payment-info").json()["payment_confirmed"] is True


def test_mark_pending_reverts_group(admin, group):
    if not CREATED_TX:
        pytest.skip("no tx")
    tx = CREATED_TX[0]
    assert admin.post(f"{BASE_URL}/api/admin/payments/{tx}/mark-paid").status_code == 200
    assert admin.post(f"{BASE_URL}/api/admin/payments/{tx}/mark-pending").status_code == 200
    enrs = {e["id"]: e for e in admin.get(f"{BASE_URL}/api/admin/enrollments").json()}
    for e in group["enrollments"]:
        assert enrs[e["id"]]["payment_confirmed"] is False


def test_mark_paid_marks_group(admin, group):
    if not CREATED_TX:
        pytest.skip("no tx")
    tx = CREATED_TX[0]
    assert admin.post(f"{BASE_URL}/api/admin/payments/{tx}/mark-paid").status_code == 200
    enrs = {e["id"]: e for e in admin.get(f"{BASE_URL}/api/admin/enrollments").json()}
    for e in group["enrollments"]:
        assert enrs[e["id"]]["payment_confirmed"] is True
    admin.post(f"{BASE_URL}/api/admin/payments/{tx}/mark-pending")


def test_legacy_body_single(admin):
    r = requests.post(f"{BASE_URL}/api/enrollment/submit", json=_body(None, quiz_id=QA, num_students=4))
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["group_id"] is None and len(d["enrollments"]) == 1
    p = requests.get(f"{BASE_URL}/api/enrollment/{d['id']}/payment-info").json()
    assert p["num_students"] == 4 and p["amount"] == 2.0 and len(p["items"]) == 1


def test_single_item_no_group():
    r = requests.post(f"{BASE_URL}/api/enrollment/submit",
                      json=_body([{"quiz_id": QA, "num_students": 0}, {"quiz_id": QB, "num_students": 1}]))
    assert r.status_code == 200
    d = r.json()
    assert d["group_id"] is None and d["enrollments"][0]["quiz_id"] == QB
