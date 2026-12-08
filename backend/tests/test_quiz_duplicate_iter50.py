# Quiz duplicate (POST /api/admin/quizzes/{id}/duplicate) + export selected - iter50
import os

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
IMG = "natalmatico/images/b0638c30-713e-4273-8992-d699977ddbb9.png"
CREATED = []


def _login():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@natalmatico.pt", "password": "Natal2026!"})
    if r.status_code != 200:
        pytest.skip("admin login failed")
    d = r.json()
    s.headers["Authorization"] = f"Bearer {d.get('token') or d.get('access_token')}"
    return s


@pytest.fixture(scope="module")
def s():
    return _login()


def _qs(s, qid):
    r = s.get(f"{BASE_URL}/api/admin/quizzes/{qid}/questions")
    assert r.status_code == 200
    return r.json()


def _quiz(s, qid):
    return next((q for q in s.get(f"{BASE_URL}/api/admin/quizzes").json() if q["id"] == qid), None)


@pytest.fixture(scope="module")
def src(s):
    r = s.post(f"{BASE_URL}/api/admin/quizzes", json={
        "name_pt": "TEST_Dup A", "name_en": "TEST_Dup A_en", "type": "competition", "active": True,
        "global_time_seconds": 321, "penalty_seconds": 17, "question_order": "random",
        "icon": "star", "icon_color": "#ff0000", "price_eur": 3.5, "price_gbp": 2.5,
        "ranking_enabled": False, "ranking_top_n": 7})
    assert r.status_code == 200, r.text
    qid = r.json()["id"]
    CREATED.append(qid)
    for i, img in enumerate([IMG, ""]):
        rq = s.post(f"{BASE_URL}/api/admin/quizzes/{qid}/questions", json={
            "image_path": img, "question_pt": f"TEST_P{i}", "question_en": f"TEST_E{i}",
            "options_pt": ["a", "b", "c", "d", "e"], "options_en": ["A", "B", "C", "D", "E"],
            "correct_index": i + 1})
        assert rq.status_code == 200, rq.text
    yield qid
    for q in CREATED:
        qs = s.get(f"{BASE_URL}/api/admin/quizzes/{q}/questions")
        s.delete(f"{BASE_URL}/api/admin/quizzes/{q}")
        if qs.status_code == 200 and isinstance(qs.json(), list):
            for x in qs.json():
                s.delete(f"{BASE_URL}/api/admin/questions/{x['id']}")


@pytest.fixture(scope="module")
def dup(s, src):
    r = s.post(f"{BASE_URL}/api/admin/quizzes/{src}/duplicate")
    assert r.status_code == 200, r.text
    d = r.json()
    CREATED.append(d["id"])
    return d


def test_duplicate_response(dup, src):
    assert dup["ok"] is True and dup["id"] != src
    assert dup["name_pt"] == "TEST_Dup A (cópia)"
    assert dup["questions"] == 2


def test_duplicate_settings(s, src, dup):
    o, c = _quiz(s, src), _quiz(s, dup["id"])
    assert c is not None
    assert c["name_en"] == "TEST_Dup A_en (copy)"
    assert c["active"] is False and o["active"] is True
    for k in ["type", "global_time_seconds", "penalty_seconds", "question_order", "icon",
              "icon_color", "price_eur", "price_gbp", "ranking_enabled", "ranking_top_n"]:
        assert c.get(k) == o.get(k), k


def test_duplicate_questions_copied(s, src, dup):
    oq, cq = _qs(s, src), _qs(s, dup["id"])
    assert [q["question_pt"] for q in cq] == ["TEST_P0", "TEST_P1"]
    assert set(q["id"] for q in oq).isdisjoint(q["id"] for q in cq)
    for a, b in zip(oq, cq):
        for k in ["image_path", "question_en", "options_pt", "options_en", "correct_index"]:
            assert a.get(k) == b.get(k), k


def test_edit_copy_does_not_change_original(s, src, dup):
    cq = _qs(s, dup["id"])[0]
    r = s.put(f"{BASE_URL}/api/admin/questions/{cq['id']}", json={"question_pt": "TEST_EDITED"})
    assert r.status_code == 200, r.text
    assert _qs(s, dup["id"])[0]["question_pt"] == "TEST_EDITED"
    assert _qs(s, src)[0]["question_pt"] == "TEST_P0"


def test_second_duplicate_name(s, src, dup):
    r = s.post(f"{BASE_URL}/api/admin/quizzes/{src}/duplicate")
    assert r.status_code == 200
    d = r.json()
    CREATED.append(d["id"])
    assert d["name_pt"] == "TEST_Dup A (cópia 2)"
    assert _quiz(s, d["id"])["name_en"] == "TEST_Dup A_en (copy 2)"


def test_duplicate_404(s):
    assert s.post(f"{BASE_URL}/api/admin/quizzes/nonexistent-xyz/duplicate").status_code == 404


def test_duplicate_401(src):
    assert requests.post(f"{BASE_URL}/api/admin/quizzes/{src}/duplicate").status_code in (401, 403)


def test_export_selected(s, src, dup):
    r = s.get(f"{BASE_URL}/api/admin/quizzes/export", params={"ids": f"{src},{dup['id']}"})
    assert r.status_code == 200
    d = r.json()
    names = sorted(q["quiz"]["name_pt"] for q in d["quizzes"])
    assert names == ["TEST_Dup A", "TEST_Dup A (cópia)"]
    assert d.get("quiz_count", len(d["quizzes"])) == 2
