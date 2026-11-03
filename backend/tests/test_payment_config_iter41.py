# Payment credentials admin config (GET/PUT/test) + resolver pc()/flag() + regression
import os, subprocess, json
import pytest, requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api/admin/payment-config"
SECRETS = ["stripe_api_key", "stripe_publishable_key", "stripe_webhook_secret", "paypal_client_id",
           "paypal_secret", "ifthenpay_mbway_key", "ifthenpay_mb_key", "ifthenpay_pix_key",
           "ifthenpay_antiphishing_key", "ifthenpay_backoffice_key"]
FLAGS = ["stripe_enabled", "paypal_enabled", "ifthenpay_enabled", "stripe_mode", "paypal_mode"]


def _env_raw():
    out = {}
    for line in open("/app/backend/.env"):
        if "=" in line:
            k, v = line.strip().split("=", 1)
            out[k] = v.strip().strip('"')
    return out


ENV = _env_raw()


def run_py(code):
    r = subprocess.run(["python", "-c", code], cwd="/app/backend", capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip().splitlines()[-1]


def resolve(name):
    return run_py(
        "import asyncio,dotenv;dotenv.load_dotenv('.env');import payment_config as P;"
        f"print(asyncio.run(P.pc('{name}')))")


@pytest.fixture(scope="module")
def s():
    ss = requests.Session()
    r = ss.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@natalmatico.pt", "password": "Natal2026!"})
    if r.status_code != 200:
        pytest.skip("admin login failed")
    ss.headers["Authorization"] = f"Bearer {r.json()['token']}"
    yield ss
    # cleanup overrides
    for n in ["stripe_webhook_secret", "ifthenpay_backoffice_key", "ifthenpay_mbway_key"]:
        ss.put(API, json={"name": n, "value": ""})
    ss.put(API, json={"name": "stripe_enabled", "value": True})


class TestAuth:
    def test_get_no_auth(self):
        assert requests.get(API).status_code in (401, 403)

    def test_put_no_auth(self):
        assert requests.put(API, json={"name": "stripe_enabled", "value": False}).status_code in (401, 403)

    def test_test_no_auth(self):
        assert requests.post(f"{API}/test", json={}).status_code in (401, 403)


class TestView:
    def test_shape_and_masking(self, s):
        r = s.get(API)
        assert r.status_code == 200
        d = r.json()
        raw = r.text
        for n in SECRETS:
            assert set(d[n].keys()) == {"configured", "source", "mask"}
            assert d[n]["source"] in ("env", "db", "none")
            envv = ENV.get(n.upper(), "")
            if envv and d[n]["source"] == "env":
                assert d[n]["mask"].endswith(envv[-4:])
                assert envv not in raw, f"raw secret leaked for {n}"
        for n in FLAGS:
            assert set(d[n].keys()) == {"value", "source"}
        assert d["paypal_mode"]["value"] == "live" and d["paypal_mode"]["source"] == "env"
        assert d["ifthenpay_antiphishing_key"]["configured"] is False


class TestPut:
    def test_set_secret(self, s):
        assert s.put(API, json={"name": "stripe_webhook_secret", "value": "whsec_abc_12345678"}).json() == {"ok": True}
        r = s.get(API)
        d = r.json()["stripe_webhook_secret"]
        assert d["source"] == "db" and d["configured"] and d["mask"].endswith("5678")
        assert "whsec_abc_12345678" not in r.text

    def test_set_flag_bool(self, s):
        assert s.put(API, json={"name": "stripe_enabled", "value": False}).status_code == 200
        d = s.get(API).json()["stripe_enabled"]
        assert d == {"value": False, "source": "db"}
        s.put(API, json={"name": "stripe_enabled", "value": True})

    def test_clear_backoffice(self, s):
        s.put(API, json={"name": "ifthenpay_backoffice_key", "value": "TEMP-OVERRIDE-9999"})
        assert s.get(API).json()["ifthenpay_backoffice_key"]["source"] == "db"
        s.put(API, json={"name": "ifthenpay_backoffice_key", "value": ""})
        d = s.get(API).json()["ifthenpay_backoffice_key"]
        assert d["source"] == ("env" if ENV.get("IFTHENPAY_BACKOFFICE_KEY") else "none")

    def test_unknown_name(self, s):
        r = s.put(API, json={"name": "foo_bar", "value": "x"})
        assert r.status_code == 400
        assert "foo_bar" in r.json().get("detail", "")


class TestSmoke:
    def test_ifthenpay(self, s):
        d = s.post(f"{API}/test", json={"provider": "ifthenpay"}).json()
        assert list(d.keys()) == ["ifthenpay"]
        assert d["ifthenpay"]["ok"] is True and d["ifthenpay"]["error"] == ""

    def test_stripe(self, s):
        d = s.post(f"{API}/test", json={"provider": "stripe"}, timeout=30).json()
        print("stripe:", d)
        assert d["stripe"]["mode"] == ("live" if ENV["STRIPE_API_KEY"].startswith("sk_live_") else "test")
        assert d["stripe"]["ok"] is True

    def test_all_empty_provider(self, s):
        d = s.post(f"{API}/test", json={"provider": ""}, timeout=60).json()
        print("all:", d)
        assert set(d.keys()) == {"stripe", "paypal", "ifthenpay"}

    def test_all_empty_body(self, s):
        d = s.post(f"{API}/test", timeout=60).json()
        assert set(d.keys()) == {"stripe", "paypal", "ifthenpay"}


class TestResolver:
    def test_db_overrides_env_then_clears(self, s):
        assert resolve("ifthenpay_mbway_key") == ENV["IFTHENPAY_MBWAY_KEY"]
        s.put(API, json={"name": "ifthenpay_mbway_key", "value": "FAKE-000000"})
        assert resolve("ifthenpay_mbway_key") == "FAKE-000000"
        s.put(API, json={"name": "ifthenpay_mbway_key", "value": ""})
        assert resolve("ifthenpay_mbway_key") == ENV["IFTHENPAY_MBWAY_KEY"]

    def test_only_main_doc_touched(self, s):
        out = run_py(
            "import asyncio,dotenv,json;dotenv.load_dotenv('.env');from core import db\n"
            "async def m():\n"
            " ids=[d.get('id') async for d in db.payment_credentials.find({},{'_id':0,'id':1})]\n"
            " print(json.dumps(ids))\n"
            "asyncio.run(m())")
        assert json.loads(out) == ["main"]


class TestRegression:
    def test_payments_sync(self, s):
        r = s.post(f"{BASE_URL}/api/admin/payments/sync", timeout=90)
        print(r.status_code, r.text[:300])
        assert r.status_code == 200

    def test_ifthenpay_sync(self, s):
        r = s.post(f"{BASE_URL}/api/admin/payments/ifthenpay/sync", timeout=90)
        print(r.status_code, r.text[:300])
        assert r.status_code == 200

    def test_admin_payments_list(self, s):
        assert s.get(f"{BASE_URL}/api/admin/payments").status_code == 200

    def test_enrollment_config(self):
        assert requests.get(f"{BASE_URL}/api/enrollment/config").status_code == 200
