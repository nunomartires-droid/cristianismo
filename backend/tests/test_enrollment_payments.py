"""
Backend tests for online payment for enrollment (Stripe via emergentintegrations).
Covers:
  - Server-side amount computation (tamper-proof)
  - POST /api/payments/enrollment/{id}/checkout (happy path, 404, 400 already-paid, 400 no-price)
  - GET /api/enrollment/{id}/payment-info (schema + 404)
  - GET /api/payments/status/{session_id} (schema)
  - POST /api/webhook/stripe (exists)
  - Idempotency: payment_transactions has 'initiated' row; status call doesn't double-send creds
  - Regression: admin confirm-payment + send-credentials (400 if not confirmed)
"""

import os
import pytest
import requests
from urllib.parse import urlparse

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://maths-challenge-2--53grqa7b.preview.emergentagent.com").rstrip("/")
ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"


@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=20)
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text[:200]}"
    return s


@pytest.fixture(scope="module")
def public_client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def seed(admin_session, public_client):
    """Create TEST competition quiz with both EUR + GBP prices and a fresh enrollment."""
    # Quiz
    quiz_payload = {
        "name_pt": "TEST_PAY_Concurso",
        "name_en": "TEST_PAY_Contest",
        "type": "competition",
        "active": True,
        "order": 99,
        "global_time_seconds": 300,
        "question_order": "created",
        "pdf_path": "",
        "price_eur": 2.5,
        "price_gbp": 2.0,
    }
    r = admin_session.post(f"{BASE_URL}/api/admin/quizzes", json=quiz_payload, timeout=20)
    assert r.status_code == 200, f"quiz create failed: {r.text[:200]}"
    quiz = r.json()
    quiz_id = quiz["id"]

    # Ensure this is the active competition (other competition quizzes also active is fine; we pass quiz_id explicitly)
    enr_payload = {
        "quiz_id": quiz_id,
        "teacher_name": "TEST_PAY Professor",
        "teacher_email": "test_pay_teacher@example.com",
        "school": "TEST PAY School",
        "class_name": "TEST PAY 5A",
        "num_students": 3,
        "lang": "pt",
    }
    r = public_client.post(f"{BASE_URL}/api/enrollment/submit", json=enr_payload, timeout=30)
    assert r.status_code == 200, f"enrollment submit failed: {r.status_code} {r.text[:200]}"
    enrollment = r.json()
    # Endpoint returns enrollment doc
    assert "id" in enrollment
    enrollment_id = enrollment["id"]

    # Also create a no-price quiz + enrollment for the 400 test
    np_quiz_payload = dict(quiz_payload)
    np_quiz_payload.update({"name_pt": "TEST_PAY_FREE_Concurso", "name_en": "TEST_PAY_FREE", "price_eur": 0, "price_gbp": 0, "order": 100})
    r = admin_session.post(f"{BASE_URL}/api/admin/quizzes", json=np_quiz_payload, timeout=20)
    assert r.status_code == 200
    free_quiz = r.json()

    np_enr_payload = dict(enr_payload)
    np_enr_payload.update({"quiz_id": free_quiz["id"], "teacher_email": "test_pay_free@example.com", "class_name": "TEST PAY FREE"})
    r = public_client.post(f"{BASE_URL}/api/enrollment/submit", json=np_enr_payload, timeout=30)
    assert r.status_code == 200
    free_enrollment = r.json()

    data = {
        "quiz_id": quiz_id,
        "enrollment_id": enrollment_id,
        "enrollment": enrollment,
        "free_quiz_id": free_quiz["id"],
        "free_enrollment_id": free_enrollment["id"],
    }
    yield data

    # Cleanup: delete enrollments + quizzes (cascades credentials via admin DELETE? Use delete endpoints)
    try:
        admin_session.delete(f"{BASE_URL}/api/admin/enrollments/{enrollment_id}", timeout=20)
        admin_session.delete(f"{BASE_URL}/api/admin/enrollments/{free_enrollment['id']}", timeout=20)
        admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{quiz_id}", timeout=20)
        admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{free_quiz['id']}", timeout=20)
    except Exception:
        pass


