# Quiz delete clean-up (delete-preview / purge) + bulk activate/deactivate/delete - iter51
import io
import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
SITE_IMG = "natalmatico/images/b0638c30-713e-4273-8992-d699977ddbb9.png"
QUIZZES, QUESTIONS = [], []
PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
       b"\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")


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
    sess = _login()
    yield sess
    for q in QUIZZES:
        sess.delete(f"{BASE_URL}/api/admin/quizzes/{q}")
    for q in QUESTIONS:
        sess.delete(f"{BASE_URL}/api/admin/questions/{q}")


def _upload(s):
    r = s.post(f"{BASE_URL}/api/admin/upload",
               files={"file": (f"TEST_{uuid.uuid4().hex}.png", io.BytesIO(PNG + uuid.uuid4().bytes), "image/png")})
    assert r.status_code == 200, r.text
    return r.json()["path"]


def _quiz(s, name, active=True):
    r = s.post(f"{BASE_URL}/api/admin/quizzes", json={"name_pt": name, "name_en": name, "type": "competition",
                                                       "active": active, "global_time_seconds": 300})
    assert r.status_code == 200, r.text
    QUIZZES.append(r.json()["id"])
    return r.json()["id"]


def _question(s, quiz_id, img=""):
    r = s.post(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/questions", json={
        "image_path": img, "question_pt": "TEST_q", "question_en": "TEST_q",
        "options_pt": ["a", "b"], "options_en": ["A", "B"], "correct_index": 0})
    assert r.status_code == 200, r.text
    QUESTIONS.append(r.json()["id"])
    return r.json()["id"]


def _archive_ids(s):
    return {q["id"] for q in s.get(f"{BASE_URL}/api/admin/questions").json()}


def _quizzes(s):
    return {q["id"]: q for q in s.get(f"{BASE_URL}/api/admin/quizzes").json()}


@pytest.fixture(scope="module")
def setup(s):
    img_excl = _upload(s)
    img_shared_q = _upload(s)
    a = _quiz(s, "TEST_Bulk A")
    b = _quiz(s, "TEST_Bulk B")
    q_excl = _question(s, a, img_excl)        # exclusive question + exclusive image
    q_site = _question(s, a, SITE_IMG)       # exclusive question, image used in settings
    q_shared = _question(s, a, img_shared_q)  # shared with quiz B
    r = s.post(f"{BASE_URL}/api/admin/quizzes/{b}/questions/add-existing", json={"question_id": q_shared})
    assert r.status_code == 200, r.text
    return dict(a=a, b=b, q_excl=q_excl, q_site=q_site, q_shared=q_shared,
                img_excl=img_excl, img_shared_q=img_shared_q)


def test_preview(s, setup):
    r = s.get(f"{BASE_URL}/api/admin/quizzes/{setup['a']}/delete-preview")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d == {"questions_total": 3, "questions_exclusive": 2, "questions_shared": 1, "files_exclusive": 1}


def test_preview_404(s):
    assert s.get(f"{BASE_URL}/api/admin/quizzes/nope-{uuid.uuid4()}/delete-preview").status_code == 404


def test_purge(s, setup):
    # don't fetch img_excl before (in-process cache) — fetch after
    r = s.delete(f"{BASE_URL}/api/admin/quizzes/{setup['a']}/purge")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["questions_deleted"] == 2 and d["files_deleted"] == 1
    assert setup["a"] not in _quizzes(s)
    arch = _archive_ids(s)
    assert setup["q_excl"] not in arch and setup["q_site"] not in arch
    assert setup["q_shared"] in arch
    bq = [x["id"] for x in s.get(f"{BASE_URL}/api/admin/quizzes/{setup['b']}/questions").json()]
    assert setup["q_shared"] in bq
    assert requests.get(f"{BASE_URL}/api/files/{setup['img_excl']}").status_code == 404
    assert requests.get(f"{BASE_URL}/api/files/{setup['img_shared_q']}").status_code == 200
    assert requests.get(f"{BASE_URL}/api/files/{SITE_IMG}").status_code == 200


