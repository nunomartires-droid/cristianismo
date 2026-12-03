# Segunda Vida (second_life) regression: assign, login routing, result under original quiz, history, validation
import os, random, pytest, requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    BASE_URL = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/")
COMP = "cf381c2a-787f-42b5-8952-f6e8feb84edb"  # P1 Concurso


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@natalmatico.pt", "password": "Natal2026!"})
    if r.status_code != 200:
        pytest.skip("admin login failed")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def sl_quiz(admin):
    r = admin.post(f"{BASE_URL}/api/admin/quizzes", json={"name_pt": "TEST_SV pytest", "name_en": "TEST_SV pytest", "type": "second_life", "global_time_seconds": 60})
    assert r.status_code == 200
    qid = r.json()["id"]
    yield qid
    admin.delete(f"{BASE_URL}/api/admin/quizzes/{qid}")


@pytest.fixture(scope="module")
def cred(admin):
    uname = "77" + "".join(random.choice("0123456789") for _ in range(6))
    r = admin.post(f"{BASE_URL}/api/admin/credentials", json={"quiz_id": COMP, "email": "t@t.pt", "username": uname, "password": "1234"})
    assert r.status_code == 200, r.text
    c = r.json()
    yield c
    admin.delete(f"{BASE_URL}/api/admin/credentials/{c['id']}")


def _play(cred, quiz_id, seconds):
    r = requests.post(f"{BASE_URL}/api/play/compete/start", json={"quiz_id": quiz_id, "username": cred["username"], "password": "1234", "name": "TEST_SV Py", "school": "TEST_SV Esc", "nationality": "pt"})
    assert r.status_code == 200, r.text
    pid = r.json()["participant_id"]
    assert requests.post(f"{BASE_URL}/api/play/compete/begin", json={"participant_id": pid}).status_code == 200
    r = requests.post(f"{BASE_URL}/api/play/submit", json={"quiz_id": quiz_id, "participant_id": pid, "resolution_seconds": seconds, "penalty_seconds": 0, "wrong_attempts": 0, "correct_count": 1, "timed_out": False})
    assert r.status_code == 200
    return pid


class TestSecondLife:
    def test_public_lists_hide_second_life(self, sl_quiz):
        for t in ("training", "competition"):
            ids = [q["id"] for q in requests.get(f"{BASE_URL}/api/quizzes", params={"type": t}).json()]
            assert sl_quiz not in ids

    def test_assign_validation(self, admin, cred, sl_quiz):
        r = admin.post(f"{BASE_URL}/api/admin/second-life/assign", json={"quiz_id": COMP, "username": cred["username"], "second_life_quiz_id": COMP})
        assert r.status_code == 400
        r = admin.post(f"{BASE_URL}/api/admin/second-life/assign", json={"quiz_id": COMP, "username": "00000000", "second_life_quiz_id": sl_quiz})
        assert r.status_code == 404
        assert requests.post(f"{BASE_URL}/api/admin/second-life/assign", json={"quiz_id": COMP, "username": cred["username"], "second_life_quiz_id": sl_quiz}).status_code in (401, 403)

    def test_full_flow(self, admin, cred, sl_quiz):
        _play(cred, COMP, 50.0)
        r = admin.post(f"{BASE_URL}/api/admin/second-life/assign", json={"quiz_id": COMP, "username": cred["username"], "second_life_quiz_id": sl_quiz})
        assert r.status_code == 200 and r.json()["archived"] == 1
        lg = requests.post(f"{BASE_URL}/api/play/compete/login", json={"username": cred["username"], "password": "1234"}).json()
        assert lg["already_used"] is False and lg["play_quiz_id"] == sl_quiz and lg["second_life"] is True
        assert lg["prior_participant"]["name"] == "TEST_SV Py"
        _play(cred, COMP, 12.0)
        mine = [x for x in admin.get(f"{BASE_URL}/api/admin/quizzes/{COMP}/results").json() if x.get("username") == cred["username"]]
        assert len(mine) == 1 and mine[0]["second_life"] is True and mine[0]["final_seconds"] == 12.0
        assert mine[0]["played_quiz_id"] == sl_quiz
        assert not [x for x in admin.get(f"{BASE_URL}/api/admin/quizzes/{sl_quiz}/results").json()]
        lg2 = requests.post(f"{BASE_URL}/api/play/compete/login", json={"username": cred["username"], "password": "1234"}).json()
        assert lg2["already_used"] is True and lg2["result"]["final_seconds"] == 12.0
        pub = requests.get(f"{BASE_URL}/api/rankings/{COMP}").json()
        assert all("second_life" not in p for p in pub)
        h = admin.get(f"{BASE_URL}/api/admin/second-life/history", params={"quiz_id": COMP, "username": cred["username"]}).json()
        assert len(h["history"]) == 1 and h["history"][0]["previous"][0]["final_seconds"] == 50.0
        info = requests.get(f"{BASE_URL}/api/diploma/{mine[0]['id']}/info").json()
        assert info["quiz_name"] == "P1 Concurso"
        # second assignment again
        r = admin.post(f"{BASE_URL}/api/admin/second-life/assign", json={"quiz_id": COMP, "username": cred["username"], "second_life_quiz_id": sl_quiz})
        assert r.status_code == 200
        h = admin.get(f"{BASE_URL}/api/admin/second-life/history", params={"quiz_id": COMP, "username": cred["username"]}).json()
        assert len(h["history"]) == 2 and h["current"] is None