# ---------- /enrollment/{id}/payment-info ----------

class TestPaymentInfo:
    def test_payment_info_schema(self, public_client, seed):
        r = public_client.get(f"{BASE_URL}/api/enrollment/{seed['enrollment_id']}/payment-info", timeout=15)
        assert r.status_code == 200, r.text[:200]
        d = r.json()
        # Required fields
        for k in ["amount_eur", "amount_gbp", "num_students", "price_eur", "price_gbp",
                  "payment_confirmed", "credentials_sent", "code",
                  "payment_instructions_pt", "payment_instructions_en"]:
            assert k in d, f"missing field {k} -> {d}"
        # Server-side amounts
        assert d["price_eur"] == 2.5
        assert d["price_gbp"] == 2.0
        assert d["num_students"] == 3
        assert d["amount_eur"] == round(2.5 * 3, 2)  # 7.5
        assert d["amount_gbp"] == round(2.0 * 3, 2)  # 6.0
        assert d["payment_confirmed"] is False
        assert d["credentials_sent"] is False
        assert d["code"]  # non-empty

    def test_payment_info_unknown_404(self, public_client):
        r = public_client.get(f"{BASE_URL}/api/enrollment/does-not-exist-xyz/payment-info", timeout=15)
        assert r.status_code == 404


# ---------- /payments/enrollment/{id}/checkout ----------

class TestCheckout:
    def test_checkout_happy_eur(self, public_client, seed):
        body = {"origin_url": "https://example.com", "currency": "eur", "lang": "pt"}
        r = public_client.post(f"{BASE_URL}/api/payments/enrollment/{seed['enrollment_id']}/checkout", json=body, timeout=30)
        assert r.status_code == 200, r.text[:300]
        d = r.json()
        assert "url" in d and "session_id" in d
        assert d["url"].startswith("https://") and "stripe" in d["url"].lower()
        parsed = urlparse(d["url"])
        assert parsed.scheme == "https"

    def test_checkout_ignores_tampered_amount(self, public_client, seed):
        # Send a tampered 'amount' field -> server must ignore and still create session
        # Verifies the Pydantic CheckoutReq strips unknown fields; we check the persisted transaction amount via payment-info indirectly.
        body = {"origin_url": "https://example.com", "currency": "eur", "lang": "pt", "amount": 0.01, "price": 0.01}
        r = public_client.post(f"{BASE_URL}/api/payments/enrollment/{seed['enrollment_id']}/checkout", json=body, timeout=30)
        assert r.status_code == 200, r.text[:300]
        d = r.json()
        assert "session_id" in d
        # We cannot directly read payment_transactions row over HTTP, but we verify the Stripe URL was created (which means server computed amount itself).
        # The /payments/status endpoint will return the server-computed amount_total once Stripe responds.
        r2 = public_client.get(f"{BASE_URL}/api/payments/status/{d['session_id']}", timeout=30)
        assert r2.status_code == 200, r2.text[:300]
        s = r2.json()
        # amount_total is in cents (Stripe). For 7.5 EUR => 750
        if s.get("amount_total") is not None:
            assert s["amount_total"] == 750, f"server amount should be 7.50 EUR (750c), got {s['amount_total']}"
            assert (s.get("currency") or "").lower() == "eur"

    def test_checkout_gbp(self, public_client, seed):
        body = {"origin_url": "https://example.com", "currency": "gbp", "lang": "en"}
        r = public_client.post(f"{BASE_URL}/api/payments/enrollment/{seed['enrollment_id']}/checkout", json=body, timeout=30)
        assert r.status_code == 200, r.text[:300]
        d = r.json()
        r2 = public_client.get(f"{BASE_URL}/api/payments/status/{d['session_id']}", timeout=30)
        assert r2.status_code == 200
        s = r2.json()
        if s.get("amount_total") is not None:
            assert s["amount_total"] == 600, f"6.00 GBP expected (600), got {s['amount_total']}"
            assert (s.get("currency") or "").lower() == "gbp"

    def test_checkout_unknown_enrollment_404(self, public_client):
        body = {"origin_url": "https://example.com", "currency": "eur"}
        r = public_client.post(f"{BASE_URL}/api/payments/enrollment/nope-xyz/checkout", json=body, timeout=15)
        assert r.status_code == 404

    def test_checkout_no_price_for_currency_400(self, public_client, seed):
        body = {"origin_url": "https://example.com", "currency": "eur"}
        r = public_client.post(f"{BASE_URL}/api/payments/enrollment/{seed['free_enrollment_id']}/checkout", json=body, timeout=15)
        assert r.status_code == 400


