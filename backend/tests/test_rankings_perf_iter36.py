# Rankings latency-fix regression (iter36): /api/rankings/{quiz_id} windowed query + admin_results caps
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip()
BASE_URL = BASE_URL.rstrip("/")


def _backend_env(key):
    with open("/app/backend/.env") as f:
        for line in f:
            if line.startswith(key + "="):
                return line.split("=", 1)[1].strip().strip('"')


mdb = MongoClient(_backend_env("MONGO_URL"))[_backend_env("DB_NAME")]


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@natalmatico.pt", "password": "Natal2026!"})
    if r.status_code != 200:
        pytest.skip(f"admin login failed {r.status_code}")
    tok = r.json().get("token")
    if tok:
        s.headers.update({"Authorization": f"Bearer {tok}"})
    return s


created_quizzes = []


@pytest.fixture(scope="module", autouse=True)
def cleanup(admin):
    yield
    for qid in created_quizzes:
        admin.delete(f"{BASE_URL}/api/admin/quizzes/{qid}")
        mdb.participations.delete_many({"quiz_id": qid})


def make_quiz(admin, **kw):
    payload = {"name_pt": "TEST_rank_pt", "name_en": "TEST_rank_en", "type": "competition", "active": False}
    payload.update(kw)
    r = admin.post(f"{BASE_URL}/api/admin/quizzes", json=payload)
    assert r.status_code == 200, r.text
    qid = r.json()["id"]
    created_quizzes.append(qid)
    return qid


BASE_T = datetime(2026, 1, 1, tzinfo=timezone.utc)


def ins(qid, name, fs, timed=False, abandoned=False, sub_offset=0, school="TEST_school"):
    mdb.participations.insert_one({
        "id": str(uuid.uuid4()), "quiz_id": qid, "participant_name": name, "school": school,
        "nationality": "pt", "final_seconds": fs, "timed_out": timed, "abandoned": abandoned,
        "submitted_at": (BASE_T + timedelta(seconds=sub_offset)).isoformat(),
    })


def rank(qid):
    r = requests.get(f"{BASE_URL}/api/rankings/{qid}")
    assert r.status_code == 200, r.text
    return r.json()


# --- submit via public API + fields
def test_submit_and_fields(admin):
    qid = make_quiz(admin, ranking_top_n=10)
    for name, res, pen in [("TEST_A", 50, 0), ("TEST_B", 30, 5), ("TEST_C", 20, 0)]:
        r = requests.post(f"{BASE_URL}/api/play/submit", json={
            "quiz_id": qid, "participant_name": name, "resolution_seconds": res,
            "penalty_seconds": pen, "wrong_attempts": 0})
        assert r.status_code == 200, r.text
    r = requests.post(f"{BASE_URL}/api/play/submit", json={
        "quiz_id": qid, "participant_name": "TEST_T", "resolution_seconds": 300,
        "penalty_seconds": 0, "wrong_attempts": 0, "timed_out": True})
    assert r.status_code == 200
    data = rank(qid)
    assert [d["name"] for d in data] == ["TEST_C", "TEST_B", "TEST_A", "TEST_T"]
    assert [d["position"] for d in data] == [1, 2, 3, 4]
    assert data[0]["final_seconds"] == 20
    assert data[3]["timed_out"] is True and data[3]["final_seconds"] is None
    s = requests.get(f"{BASE_URL}/api/settings").json()
    for d in data:
        for k in ("position", "name", "final_seconds", "timed_out", "nationality"):
            assert k in d
        assert ("school" in d) == bool(s.get("show_school_in_ranking", True))


# --- ties 1,1,3 and timed_out ordering
def test_ties_and_timed_order(admin):
    qid = make_quiz(admin, ranking_top_n=10)
    ins(qid, "TEST_x", 10.0); ins(qid, "TEST_y", 10.0); ins(qid, "TEST_z", 12.0)
    ins(qid, "TEST_t2", None, timed=True, sub_offset=20)
    ins(qid, "TEST_t1", None, timed=True, sub_offset=10)
    ins(qid, "TEST_ab", None, abandoned=True)
    data = rank(qid)
    assert [d["position"] for d in data] == [1, 1, 3, 4, 4]
    assert [d["name"] for d in data[3:]] == ["TEST_t1", "TEST_t2"]
    assert all(d["final_seconds"] is None for d in data[3:])
    assert "TEST_ab" not in [d["name"] for d in data]


def test_ranking_disabled(admin):
    qid = make_quiz(admin, ranking_enabled=False)
    ins(qid, "TEST_x", 10.0)
    assert rank(qid) == []


def test_nonexistent_and_empty(admin):
    assert rank("TEST_nonexistent_" + uuid.uuid4().hex) == []
    qid = make_quiz(admin, ranking_top_n=10)
    assert rank(qid) == []
    r = admin.get(f"{BASE_URL}/api/admin/quizzes/TEST_nope_{uuid.uuid4().hex}/results")
    assert r.status_code == 200 and r.json() == []