def test_purge_404(s):
    assert s.delete(f"{BASE_URL}/api/admin/quizzes/nope-{uuid.uuid4()}/purge").status_code == 404


def test_purge_file_cached_before(s):
    """Image fetched (cached in-process) before purge should still become unavailable."""
    img = _upload(s)
    c = _quiz(s, "TEST_Bulk Cache")
    _question(s, c, img)
    assert requests.get(f"{BASE_URL}/api/files/{img}").status_code == 200
    r = s.delete(f"{BASE_URL}/api/admin/quizzes/{c}/purge")
    assert r.json()["files_deleted"] == 1
    code = requests.get(f"{BASE_URL}/api/files/{img}", headers={"Cache-Control": "no-cache"}).status_code
    assert code == 404, f"deleted image still served ({code}) - in-process cache not invalidated"


def test_normal_delete_keeps_questions(s):
    c = _quiz(s, "TEST_Bulk Normal")
    qid = _question(s, c)
    assert s.delete(f"{BASE_URL}/api/admin/quizzes/{c}").status_code == 200
    assert c not in _quizzes(s)
    assert qid in _archive_ids(s)


def test_bulk_activate_deactivate(s):
    x, y = _quiz(s, "TEST_Bulk X", active=False), _quiz(s, "TEST_Bulk Y", active=False)
    r = s.post(f"{BASE_URL}/api/admin/quizzes/bulk", json={"ids": [x, y], "action": "activate"})
    assert r.status_code == 200 and r.json()["updated"] == 2
    qs = _quizzes(s)
    assert qs[x]["active"] is True and qs[y]["active"] is True
    r = s.post(f"{BASE_URL}/api/admin/quizzes/bulk", json={"ids": [x, y], "action": "deactivate"})
    assert r.status_code == 200 and r.json()["updated"] == 2
    qs = _quizzes(s)
    assert qs[x]["active"] is False and qs[y]["active"] is False


def test_bulk_invalid(s):
    x = _quiz(s, "TEST_Bulk Inv")
    assert s.post(f"{BASE_URL}/api/admin/quizzes/bulk", json={"ids": [x], "action": "explode"}).status_code == 400
    assert s.post(f"{BASE_URL}/api/admin/quizzes/bulk", json={"ids": [], "action": "activate"}).status_code == 400
    assert x in _quizzes(s)


def test_bulk_requires_admin():
    r = requests.post(f"{BASE_URL}/api/admin/quizzes/bulk", json={"ids": ["x"], "action": "activate"})
    assert r.status_code in (401, 403)


def test_bulk_delete_no_purge(s):
    x, y = _quiz(s, "TEST_Bulk D1"), _quiz(s, "TEST_Bulk D2")
    qx = _question(s, x)
    r = s.post(f"{BASE_URL}/api/admin/quizzes/bulk", json={"ids": [x, y], "action": "delete", "purge": False})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["deleted"] == 2 and d["questions_deleted"] == 0
    qs = _quizzes(s)
    assert x not in qs and y not in qs
    assert qx in _archive_ids(s)


def test_bulk_delete_purge(s):
    img = _upload(s)
    x, y, z = _quiz(s, "TEST_Bulk P1"), _quiz(s, "TEST_Bulk P2"), _quiz(s, "TEST_Bulk P3 keep")
    q_xy = _question(s, x, img)  # shared between x and y only -> exclusive to the deleted set
    s.post(f"{BASE_URL}/api/admin/quizzes/{y}/questions/add-existing", json={"question_id": q_xy})
    q_xz = _question(s, x)       # shared with z (kept)
    s.post(f"{BASE_URL}/api/admin/quizzes/{z}/questions/add-existing", json={"question_id": q_xz})
    r = s.post(f"{BASE_URL}/api/admin/quizzes/bulk", json={"ids": [x, y], "action": "delete", "purge": True})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["deleted"] == 2 and d["questions_deleted"] == 1 and d["files_deleted"] == 1
    arch = _archive_ids(s)
    assert q_xy not in arch and q_xz in arch
    assert requests.get(f"{BASE_URL}/api/files/{img}").status_code == 404
    assert requests.get(f"{BASE_URL}/api/files/{SITE_IMG}").status_code == 200
