# Quiz drag & drop reorder: PUT /api/admin/quizzes-order - iter52
import os

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
QUIZZES = []


@pytest.fixture(scope="module")
def s():
    sess = requests.Session()
    r = sess.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@natalmatico.pt", "password": "Natal2026!"})
    if r.status_code != 200:
        pytest.skip("admin login failed")
    d = r.json()
    sess.headers["Authorization"] = f"Bearer {d.get('token') or d.get('access_token')}"
    yield sess
    for q in QUIZZES:
        sess.delete(f"{BASE_URL}/api/admin/quizzes/{q}")


def _quiz(s, name):
    r = s.post(f"{BASE_URL}/api/admin/quizzes", json={"name_pt": name, "name_en": name, "type": "training",
                                                       "active": True, "global_time_seconds": 300})
    assert r.status_code == 200, r.text
    QUIZZES.append(r.json()["id"])
    return r.json()["id"]


def _admin_ids(s):
    return [q["id"] for q in s.get(f"{BASE_URL}/api/admin/quizzes").json()]


@pytest.fixture(scope="module")
def four(s):
    return [_quiz(s, f"TEST_Reorder {c}") for c in "ABCD"]


def test_reorder_full(s, four):
    a, b, c, d = four
    new = [d, b, a, c]
    r = s.put(f"{BASE_URL}/api/admin/quizzes-order", json={"ids": new})
    assert r.status_code == 200, r.text
    assert r.json()["ok"] is True
    qs = s.get(f"{BASE_URL}/api/admin/quizzes").json()
    mine = [q for q in qs if q["id"] in four]
    assert [q["id"] for q in mine] == new
    assert [q["order"] for q in qs if q["id"] in new][:4] == [1, 2, 3, 4]


def test_public_order(s, four):
    ids = [q["id"] for q in requests.get(f"{BASE_URL}/api/quizzes?only_active=true").json()]
    mine = [i for i in ids if i in four]
    assert mine == [i for i in _admin_ids(s) if i in four]


def test_partial_keeps_rest_relative(s, four):
    before = [i for i in _admin_ids(s) if i in four]  # e.g. d,b,a,c
    last = before[-1]
    r = s.put(f"{BASE_URL}/api/admin/quizzes-order", json={"ids": [last]})
    assert r.status_code == 200
    after = [i for i in _admin_ids(s) if i in four]
    assert after == [last] + before[:-1]


def test_duplicates_and_blank_ids(s, four):
    a, b, c, d = four
    r = s.put(f"{BASE_URL}/api/admin/quizzes-order", json={"ids": [a, a, "", b, c, d]})
    assert r.status_code == 200
    assert [i for i in _admin_ids(s) if i in four] == [a, b, c, d]


def test_empty_400(s):
    assert s.put(f"{BASE_URL}/api/admin/quizzes-order", json={"ids": []}).status_code == 400
    assert s.put(f"{BASE_URL}/api/admin/quizzes-order", json={"ids": [""]}).status_code == 400


def test_invalid_body_422(s):
    assert s.put(f"{BASE_URL}/api/admin/quizzes-order", json={}).status_code == 422


def test_no_auth():
    r = requests.put(f"{BASE_URL}/api/admin/quizzes-order", json={"ids": ["x"]})
    assert r.status_code in (401, 403)
