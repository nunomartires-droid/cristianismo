# Iteration 40: _send_email via asyncio.to_thread still logs to db.email_logs; Stripe 404 -> expired in sync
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
H = uuid.uuid4().hex[:8]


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


# ---------- Fix A: email via to_thread ----------
@pytest.fixture(scope="module")
def enrollment():
    eid = f"TEST_enr40_{H}"
    email = f"test_iter40_{H}@example.com"
    mdb.enrollments.insert_one({
        "id": eid, "teacher_name": "TEST Prof", "teacher_email": email, "class_name": "TEST 4A",
        "quiz_name_pt": "TEST Quiz", "code": f"TEST{H}", "payment_confirmed": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    mdb.credentials.insert_one({"id": f"TEST_cr40_{H}", "enrollment_id": eid, "quiz_id": "TEST_q40",
                                "username": f"test40{H}", "password": "x1y2z3", "student_name": "Aluno"})
    yield {"id": eid, "email": email}
    mdb.enrollments.delete_many({"id": eid})
    mdb.credentials.delete_many({"enrollment_id": eid})
    mdb.email_logs.delete_many({"to": email})


class TestEmailToThread:
    def test_send_before_paid_is_400(self, admin, enrollment):
        r = admin.post(f"{BASE_URL}/api/admin/enrollments/{enrollment['id']}/send-credentials", timeout=20)
        assert r.status_code == 400

    def test_send_credentials_queued_fast_and_logged(self, admin, enrollment):
        mdb.enrollments.update_one({"id": enrollment["id"]}, {"$set": {"payment_confirmed": True}})
        t0 = time.time()
        r = admin.post(f"{BASE_URL}/api/admin/enrollments/{enrollment['id']}/send-credentials", timeout=20)
        dt = time.time() - t0
        print(f"send-credentials latency: {dt*1000:.0f}ms")
        assert r.status_code == 200
        assert r.json() == {"ok": True, "queued": True}
        assert dt < 3.0
        log = None
        for _ in range(30):
            log = mdb.email_logs.find_one({"to": enrollment["email"]}, {"_id": 0})
            if log:
                break
            time.sleep(1)
        assert log is not None, "no email_logs row created after background send"
        print("email_log:", {k: log.get(k) for k in ("ok", "error", "context", "subject")})
        assert log["context"] == "enrollment_credentials"
        assert isinstance(log["ok"], bool)
        if not log["ok"]:
            assert log["error"], "failed send must carry an error message"
        assert log.get("body_html")
        if log["ok"]:
            enr = mdb.enrollments.find_one({"id": enrollment["id"]})
            assert enr.get("credentials_sent") is True

    def test_server_responsive_during_background_send(self, admin, enrollment):
        r = admin.post(f"{BASE_URL}/api/admin/enrollments/{enrollment['id']}/send-credentials", timeout=20)
        assert r.status_code == 200
        lat = []
        for _ in range(5):
            t0 = time.time()
            rr = requests.get(f"{BASE_URL}/api/settings", timeout=20)
            lat.append(time.time() - t0)
            assert rr.status_code == 200
        print("concurrent /api/settings latencies ms:", [int(x * 1000) for x in lat])
        assert max(lat) < 3.0


# ---------- Fix B: Stripe 404 -> expired ----------
@pytest.fixture(scope="module")
def stripe_txs():
    now = datetime.now(timezone.utc).isoformat()
    docs = {
        "missing": {"id": f"TEST_s40m_{H}", "session_id": f"cs_test_FOO_bar123_{H}", "provider": "stripe",
                    "enrollment_id": "TEST_none", "status": "pending", "payment_status": "pending",
                    "created_at": now, "updated_at": "TEST_SENTINEL_M"},
        "nosid": {"id": f"TEST_s40n_{H}", "session_id": None, "provider": "stripe",
                  "enrollment_id": "TEST_none", "status": "pending", "payment_status": "pending",
                  "created_at": now, "updated_at": "TEST_SENTINEL_N"},
        "emptysid": {"id": f"TEST_s40e_{H}", "session_id": "", "provider": "stripe",
                     "enrollment_id": "TEST_none", "status": "pending", "payment_status": "pending",
                     "created_at": now, "updated_at": "TEST_SENTINEL_E"},
    }
    mdb.payment_transactions.insert_many([dict(d) for d in docs.values()])
    yield docs
    mdb.payment_transactions.delete_many({"id": {"$in": [d["id"] for d in docs.values()]}})


class TestStripe404Expire:
    def test_sync_marks_404_session_expired(self, admin, stripe_txs):
        r = admin.post(f"{BASE_URL}/api/admin/payments/sync", timeout=90)
        assert r.status_code == 200
        body = r.json()
        for k in ("confirmed", "stripe", "ifthenpay", "expired"):
            assert k in body
        d = mdb.payment_transactions.find_one({"id": stripe_txs["missing"]["id"]})
        assert d["status"] == "expired"
        assert d["payment_status"] == "expired"
        assert d["updated_at"] != "TEST_SENTINEL_M"

    def test_no_session_id_untouched(self, stripe_txs):
        for k, sent in (("nosid", "TEST_SENTINEL_N"), ("emptysid", "TEST_SENTINEL_E")):
            d = mdb.payment_transactions.find_one({"id": stripe_txs[k]["id"]})
            assert d["status"] == "pending"
            assert d["payment_status"] == "pending"
            assert d["updated_at"] == sent

    def test_second_sync_does_not_repoll(self, admin, stripe_txs):
        before = mdb.payment_transactions.find_one({"id": stripe_txs["missing"]["id"]})["updated_at"]
        time.sleep(1)
        r = admin.post(f"{BASE_URL}/api/admin/payments/sync", timeout=90)
        assert r.status_code == 200
        after = mdb.payment_transactions.find_one({"id": stripe_txs["missing"]["id"]})
        assert after["updated_at"] == before
        assert after["payment_status"] == "expired"

    def test_sync_requires_admin(self):
        r = requests.post(f"{BASE_URL}/api/admin/payments/sync", timeout=20)
        assert r.status_code in (401, 403)
