# Bulk Segunda Vida (assign-bulk) + teacher retake emails (email_logs) + retake email template
import os, time, random, asyncio, pytest, requests
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    BASE_URL = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/")
COMP = "cf381c2a-787f-42b5-8952-f6e8feb84edb"  # P1 Concurso
SV = "058c5679-6c95-4cbd-a7b7-84e0e655479d"    # ZZ SV Teste


def _db(fn):
    async def run():
        c = AsyncIOMotorClient(os.environ["MONGO_URL"])
        try:
            return await fn(c[os.environ["DB_NAME"]])
        finally:
            c.close()
    return asyncio.run(run())


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@natalmatico.pt", "password": "Natal2026!"})
    if r.status_code != 200:
        pytest.skip("admin login failed")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def creds(admin):
    out = []
    emails = ["t@t.pt", "t@t.pt", "t@t.pt", "t2@t.pt"]
    for i, em in enumerate(emails):
        r = admin.post(f"{BASE_URL}/api/admin/credentials", json={"quiz_id": COMP, "email": em})
        assert r.status_code == 200, r.text
        out.append(r.json())
    # last one EN (test data only)
    _db(lambda d: d.credentials.update_one({"id": out[3]["id"]}, {"$set": {"lang": "en"}}))
    yield out
    for c in out:
        admin.delete(f"{BASE_URL}/api/admin/credentials/{c['id']}")
    names = [c["username"] for c in out]
    _db(lambda d: d.participants.delete_many({"quiz_id": COMP, "username": {"$in": names}}))
    _db(lambda d: d.participations_archive.delete_many({"quiz_id": COMP, "username": {"$in": names}}))
    _db(lambda d: d.participations.delete_many({"quiz_id": COMP, "username": {"$in": names}}))


def _start(c, i, begin=True):
    r = requests.post(f"{BASE_URL}/api/play/compete/start", json={"quiz_id": COMP, "username": c["username"], "password": c["password"], "name": f"TEST_Aluno{i}", "school": "TEST_Escola", "nationality": "pt"})
    assert r.status_code == 200, r.text
    pid = r.json()["participant_id"]
    if begin:
        assert requests.post(f"{BASE_URL}/api/play/compete/begin", json={"participant_id": pid}).status_code == 200
    return pid


class TestBulk:
    def test_setup_desistencia_rows(self, admin, creds):
        for i, c in enumerate(creds):
            _start(c, i)
        res = admin.get(f"{BASE_URL}/api/admin/quizzes/{COMP}/results").json()
        mine = [r for r in res if r.get("username") in {c["username"] for c in creds}]
        assert len(mine) == 4 and all(r["abandoned"] for r in mine)

    def test_validation(self, admin, creds):
        assert requests.post(f"{BASE_URL}/api/admin/second-life/assign-bulk", json={"quiz_id": COMP, "second_life_quiz_id": SV, "usernames": []}).status_code in (401, 403)
        r = admin.post(f"{BASE_URL}/api/admin/second-life/assign-bulk", json={"quiz_id": COMP, "second_life_quiz_id": COMP, "usernames": [creds[0]["username"]]})
        assert r.status_code == 400
        r = admin.post(f"{BASE_URL}/api/admin/second-life/assign-bulk", json={"quiz_id": COMP, "second_life_quiz_id": SV, "usernames": ["00000000"]})
        assert r.status_code == 200 and r.json()["assigned"] == 0

    def test_bulk_assign_and_emails(self, admin, creds):
        t0 = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(time.time() - 2))
        sel = [creds[0]["username"], creds[1]["username"], creds[3]["username"]]  # creds[2] left unchecked
        r = admin.post(f"{BASE_URL}/api/admin/second-life/assign-bulk", json={"quiz_id": COMP, "second_life_quiz_id": SV, "usernames": sel})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["assigned"] == 3 and d["emails"] == 2
        res = admin.get(f"{BASE_URL}/api/admin/quizzes/{COMP}/results").json()
        left = {x["username"] for x in res}
        assert not (set(sel) & left)
        assert creds[2]["username"] in left
        time.sleep(6)
        logs = _db(lambda db: db.email_logs.find({"context": "second_life_retake", "to": {"$in": ["t@t.pt", "t2@t.pt"]}, "created_at": {"$gte": t0}}, {"_id": 0}).to_list(20))
        assert len(logs) == 2, logs
        pt = [l for l in logs if l["to"] == "t@t.pt"][0]
        en = [l for l in logs if l["to"] == "t2@t.pt"][0]
        assert pt["subject"] == "NATALMÁTICO :: REPETIÇÃO DA PROVA"
        assert en["subject"] == "X-MATHS :: TEST RETAKE"
        assert "TEST_Aluno0" in pt["body_text"] and "TEST_Aluno1" in pt["body_text"] and "TEST_Aluno2" not in pt["body_text"]
        assert "Utilizador: " + creds[0]["username"] in pt["body_text"] and "Palavra-passe: " + creds[0]["password"] in pt["body_text"]
        assert "Username: " + creds[3]["username"] in en["body_text"]

    def test_freed_login_routes_to_sv(self, creds):
        lg = requests.post(f"{BASE_URL}/api/play/compete/login", json={"username": creds[0]["username"], "password": creds[0]["password"]}).json()
        assert lg["already_used"] is False and lg["play_quiz_id"] == SV and lg["second_life"] is True

    def test_individual_assign_sends_email(self, admin, creds):
        t0 = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(time.time() - 2))
        r = admin.post(f"{BASE_URL}/api/admin/second-life/assign", json={"quiz_id": COMP, "username": creds[2]["username"], "second_life_quiz_id": SV})
        assert r.status_code == 200 and r.json()["email"] is True
        time.sleep(5)
        logs = _db(lambda db: db.email_logs.find({"context": "second_life_retake", "to": "t@t.pt", "created_at": {"$gte": t0}}, {"_id": 0}).to_list(20))
        assert len(logs) == 1 and "TEST_Aluno2" in logs[0]["body_text"]


class TestTemplate:
    def test_edit_and_reset(self, admin):
        lst = admin.get(f"{BASE_URL}/api/admin/email-templates").json()
        t = [x for x in lst if x["key"] == "second_life_retake"][0]
        assert t["pt_subject"] == "NATALMÁTICO :: REPETIÇÃO DA PROVA" and t["en_subject"] == "X-MATHS :: TEST RETAKE"
        assert "{students_list}" in t["pt_body"] and "{students_list}" in t["en_body"]
        r = admin.put(f"{BASE_URL}/api/admin/email-templates", json={"key": "second_life_retake", "pt_subject": "TEST_subj", "pt_body": t["pt_body"], "en_subject": t["en_subject"], "en_body": t["en_body"], "br_subject": "", "br_body": ""})
        assert r.status_code == 200
        t2 = [x for x in admin.get(f"{BASE_URL}/api/admin/email-templates").json() if x["key"] == "second_life_retake"][0]
        assert t2["pt_subject"] == "TEST_subj"
        assert admin.post(f"{BASE_URL}/api/admin/email-templates/second_life_retake/reset").status_code == 200
        t3 = [x for x in admin.get(f"{BASE_URL}/api/admin/email-templates").json() if x["key"] == "second_life_retake"][0]
        assert t3["pt_subject"] == "NATALMÁTICO :: REPETIÇÃO DA PROVA"
