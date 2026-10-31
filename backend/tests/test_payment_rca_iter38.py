# Iteration 38: RCA prevention tests — send-credentials in BackgroundTasks + expire stuck payment txs
import os
import time
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
ADMIN = {"email": "admin@natalmatico.pt", "password": "Natal2026!"}

mdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json=ADMIN, timeout=20)
    if r.status_code != 200:
        pytest.skip("admin login failed")
    tok = r.json().get("token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


@pytest.fixture(scope="module")
def enrollments():
    paid_id, unpaid_id = f"TEST_enr_paid_{uuid.uuid4().hex[:8]}", f"TEST_enr_unpaid_{uuid.uuid4().hex[:8]}"
    base = {"teacher_name": "TEST Prof", "teacher_email": "test_rca38@example.com",
            "class_name": "TEST", "code": "TST", "students": [], "num_students": 0,
            "created_at": datetime.now(timezone.utc).isoformat()}
    mdb.enrollments.insert_many([
        {**base, "id": paid_id, "payment_confirmed": True},
        {**base, "id": unpaid_id, "payment_confirmed": False},
    ])
    yield paid_id, unpaid_id
    mdb.enrollments.delete_many({"id": {"$in": [paid_id, unpaid_id]}})


@pytest.fixture(scope="module")
def txs():
    now = datetime.now(timezone.utc)
    old_id, recent_id, old_init_id = (f"TEST_tx_{k}_{uuid.uuid4().hex[:8]}" for k in ("old", "recent", "oldinit"))
    mdb.payment_transactions.insert_many([
        {"id": old_id, "provider": "multibanco", "enrollment_id": "TEST_none", "status": "pending",
         "payment_status": "pending", "created_at": (now - timedelta(days=10)).isoformat()},
        {"id": recent_id, "provider": "multibanco", "enrollment_id": "TEST_none", "status": "pending",
         "payment_status": "pending", "created_at": (now - timedelta(days=2)).isoformat()},
        {"id": old_init_id, "provider": "stripe", "enrollment_id": "TEST_none", "status": "initiated",
         "payment_status": "initiated", "created_at": (now - timedelta(days=9)).isoformat()},
    ])
    yield old_id, recent_id, old_init_id
    mdb.payment_transactions.delete_many({"id": {"$in": [old_id, recent_id, old_init_id]}})


# send-credentials
class TestSendCredentials:
    def test_paid_returns_queued_fast(self, admin, enrollments):
        t = time.time()
        r = admin.post(f"{BASE_URL}/api/admin/enrollments/{enrollments[0]}/send-credentials", timeout=30)
        dt = time.time() - t
        assert r.status_code == 200, r.text
        assert r.json() == {"ok": True, "queued": True}
        print(f"send-credentials latency {dt:.3f}s")
        assert dt < 2.0

    def test_unpaid_400(self, admin, enrollments):
        r = admin.post(f"{BASE_URL}/api/admin/enrollments/{enrollments[1]}/send-credentials", timeout=20)
        assert r.status_code == 400

    def test_missing_404(self, admin):
        r = admin.post(f"{BASE_URL}/api/admin/enrollments/TEST_nope_{uuid.uuid4().hex}/send-credentials", timeout=20)
        assert r.status_code == 404

    def test_no_auth(self, enrollments):
        r = requests.post(f"{BASE_URL}/api/admin/enrollments/{enrollments[0]}/send-credentials", timeout=20)
        assert r.status_code in (401, 403)


# payments sync + expiry
class TestPaymentsSync:
    def test_no_auth(self):
        r = requests.post(f"{BASE_URL}/api/admin/payments/sync", timeout=20)
        assert r.status_code in (401, 403)

    def test_sync_expires_old_keeps_recent(self, admin, txs):
        old_id, recent_id, old_init_id = txs
        r = admin.post(f"{BASE_URL}/api/admin/payments/sync", timeout=120)
        assert r.status_code == 200, r.text
        d = r.json()
        for k in ("confirmed", "stripe", "ifthenpay", "expired"):
            assert isinstance(d[k], int) and d[k] >= 0, d
        assert d["expired"] >= 2, d
        old = mdb.payment_transactions.find_one({"id": old_id})
        assert old["status"] == "expired" and old["payment_status"] == "expired"
        oi = mdb.payment_transactions.find_one({"id": old_init_id})
        assert oi["status"] == "expired" and oi["payment_status"] == "expired"
        rec = mdb.payment_transactions.find_one({"id": recent_id})
        assert rec["payment_status"] == "pending" and rec["status"] == "pending"

    def test_sync_idempotent(self, admin, txs):
        r = admin.post(f"{BASE_URL}/api/admin/payments/sync", timeout=120)
        assert r.status_code == 200
        assert r.json()["expired"] == 0
