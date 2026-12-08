# Quiz import: original NATALMÁTICO format (kind:'quizzes'/'quiz') + regression of own format - iter54
import io
import json
import os

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
USER_FILE = "/root/olimp/natq.json"
KEEP_ID = "62a3abf4-a893-4dd5-b364-d4b7b6f8526c"
CREATED = []


@pytest.fixture(scope="module")
def s():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@natalmatico.pt", "password": "Natal2026!"})
    if r.status_code != 200:
        pytest.skip("admin login failed")
    d = r.json()
    s.headers["Authorization"] = f"Bearer {d.get('token') or d.get('access_token')}"
    yield s
    for qid in CREATED:
        assert qid != KEEP_ID
        r = s.delete(f"{BASE_URL}/api/admin/quizzes/{qid}/purge")
        print("purge", qid, r.status_code)


def _imp(s, data: bytes, name="f.json"):
    return s.post(f"{BASE_URL}/api/admin/quizzes/import",
                  files={"file": (name, io.BytesIO(data), "application/json")}, timeout=180)


# User file (59MB, original site format)
def test_import_user_file(s):
    with open(USER_FILE, "rb") as f:
        r = _imp(s, f.read(), "natalmatico-quiz-2026-12-08.json")
    assert r.status_code == 200, r.text[:500]
    d = r.json()
    for c in d["created"]:
        CREATED.append(c["id"])
    assert d["ok"] is True
    assert len(d["created"]) == 1
    c = d["created"][0]
    assert c["questions"] == 21
    assert c["name_pt"].startswith("zzz cristianismo (importado")
    assert d["files_copied"] == 21
    assert d["files_failed"] == []
    # verify persisted
    qs = s.get(f"{BASE_URL}/api/admin/quizzes/{c['id']}/questions")
    assert qs.status_code == 200
    lst = qs.json()
    assert len(lst) == 21
    assert any("anjo Gabriel" in (q.get("question_pt") or "") for q in lst)
    imgs = [q.get("image_path") for q in lst if q.get("image_path")]
    assert imgs, "no images on imported questions"
    # images are rewritten to new paths and served
    src = json.load(open(USER_FILE))
    assert not (set(imgs) & set(src["files"].keys())), "image paths not rewritten"
    for p in imgs[:3]:
        fr = requests.get(f"{BASE_URL}/api/files/{p}", timeout=60)
        assert fr.status_code == 200 and len(fr.content) > 100
    # inactive
    qz = s.get(f"{BASE_URL}/api/admin/quizzes").json()
    qz = qz if isinstance(qz, list) else qz.get("quizzes", [])
    me = [q for q in qz if q["id"] == c["id"]][0]
    assert me["active"] is False
    # keep-quiz untouched
    assert any(q["id"] == KEEP_ID for q in qz)


# Single-quiz minimal file
def test_import_single_quiz(s):
    body = {"kind": "quiz", "version": 1,
            "quiz": {"name_pt": "TEST_single", "name_en": "x", "type": "training"},
            "questions": [{"question_pt": "a", "question_en": "a", "options_pt": ["a", "b", "", "", ""],
                           "options_en": ["a", "b", "", "", ""], "correct_index": 0}]}
    r = _imp(s, json.dumps(body).encode())
    assert r.status_code == 200, r.text
    d = r.json()
    for c in d["created"]:
        CREATED.append(c["id"])
    assert d["created"][0]["questions"] == 1
    assert d["created"][0]["name_pt"].startswith("TEST_single")
    assert d["files_copied"] == 0


@pytest.mark.parametrize("body", [{"kind": "other"}, {"format": "x"}, [1, 2], {"kind": "quizzes", "quizzes": "x"}])
def test_import_invalid(s, body):
    r = _imp(s, json.dumps(body).encode())
    assert r.status_code == 400, r.text


def test_import_not_json(s):
    assert _imp(s, b"not json").status_code == 400


def test_import_empty_quizzes(s):
    r = _imp(s, json.dumps({"kind": "quizzes", "quizzes": []}).encode())
    assert r.status_code == 400


# Regression: export own quiz -> import back
def test_roundtrip_own_format(s):
    r = s.post(f"{BASE_URL}/api/admin/quizzes", json={"name_pt": "TEST_rt54", "name_en": "TEST_rt54", "type": "training"})
    assert r.status_code == 200, r.text
    qid = r.json()["id"]
    CREATED.append(qid)
    rq = s.post(f"{BASE_URL}/api/admin/quizzes/{qid}/questions", json={
        "image_path": "", "question_pt": "TEST_q", "question_en": "TEST_q", "options_pt": ["a", "b", "c", "d", "e"],
        "options_en": ["a", "b", "c", "d", "e"], "correct_index": 2})
    assert rq.status_code == 200, rq.text
    ex = s.get(f"{BASE_URL}/api/admin/quizzes/{qid}/export")
    assert ex.status_code == 200
    assert ex.json()["format"] == "olimpiada-quiz-export"
    r = _imp(s, ex.content)
    assert r.status_code == 200, r.text
    d = r.json()
    for c in d["created"]:
        CREATED.append(c["id"])
    assert d["created"][0]["name_pt"] == "TEST_rt54 (importado)"
    assert d["created"][0]["questions"] == 1
    qs = s.get(f"{BASE_URL}/api/admin/quizzes/{d['created'][0]['id']}/questions").json()
    assert qs[0]["question_pt"] == "TEST_q" and qs[0]["correct_index"] == 2