# --- top_n truncation and timed_pos independent of top_n
def test_top_n_and_timed_pos(admin):
    qid = make_quiz(admin, ranking_top_n=3)
    for i in range(8):
        ins(qid, f"TEST_c{i}", 10.0 + i)
    ins(qid, "TEST_t", None, timed=True)
    data = rank(qid)
    assert len(data) == 3
    assert [d["position"] for d in data] == [1, 2, 3]
    # raise top_n so timed shows
    admin.put(f"{BASE_URL}/api/admin/quizzes/{qid}", json={"ranking_top_n": 20})
    data = rank(qid)
    assert len(data) == 9
    assert data[-1]["timed_out"] is True and data[-1]["position"] == 9


def test_tie_straddles_boundary(admin):
    qid = make_quiz(admin, ranking_top_n=2)
    ins(qid, "TEST_a", 5.0); ins(qid, "TEST_b", 7.0); ins(qid, "TEST_c", 7.0); ins(qid, "TEST_d", 7.0)
    data = rank(qid)
    assert [d["position"] for d in data] == [1, 2]


def test_top_n_fallback_to_settings(admin):
    qid = make_quiz(admin)
    mdb.quizzes.update_one({"id": qid}, {"$unset": {"ranking_top_n": ""}})
    for i in range(25):
        ins(qid, f"TEST_c{i}", float(i))
    s = requests.get(f"{BASE_URL}/api/settings").json()
    exp = s.get("ranking_top_n", 10)
    data = rank(qid)
    if exp and exp > 0:
        assert len(data) == min(exp, 25)


# --- top_n = 0 -> hard cap 500 completed
def test_top_n_zero_hard_cap(admin):
    qid = make_quiz(admin, ranking_top_n=0)
    docs = [{"id": str(uuid.uuid4()), "quiz_id": qid, "participant_name": f"TEST_b{i}", "school": "s",
             "nationality": "pt", "final_seconds": float(i), "timed_out": False, "abandoned": False,
             "submitted_at": BASE_T.isoformat()} for i in range(1200)]
    mdb.participations.insert_many(docs)
    ins(qid, "TEST_late", None, timed=True)
    data = rank(qid)
    completed = [d for d in data if not d["timed_out"]]
    timed = [d for d in data if d["timed_out"]]
    print("top_n=0 returned completed:", len(completed), "timed:", len(timed))
    assert len(completed) == 500, f"hard cap violated: {len(completed)} completed returned"
    assert [d["position"] for d in completed[:3]] == [1, 2, 3] and completed[-1]["position"] == 500
    assert len(timed) == 1 and timed[0]["position"] == 1201


def test_timed_pos_beyond_window(admin):
    qid = make_quiz(admin, ranking_top_n=5)
    docs = [{"id": str(uuid.uuid4()), "quiz_id": qid, "participant_name": f"TEST_w{i}", "final_seconds": float(i),
             "timed_out": False, "abandoned": False, "submitted_at": BASE_T.isoformat()} for i in range(600)]
    mdb.participations.insert_many(docs)
    data = rank(qid)
    assert len(data) == 5 and [d["position"] for d in data] == [1, 2, 3, 4, 5]


# --- admin results
def test_admin_results(admin):
    qid = make_quiz(admin, ranking_top_n=10)
    ins(qid, "TEST_x", 10.0); ins(qid, "TEST_t", None, timed=True)
    r = admin.get(f"{BASE_URL}/api/admin/quizzes/{qid}/results")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 2
    assert rows[0]["participant_name"] == "TEST_x" and rows[1]["timed_out"] is True
    for row in rows:
        assert row["quiz_name_pt"] == "TEST_rank_pt" and row["quiz_name_en"] == "TEST_rank_en"
        assert "_id" not in row


def test_admin_results_cap(admin):
    qid = make_quiz(admin)
    docs = [{"id": str(uuid.uuid4()), "quiz_id": qid, "participant_name": f"TEST_cap{i}", "final_seconds": float(i),
             "timed_out": i % 2 == 1, "abandoned": False, "submitted_at": BASE_T.isoformat()} for i in range(10400)]
    mdb.participations.insert_many(docs)
    r = admin.get(f"{BASE_URL}/api/admin/quizzes/{qid}/results", timeout=60)
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 10000
    assert sum(1 for x in rows if x["timed_out"]) == 5000


def test_admin_results_requires_auth():
    r = requests.get(f"{BASE_URL}/api/admin/quizzes/x/results")
    assert r.status_code in (401, 403)


# --- edge: legacy completed doc with final_seconds null (not abandoned)
def test_completed_null_final_seconds(admin):
    qid = make_quiz(admin, ranking_top_n=10)
    ins(qid, "TEST_ok", 10.0)
    mdb.participations.insert_one({"id": str(uuid.uuid4()), "quiz_id": qid, "participant_name": "TEST_legacy",
                                   "final_seconds": None, "submitted_at": BASE_T.isoformat()})
    r = requests.get(f"{BASE_URL}/api/rankings/{qid}")
    print("null final_seconds status:", r.status_code, r.text[:200])
    assert r.status_code == 200
    assert [d["name"] for d in r.json()] == ["TEST_ok"]
