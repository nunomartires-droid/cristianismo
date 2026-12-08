# Quiz export/import (full copy) regression tests - iter49
import io
import json
import os

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
IMG = "natalmatico/images/b0638c30-713e-4273-8992-d699977ddbb9.png"
CREATED_QUIZ_IDS = []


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


def _mk_quiz(s, name):
    r = s.post(f"{BASE_URL}/api/admin/quizzes", json={
        "name_pt": name, "name_en": name + "_en", "type": "training", "active": True,
        "global_time_seconds": 321, "penalty_seconds": 17, "question_order": "random",
        "icon": "star", "price_eur": 3.5, "price_gbp": 2.5, "ranking_enabled": False, "ranking_top_n": 7})
    assert r.status_code == 200, r.text
    qid = r.json()["id"]
    CREATED_QUIZ_IDS.append(qid)
    for i, img in enumerate([IMG, ""]):
        rq = s.post(f"{BASE_URL}/api/admin/quizzes/{qid}/questions", json={
            "image_path": img, "question_pt": f"TEST_P{i}", "question_en": f"TEST_E{i}",
            "options_pt": ["a", "b", "c", "d", "e"], "options_en": ["A", "B", "C", "D", "E"],
            "correct_index": i + 1})
        assert rq.status_code == 200, rq.text
    return qid


@pytest.fixture(scope="module")
def quizzes(s):
    a = _mk_quiz(s, "TEST_Transfer A")
    b = _mk_quiz(s, "TEST_Transfer B")
    yield a, b
    # cleanup: quizzes created + imported, and their questions
    for qid in CREATED_QUIZ_IDS:
        qs = s.get(f"{BASE_URL}/api/admin/quizzes/{qid}/questions")
        s.delete(f"{BASE_URL}/api/admin/quizzes/{qid}")
        if qs.status_code == 200 and isinstance(qs.json(), list):
            for q in qs.json():
                s.delete(f"{BASE_URL}/api/admin/questions/{q['id']}")


def _questions(s, qid):
    r = s.get(f"{BASE_URL}/api/admin/quizzes/{qid}/questions")
    assert r.status_code == 200
    return r.json()


def _quiz(s, qid):
    return next((q for q in s.get(f"{BASE_URL}/api/admin/quizzes").json() if q["id"] == qid), None)


def _import(s, payload_bytes, name="x.json"):
    return s.post(f"{BASE_URL}/api/admin/quizzes/import",
                  files={"file": (name, io.BytesIO(payload_bytes), "application/json")})


# Export single
def test_export_single(s, quizzes):
    a, _ = quizzes
    r = s.get(f"{BASE_URL}/api/admin/quizzes/{a}/export")
    assert r.status_code == 200
    assert "attachment" in r.headers.get("content-disposition", "")
    assert ".json" in r.headers["content-disposition"]
    d = r.json()
    assert d["format"] == "olimpiada-quiz-export" and d["version"] == 1
    assert len(d["quizzes"]) == 1
    qz = d["quizzes"][0]["quiz"]
    assert "id" not in qz and "question_ids" not in qz and "_id" not in qz
    assert qz["name_pt"] == "TEST_Transfer A"
    qs = d["quizzes"][0]["questions"]
    assert [q["question_pt"] for q in qs] == ["TEST_P0", "TEST_P1"]
    assert all("id" not in q and "quiz_id" not in q for q in qs)
    assert IMG in d["files"], d.get("missing_files")
    assert d["files"][IMG]["data_b64"] and d["files"][IMG]["content_type"].startswith("image/")


# Export all & subset
def test_export_all_and_subset(s, quizzes):
    a, b = quizzes
    r = s.get(f"{BASE_URL}/api/admin/quizzes/export")
    assert r.status_code == 200
    names = [x["quiz"]["name_pt"] for x in r.json()["quizzes"]]
    assert "TEST_Transfer A" in names and "TEST_Transfer B" in names
    r2 = s.get(f"{BASE_URL}/api/admin/quizzes/export", params={"ids": f"{a},{b}"})
    assert r2.status_code == 200
    assert sorted(x["quiz"]["name_pt"] for x in r2.json()["quizzes"]) == ["TEST_Transfer A", "TEST_Transfer B"]
    assert r2.json()["question_count"] == 4


