"""Phase 0: Teacher/Parent account system + admin role separation tests."""
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://maths-challenge-2--53grqa7b.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"


def _rand_email(prefix="qa.prof"):
    return f"{prefix}+{uuid.uuid4().hex[:10]}@escola.pt"


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="module")
def admin_token(session):
    r = session.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200, f"Admin login failed: {r.status_code} {r.text}"
    return r.json()["token"]


@pytest.fixture(scope="module")
def new_account(session):
    email = _rand_email()
    payload = {"name": "QA Tester", "email": email, "password": "Teste123", "role": "teacher", "accept_terms": True}
    r = session.post(f"{API}/account/register", json=payload)
    assert r.status_code == 200, f"register failed: {r.status_code} {r.text}"
    data = r.json()
    assert "token" in data and data["account"]["email"] == email
    assert data["account"]["role"] == "teacher"
    return {"email": email, "password": "Teste123", "token": data["token"], "id": data["account"]["id"]}


# ---------- Registration validation ----------

class TestAccountRegister:
    def test_register_short_password(self, session):
        r = session.post(f"{API}/account/register", json={
            "name": "X", "email": _rand_email(), "password": "abc", "role": "teacher", "accept_terms": True})
        assert r.status_code == 400

    def test_register_without_terms(self, session):
        r = session.post(f"{API}/account/register", json={
            "name": "X", "email": _rand_email(), "password": "abcdef", "role": "teacher", "accept_terms": False})
        assert r.status_code == 400

    def test_register_invalid_email(self, session):
        r = session.post(f"{API}/account/register", json={
            "name": "X", "email": "notanemail", "password": "abcdef", "role": "teacher", "accept_terms": True})
        assert r.status_code == 400

    def test_register_duplicate_email(self, session, new_account):
        r = session.post(f"{API}/account/register", json={
            "name": "Dup", "email": new_account["email"], "password": "Teste123",
            "role": "teacher", "accept_terms": True})
        assert r.status_code == 409

    def test_register_parent_role(self, session):
        email = _rand_email("qa.parent")
        r = session.post(f"{API}/account/register", json={
            "name": "Parent Tester", "email": email, "password": "Teste123",
            "role": "parent", "accept_terms": True})
        assert r.status_code == 200
        assert r.json()["account"]["role"] == "parent"


# ---------- Login ----------

class TestAccountLogin:
    def test_login_success(self, session, new_account):
        r = session.post(f"{API}/account/login", json={
            "email": new_account["email"], "password": new_account["password"]})
        assert r.status_code == 200
        data = r.json()
        assert data["account"]["email"] == new_account["email"]
        assert isinstance(data["token"], str) and len(data["token"]) > 20

    def test_login_wrong_password(self, session, new_account):
        r = session.post(f"{API}/account/login", json={
            "email": new_account["email"], "password": "WrongPass1"})
        assert r.status_code == 401

    def test_login_unknown_email(self, session):
        r = session.post(f"{API}/account/login", json={
            "email": _rand_email("ghost"), "password": "Teste123"})
        assert r.status_code == 401


# ---------- /account/me ----------

class TestAccountMe:
    def test_me_with_account_token(self, session, new_account):
        r = requests.get(f"{API}/account/me",
                         headers={"Authorization": f"Bearer {new_account['token']}"})
        assert r.status_code == 200
        body = r.json()
        assert body["email"] == new_account["email"]
        assert body["role"] == "teacher"

    def test_me_no_token(self, session):
        # Use a bare session to avoid sending cookies
        r = requests.get(f"{API}/account/me")
        assert r.status_code == 401

    def test_me_with_admin_token_rejected(self, session, admin_token):
        # admin token must NOT be valid for account endpoints
        r = requests.get(f"{API}/account/me",
                         headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 403


# ---------- ROLE SEPARATION: account token cannot access admin endpoints ----------

class TestRoleSeparation:
    def test_admin_metrics_with_account_token_forbidden(self, new_account):
        r = requests.get(f"{API}/admin/metrics",
                         headers={"Authorization": f"Bearer {new_account['token']}"})
        # Must be denied (403); 401 would also indicate not allowed but spec says 403
        assert r.status_code == 403, f"Expected 403 got {r.status_code} {r.text}"

    def test_admin_metrics_with_admin_token(self, admin_token):
        r = requests.get(f"{API}/admin/metrics",
                         headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200, f"Admin metrics failed: {r.status_code} {r.text}"

    def test_admin_login_still_works(self, session):
        r = session.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
        assert r.status_code == 200
        assert "token" in r.json()