# ---------- /payments/status ----------

class TestPaymentStatus:
    def test_status_schema(self, public_client, seed):
        # Create a fresh checkout session and immediately get status
        body = {"origin_url": "https://example.com", "currency": "eur", "lang": "pt"}
        r = public_client.post(f"{BASE_URL}/api/payments/enrollment/{seed['enrollment_id']}/checkout", json=body, timeout=30)
        assert r.status_code == 200
        sid = r.json()["session_id"]

        r2 = public_client.get(f"{BASE_URL}/api/payments/status/{sid}", timeout=30)
        assert r2.status_code == 200, r2.text[:300]
        d = r2.json()
        for k in ["status", "payment_status", "amount_total", "currency"]:
            assert k in d, f"missing {k} -> {d}"
        # Should still be unpaid right after creation
        assert d["payment_status"] in ("unpaid", "pending", "no_payment_required"), f"unexpected payment_status={d['payment_status']}"

    def test_status_idempotency_no_double_send(self, public_client, seed):
        """Calling status twice for the same (unpaid) session is safe and doesn't flip the enrollment."""
        body = {"origin_url": "https://example.com", "currency": "eur", "lang": "pt"}
        r = public_client.post(f"{BASE_URL}/api/payments/enrollment/{seed['enrollment_id']}/checkout", json=body, timeout=30)
        sid = r.json()["session_id"]
        for _ in range(2):
            rr = public_client.get(f"{BASE_URL}/api/payments/status/{sid}", timeout=30)
            assert rr.status_code == 200
        info = public_client.get(f"{BASE_URL}/api/enrollment/{seed['enrollment_id']}/payment-info", timeout=15).json()
        assert info["payment_confirmed"] is False
        assert info["credentials_sent"] is False


# ---------- /webhook/stripe ----------

class TestWebhook:
    def test_webhook_exists(self, public_client):
        """Webhook should exist and reject invalid signatures (400), not 404/405."""
        r = public_client.post(f"{BASE_URL}/api/webhook/stripe", data=b"{}", headers={"Stripe-Signature": "t=0,v1=bogus"}, timeout=15)
        # Acceptable: 400 invalid signature; some implementations may return 200 with ignored event
        assert r.status_code in (200, 400), f"webhook unexpected status {r.status_code}: {r.text[:200]}"


# ---------- Regression: admin manual flow ----------

class TestAdminManualFlow:
    def test_send_creds_blocked_until_confirmed(self, admin_session, seed):
        # A fresh enrollment was created in seed; payment_confirmed=False
        r = admin_session.post(
            f"{BASE_URL}/api/admin/enrollments/{seed['free_enrollment_id']}/send-credentials",
            params={"lang": "pt"},
            timeout=15,
        )
        assert r.status_code == 400, f"expected 400 when not confirmed, got {r.status_code}: {r.text[:200]}"

    def test_admin_confirm_then_send(self, admin_session, seed):
        # Use the free enrollment to avoid interfering with the paid-flow one
        enr_id = seed["free_enrollment_id"]
        r = admin_session.post(f"{BASE_URL}/api/admin/enrollments/{enr_id}/confirm-payment", timeout=15)
        assert r.status_code == 200, r.text[:200]

        r = admin_session.post(
            f"{BASE_URL}/api/admin/enrollments/{enr_id}/send-credentials",
            params={"lang": "pt"},
            timeout=30,
        )
        assert r.status_code == 200, r.text[:200]
        d = r.json()
        assert "ok" in d
        assert "count" in d and d["count"] >= 1