# Auth & 404
def test_export_auth_and_404(quizzes):
    a, _ = quizzes
    assert requests.get(f"{BASE_URL}/api/admin/quizzes/{a}/export").status_code == 401
    assert requests.get(f"{BASE_URL}/api/admin/quizzes/export").status_code == 401
    assert requests.post(f"{BASE_URL}/api/admin/quizzes/import",
                         files={"file": ("x.json", b"{}", "application/json")}).status_code == 401
    s = _login()
    assert s.get(f"{BASE_URL}/api/admin/quizzes/nope-xyz/export").status_code == 404


# Import round trip
def test_import_roundtrip(s, quizzes):
    a, _ = quizzes
    orig_q = _questions(s, a)
    orig_quiz = _quiz(s, a)
    exp = s.get(f"{BASE_URL}/api/admin/quizzes/{a}/export").content
    r = _import(s, exp)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["ok"] and len(d["created"]) == 1 and d["files_copied"] == 1 and d["files_failed"] == []
    new_id = d["created"][0]["id"]
    CREATED_QUIZ_IDS.append(new_id)
    assert new_id != a
    assert d["created"][0]["name_pt"] == "TEST_Transfer A (importado)"
    nq = _quiz(s, new_id)
    assert nq is not None and nq["active"] is False
    assert nq["name_en"] == "TEST_Transfer A_en (imported)"
    for k in ["type", "global_time_seconds", "penalty_seconds", "question_order", "icon",
              "price_eur", "price_gbp", "ranking_enabled", "ranking_top_n"]:
        assert nq.get(k) == orig_quiz.get(k), k
    new_q = _questions(s, new_id)
    assert [q["question_pt"] for q in new_q] == [q["question_pt"] for q in orig_q]
    assert not ({q["id"] for q in new_q} & {q["id"] for q in orig_q})
    for o, n in zip(orig_q, new_q):
        for k in ["question_en", "options_pt", "options_en", "correct_index"]:
            assert o.get(k) == n.get(k), k
    assert new_q[0]["image_path"] != IMG and new_q[0]["image_path"].startswith("natalmatico/")
    img = requests.get(f"{BASE_URL}/api/files/{new_q[0]['image_path']}")
    assert img.status_code == 200 and len(img.content) > 0
    # original untouched
    assert _questions(s, a) == orig_q
    after = _quiz(s, a)
    assert after["name_pt"] == "TEST_Transfer A" and after["active"] is True
    # import same file again -> second copy
    r2 = _import(s, exp)
    assert r2.status_code == 200
    id2 = r2.json()["created"][0]["id"]
    CREATED_QUIZ_IDS.append(id2)
    assert id2 not in (a, new_id)
    print("second name:", r2.json()["created"][0]["name_pt"])


# Multi import
def test_import_multi(s, quizzes):
    a, b = quizzes
    exp = s.get(f"{BASE_URL}/api/admin/quizzes/export", params={"ids": f"{a},{b}"}).content
    r = _import(s, exp)
    assert r.status_code == 200
    created = r.json()["created"]
    CREATED_QUIZ_IDS.extend(c["id"] for c in created)
    assert len(created) == 2 and all(c["questions"] == 2 for c in created)


# Invalid files
def test_import_invalid(s):
    r = _import(s, b"not json{")
    assert r.status_code == 400 and "inválido" in r.json()["detail"]
    r = _import(s, json.dumps({"format": "other", "quizzes": []}).encode())
    assert r.status_code == 400 and "inválido" in r.json()["detail"]
    r = _import(s, json.dumps({"format": "olimpiada-quiz-export", "version": 1, "quizzes": []}).encode())
    assert r.status_code == 400 and "não tem quizzes" in r.json()["detail"]
    r = _import(s, json.dumps({"format": "olimpiada-quiz-export", "version": 1, "quizzes": [{"quiz": {}}]}).encode())
    assert r.status_code == 400
