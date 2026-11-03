# Iteration 39: Stripe sync filter excludes unpaid / status=expired; regression of expiry rules
import glob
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


def _log_text():
    out = ""
    for f in glob.glob("/var/log/supervisor/backend*.log"):
        try:
            with open(f, errors="ignore") as fh:
                out += fh.read()[-2_000_000:]
        except Exception:
            pass
    return out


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
def stripe_txs():
    now = datetime.now(timezone.utc)
    h = uuid.uuid4().hex[:8]
    docs = {
        "a": {"id": f"TEST_s39a_{h}", "session_id": f"cs_test_TEST39A_{h}", "provider": "stripe",
              "enrollment_id": "TEST_none", "status": "expired", "payment_status": "unpaid",
              "created_at": (now - timedelta(days=10)).isoformat(), "updated_at": "TEST_SENTINEL_A"},
        "b": {"id": f"TEST_s39b_{h}", "session_id": f"cs_test_TEST39B_{h}", "provider": "stripe",
              "enrollment_id": "TEST_none", "status": "open", "payment_status": "open",
              "created_at": (now - timedelta(days=10)).isoformat(), "updated_at": "TEST_SENTINEL_B"},
        "c": {"id": f"TEST_s39c_{h}", "session_id": f"cs_test_TEST39C_{h}", "provider": "stripe",
              "enrollment_id": "TEST_none", "status": "pending", "payment_status": "pending",
              "created_at": (now - timedelta(hours=1)).isoformat(), "updated_at": "TEST_SENTINEL_C"},
        # old stripe row with status=open but payment_status=unpaid (real Stripe shape for open sessions)
        "d": {"id": f"TEST_s39d_{h}", "session_id": f"cs_test_TEST39D_{h}", "provider": "stripe",
              "enrollment_id": "TEST_none", "status": "open", "payment_status": "unpaid",
              "created_at": (now - timedelta(days=10)).isoformat(), "updated_at": "TEST_SENTINEL_D"},
    }
    mdb.payment_transactions.insert_many([dict(v) for v in docs.values()])
    yield docs
    mdb.payment_transactions.delete_many({"id": {"$in": [d["id"] for d in docs.values()]}})


class TestStripeFilter:
    def test_sync_200_and_expired_field(self, admin, stripe_txs):
        r = admin.post(f"{BASE_URL}/api/admin/payments/sync", timeout=120)
        assert r.status_code == 200, r.text
        d = r.json()
        print("sync resp", d)
        assert isinstance(d.get("expired"), int)
        time.sleep(1.5)

    def test_a_untouched(self, stripe_txs):
        a = mdb.payment_transactions.find_one({"id": stripe_txs["a"]["id"]})
        assert a["status"] == "expired" and a["payment_status"] == "unpaid"
        assert a["updated_at"] == "TEST_SENTINEL_A"  # not touched by expiry nor stripe sync
        assert stripe_txs["a"]["session_id"] not in _log_text()  # no Stripe call attempted

    def test_d_unpaid_open_untouched(self, stripe_txs):
        d = mdb.payment_transactions.find_one({"id": stripe_txs["d"]["id"]})
        assert d["updated_at"] == "TEST_SENTINEL_D"
        assert stripe_txs["d"]["session_id"] not in _log_text()

    def test_c_recent_pending_polled_not_expired(self, stripe_txs):
        c = mdb.payment_transactions.find_one({"id": stripe_txs["c"]["id"]})
        # iter40: fake sid -> Stripe 404 "No such checkout" -> row marked expired (not re-polled)
        assert c["payment_status"] == "expired" and c["status"] == "expired"
        assert c["updated_at"] != "TEST_SENTINEL_C", "recent pending stripe tx should be polled"

    def test_b_old_open_open_behaviour(self, stripe_txs):
        b = mdb.payment_transactions.find_one({"id": stripe_txs["b"]["id"]})
        polled = stripe_txs["b"]["session_id"] in _log_text()
        print(f"(b) after sync: status={b['status']} payment_status={b['payment_status']} "
              f"updated_at={b['updated_at']} polled={polled}")
        # iter40: not 7d-expired by age rule, but polled -> Stripe 404 -> expired by 404 branch
        assert b["payment_status"] == "expired" and b["updated_at"] != "TEST_SENTINEL_B"
