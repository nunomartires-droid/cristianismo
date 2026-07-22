"""Backend tests for per-language enrollment pricing/currency + payment info + Stripe checkout currency.
Covers the new Admin Payments configuration feature (PT-EU / PT-BR / EN)."""
import os
import pytest
import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"

ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"


# --- Fixtures ------------------------------------------------------------
@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200, r.text
    return s


@pytest.fixture(scope="module")
def admin_saved_config(admin_session):
    """Persist a known-good per-language config through Admin PUT /admin/settings_x."""
    cfg = {
        "enrollment_price_pt": 0.75,
        "enrollment_price_br": 3.00,
        "enrollment_price_en": 0.55,
        "enrollment_currency_pt": "eur",
        "enrollment_currency_br": "brl",
        "enrollment_currency_en": "gbp",
        "payment_instructions_pt": "TEST_PT_INSTR EUR IBAN PT50...",
        "payment_instructions_br": "TEST_BR_INSTR PIX chave test@br",
        "payment_instructions_en": "TEST_EN_INSTR GBP IBAN GB...",
    }
    r = admin_session.put(f"{API}/admin/settings_x", json=cfg)
    assert r.status_code == 200, r.text
    return cfg


# --- Tests: /enrollment/config?lang= -------------------------------------
class TestEnrollmentConfigPerLang:
    def test_config_pt_eur(self, admin_saved_config):
        r = requests.get(f"{API}/enrollment/config", params={"lang": "pt"})
        assert r.status_code == 200
        data = r.json()
        assert data.get("open") is True
        assert len(data["quizzes"]) > 0
        q = data["quizzes"][0]
        assert q["currency"] == "eur"
        assert q["currency_symbol"] == "€"
        # PT price is either configured global (0.75) or a per-quiz price_eur (if >0)
        assert q["price"] > 0

    def test_config_br_brl(self, admin_saved_config):
        r = requests.get(f"{API}/enrollment/config", params={"lang": "br"})
        assert r.status_code == 200
        data = r.json()
        q = data["quizzes"][0]
        assert q["currency"] == "brl"
        assert q["currency_symbol"] == "R$"
        # BR global has no per-quiz override (only price_eur/gbp exist), so must equal configured 3.00
        assert q["price"] == 3.00

    def test_config_en_gbp(self, admin_saved_config):
        r = requests.get(f"{API}/enrollment/config", params={"lang": "en"})
        assert r.status_code == 200
        data = r.json()
        q = data["quizzes"][0]
        assert q["currency"] == "gbp"
        assert q["currency_symbol"] == "£"
        assert q["price"] > 0


# --- Enrollment + payment-info per language ------------------------------
@pytest.fixture(scope="module")
def created_enrollment(admin_saved_config):
    """Create a fresh enrollment via the public POST /enrollment/submit endpoint."""
    cfg = requests.get(f"{API}/enrollment/config", params={"lang": "pt"}).json()
    assert cfg["quizzes"], "No active competition quiz"
    quiz_id = cfg["quizzes"][0]["id"]
    body = {
        "quiz_id": quiz_id,
        "teacher_name": "TEST_Teacher_PerLang",
        "teacher_email": "test_perlang@example.com",
        "school": "TEST_School",
        "class_name": "TEST_Class_PerLang",
        "num_students": 4,
        "country": "Portugal",
        "lang": "pt",
    }
    r = requests.post(f"{API}/enrollment/submit", json=body)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d.get("ok") is True
    return {"id": d["id"], "num_students": body["num_students"], "quiz_id": quiz_id}


class TestPaymentInfoPerLang:
    def test_payment_info_pt(self, created_enrollment, admin_saved_config):
        r = requests.get(f"{API}/enrollment/{created_enrollment['id']}/payment-info", params={"lang": "pt"})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["currency"] == "eur"
        assert d["currency_symbol"] == "€"
        assert d["num_students"] == created_enrollment["num_students"]
        assert d["amount"] == round(d["price"] * d["num_students"], 2)
        assert "TEST_PT_INSTR" in d["payment_instructions"]

    def test_payment_info_br(self, created_enrollment, admin_saved_config):
        r = requests.get(f"{API}/enrollment/{created_enrollment['id']}/payment-info", params={"lang": "br"})
        assert r.status_code == 200
        d = r.json()
        assert d["currency"] == "brl"
        assert d["currency_symbol"] == "R$"
        assert d["price"] == 3.00
        assert d["amount"] == round(3.00 * d["num_students"], 2)
        assert "TEST_BR_INSTR" in d["payment_instructions"]

    def test_payment_info_en(self, created_enrollment, admin_saved_config):
        r = requests.get(f"{API}/enrollment/{created_enrollment['id']}/payment-info", params={"lang": "en"})
        assert r.status_code == 200
        d = r.json()
        assert d["currency"] == "gbp"
        assert d["currency_symbol"] == "£"
        assert "TEST_EN_INSTR" in d["payment_instructions"]


# --- Stripe checkout currency per language -------------------------------
class TestStripeCheckoutCurrency:
    def test_checkout_pt_eur(self, created_enrollment, admin_saved_config):
        r = requests.post(
            f"{API}/payments/enrollment/{created_enrollment['id']}/checkout",
            json={"origin_url": BASE_URL, "lang": "pt"},
        )
        assert r.status_code == 200, r.text
        d = r.json()
        assert "url" in d and d["url"].startswith("https://")
        # Verify persisted transaction currency
        session_id = d["session_id"]
        info_r = requests.get(f"{API}/payments/status/{session_id}")
        assert info_r.status_code == 200
        assert (info_r.json().get("currency") or "").lower() == "eur"

    def test_checkout_br_brl(self, created_enrollment, admin_saved_config):
        r = requests.post(
            f"{API}/payments/enrollment/{created_enrollment['id']}/checkout",
            json={"origin_url": BASE_URL, "lang": "br"},
        )
        assert r.status_code == 200, r.text
        d = r.json()
        assert "url" in d and d["url"].startswith("https://")
        session_id = d["session_id"]
        info_r = requests.get(f"{API}/payments/status/{session_id}")
        assert info_r.status_code == 200
        assert (info_r.json().get("currency") or "").lower() == "brl"


# --- Ifthenpay guard: EUR should not fail with currency validation -------
class TestIfthenpayCurrencyGuard:
    def test_multibanco_eur_no_currency_validation_error(self, created_enrollment, admin_saved_config):
        r = requests.post(
            f"{API}/payments/enrollment/{created_enrollment['id']}/ifthenpay/multibanco",
            params={"lang": "pt"},
        )
        # Acceptable: 200 (success) or 502 (external ifthenpay API failure).
        # Unacceptable: 400 with "só está disponível em EUR" (currency validation error).
        assert r.status_code in (200, 502), f"unexpected status {r.status_code}: {r.text}"
        if r.status_code == 400:
            assert "EUR" not in r.text  # should never fail on currency guard when currency IS EUR
