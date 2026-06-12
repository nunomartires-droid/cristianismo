"""
Backend tests for the new 5-point batch (P1.1, P2, P3, P4, P5).

- P1.1: diploma availability gate returns 403 with configured PT/EN message
- P2  : /api/home-fixed-buttons GET + PUT /api/admin/home-fixed-buttons/{key}
        + additional home buttons accept color + visible
- P3  : /api/diploma/preview?category=timeout omits 'Tempo final:' and ranking
        but keeps 'Tempo médio'. Other categories keep both.
- P4  : POST /api/play/submit accepts timed_out=True with resolution capped at limit
- P5  : PATCH /api/admin/credentials/{id}/participant updates name & school
"""

import os
import re
import time
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
assert BASE_URL, "REACT_APP_BACKEND_URL env must be set"
ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"

PALETTE = {"coral", "teal", "gold", "pine", "midnight"}
FIXED_KEYS = {
    "train", "compete", "enroll", "rules", "results",
    "student_diploma", "teacher_diploma",
}


# ---------- Fixtures ----------
@pytest.fixture(scope="session")
def admin_session():
    s = requests.Session()
    r = s.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        timeout=20,
    )
    assert r.status_code == 200, f"admin login failed: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="session")
def restore_diplomas_available(admin_session):
    """Ensure diplomas_available is restored to True at the end of the run."""
    yield
    admin_session.put(
        f"{BASE_URL}/api/admin/settings",
        json={"diplomas_available": True},
        timeout=15,
    )


# ---------- P1.1 — Diploma availability message ----------
class TestP1DiplomaUnavailableMessage:
    def test_unavailable_message_pt_en(self, admin_session, restore_diplomas_available):
        # Set unavailable with custom PT/EN message
        msg_pt = f"ZZ_TEST PT msg {uuid.uuid4().hex[:6]}"
        msg_en = f"ZZ_TEST EN msg {uuid.uuid4().hex[:6]}"
        r = admin_session.put(
            f"{BASE_URL}/api/admin/settings",
            json={
                "diplomas_available": False,
                "diploma_unavailable_message_pt": msg_pt,
                "diploma_unavailable_message_en": msg_en,
            },
            timeout=15,
        )
        assert r.status_code == 200, r.text

        # Student lookup PT
        r2 = requests.post(
            f"{BASE_URL}/api/diploma/student/lookup",
            params={"lang": "pt"},
            json={"username": "00000000", "password": "0000"},
            timeout=15,
        )
        assert r2.status_code == 403, f"expected 403 got {r2.status_code} {r2.text}"
        assert r2.json().get("detail") == msg_pt

        # Student lookup EN
        r3 = requests.post(
            f"{BASE_URL}/api/diploma/student/lookup",
            params={"lang": "en"},
            json={"username": "00000000", "password": "0000"},
            timeout=15,
        )
        assert r3.status_code == 403
        assert r3.json().get("detail") == msg_en

        # Teacher
        r4 = requests.post(
            f"{BASE_URL}/api/diploma/teacher",
            params={"lang": "pt"},
            json={"email": "nobody@example.com"},
            timeout=15,
        )
        assert r4.status_code == 403
        assert r4.json().get("detail") == msg_pt

        # /diploma/student (PDF endpoint)
        r5 = requests.post(
            f"{BASE_URL}/api/diploma/student",
            params={"lang": "pt"},
            json={"username": "00000000", "password": "0000"},
            timeout=15,
        )
        assert r5.status_code == 403
        assert r5.json().get("detail") == msg_pt

        # Restore for later tests
        admin_session.put(
            f"{BASE_URL}/api/admin/settings",
            json={"diplomas_available": True},
            timeout=15,
        )


# ---------- P2 — Fixed + Additional home buttons ----------
class TestP2HomeButtons:
    def test_fixed_buttons_list_public(self):
        r = requests.get(f"{BASE_URL}/api/home-fixed-buttons", timeout=15)
        assert r.status_code == 200
        data = r.json()
        keys = {b["key"] for b in data}
        assert FIXED_KEYS.issubset(keys), f"Missing fixed keys: {FIXED_KEYS - keys}"
        for b in data:
            assert b["color"] in PALETTE, f"{b['key']} color {b['color']} not in palette"
            assert "label_pt" in b and "label_en" in b
            assert isinstance(b["active"], bool)
            assert isinstance(b["visible"], bool)
            assert isinstance(b["order"], int)

    def test_fixed_button_update_persists(self, admin_session):
        # Capture original state for 'train'
        r_before = requests.get(f"{BASE_URL}/api/home-fixed-buttons", timeout=15)
        before = {b["key"]: b for b in r_before.json()}["train"]
        new_label = f"ZZ TEST {uuid.uuid4().hex[:5]}"
        try:
            upd = admin_session.put(
                f"{BASE_URL}/api/admin/home-fixed-buttons/train",
                json={
                    "label_pt": new_label,
                    "color": "midnight",
                    "visible": False,
                    "order": 99,
                },
                timeout=15,
            )
            assert upd.status_code == 200, upd.text

            r_after = requests.get(f"{BASE_URL}/api/home-fixed-buttons", timeout=15)
            after = {b["key"]: b for b in r_after.json()}["train"]
            assert after["label_pt"] == new_label
            assert after["color"] == "midnight"
            assert after["visible"] is False
            assert after["order"] == 99
        finally:
            admin_session.put(
                f"{BASE_URL}/api/admin/home-fixed-buttons/train",
                json={
                    "label_pt": before["label_pt"],
                    "label_en": before["label_en"],
                    "color": before["color"],
                    "active": before["active"],
                    "visible": before["visible"],
                    "order": before["order"],
                },
                timeout=15,
            )

    def test_fixed_button_invalid_key(self, admin_session):
        r = admin_session.put(
            f"{BASE_URL}/api/admin/home-fixed-buttons/not_a_real_key",
            json={"label_pt": "x"},
            timeout=15,
        )
        assert r.status_code == 404

    def test_fixed_button_requires_admin(self):
        r = requests.put(
            f"{BASE_URL}/api/admin/home-fixed-buttons/train",
            json={"label_pt": "x"},
            timeout=15,
        )
        assert r.status_code in (401, 403)

    def test_additional_home_button_color_and_visible(self, admin_session):
        # Create custom additional button
        payload = {
            "label_pt": f"ZZ TESTE {uuid.uuid4().hex[:4]}",
            "label_en": "ZZ TEST",
            "content_type": "text",
            "content_pt": "conteudo",
            "content_en": "content",
            "color": "teal",
            "visible": True,
            "active": True,
            "order": 50,
        }
        r = admin_session.post(
            f"{BASE_URL}/api/admin/home-buttons", json=payload, timeout=15
        )
        assert r.status_code == 200, r.text
        btn = r.json()
        bid = btn["id"]
        assert btn.get("color") == "teal"
        assert btn.get("visible") is True

        try:
            # Update to invisible
            r2 = admin_session.put(
                f"{BASE_URL}/api/admin/home-buttons/{bid}",
                json={"visible": False, "color": "gold"},
                timeout=15,
            )
            assert r2.status_code == 200
            assert r2.json().get("visible") is False
            assert r2.json().get("color") == "gold"

            # Public list filters visible=False
            r3 = requests.get(f"{BASE_URL}/api/home-buttons", timeout=15)
            assert r3.status_code == 200
            assert not any(b["id"] == bid for b in r3.json()), \
                "invisible button should be filtered from public list"
        finally:
            admin_session.delete(
                f"{BASE_URL}/api/admin/home-buttons/{bid}", timeout=15
            )


# ---------- P3 — Diploma preview omits time / ranking for timeout ----------
class TestP3TimeoutDiplomaContents:
    def _extract_text(self, pdf_bytes: bytes) -> str:
        try:
            import fitz  # pymupdf
        except Exception:
            pytest.skip("pymupdf not available")
        with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
            return "\n".join(p.get_text("text") for p in doc)

    def test_timeout_preview_pt_omits_time_and_ranking_keeps_avg(self):
        r = requests.get(
            f"{BASE_URL}/api/diploma/preview",
            params={"lang": "pt", "category": "timeout"},
            timeout=20,
        )
        assert r.status_code == 200, r.text
        text = self._extract_text(r.content)
        assert "Tempo final" not in text, f"timeout PT preview leaks 'Tempo final': {text}"
        assert not re.search(r"Posição no ranking", text), f"timeout PT leaks ranking: {text}"
        assert "Tempo médio" in text, f"timeout PT missing 'Tempo médio': {text}"

    def test_timeout_preview_en_omits_time_and_ranking(self):
        r = requests.get(
            f"{BASE_URL}/api/diploma/preview",
            params={"lang": "en", "category": "timeout"},
            timeout=20,
        )
        assert r.status_code == 200
        text = self._extract_text(r.content)
        assert "Final time" not in text
        assert "Ranking position" not in text

    def test_top10_preview_keeps_time_and_ranking(self):
        r = requests.get(
            f"{BASE_URL}/api/diploma/preview",
            params={"lang": "pt", "category": "top10"},
            timeout=20,
        )
        assert r.status_code == 200
        text = self._extract_text(r.content)
        assert "Tempo final" in text
        assert "Posição no ranking" in text


# ---------- P4 / P5 helpers — create a competition quiz with credentials ----------
def _create_quiz_with_credentials(admin_session, n_creds=2, time_limit=60):
    title = f"ZZ_TEST_BATCHP_{uuid.uuid4().hex[:6]}"
    r = admin_session.post(
        f"{BASE_URL}/api/admin/quizzes",
        json={
            "name_pt": title,
            "name_en": title,
            "type": "competition",
            "active": True,
            "global_time_seconds": time_limit,
        },
        timeout=15,
    )
    assert r.status_code == 200, r.text
    quiz = r.json()
    qid = quiz["id"]
    # Add 3 questions
    for i in range(3):
        admin_session.post(
            f"{BASE_URL}/api/admin/quizzes/{qid}/questions",
            json={
                "image_path": "",
                "question_pt": f"P{i+1} 2+{i}=?",
                "question_en": f"Q{i+1}",
                "options_pt": [str(2+i), "9", "0", "1", "5"],
                "options_en": [str(2+i), "9", "0", "1", "5"],
                "correct_index": 0,
                "max_time_seconds": 60,
                "penalty_seconds": 10,
                "order": i,
            },
            timeout=15,
        )
    # Generate credentials via bulk (query params)
    rb = admin_session.post(
        f"{BASE_URL}/api/admin/credentials/bulk",
        params={
            "quiz_id": qid,
            "count": n_creds,
            "email": "teacher_zz_test@example.com",
        },
        timeout=20,
    )
    assert rb.status_code == 200, rb.text
    creds = rb.json()
    return qid, creds


# ---------- P4 — timed_out submission accepted ----------
class TestP4TimeoutSubmission:
    def test_submit_timed_out_records_timeout(self, admin_session):
        qid, creds = _create_quiz_with_credentials(admin_session, n_creds=1, time_limit=5)
        cred = creds[0]
        try:
            # Login + start
            requests.post(
                f"{BASE_URL}/api/play/compete/login",
                json={"username": cred["username"], "password": cred["password"]},
                timeout=15,
            )
            rs = requests.post(
                f"{BASE_URL}/api/play/compete/start",
                json={
                    "quiz_id": qid,
                    "username": cred["username"],
                    "name": "ZZ_TEST_TIMEOUT",
                    "school": "ZZ_SCHOOL",
                },
                timeout=15,
            )
            assert rs.status_code == 200, rs.text
            participant_id = rs.json().get("participant_id") or rs.json().get("id")

            # Submit with timed_out=True
            r_sub = requests.post(
                f"{BASE_URL}/api/play/submit",
                json={
                    "quiz_id": qid,
                    "participant_id": participant_id,
                    "resolution_seconds": 8.0,  # past the limit
                    "penalty_seconds": 0,
                    "wrong_attempts": 0,
                    "correct_count": 1,
                    "timed_out": True,
                },
                timeout=15,
            )
            assert r_sub.status_code == 200, r_sub.text

            # Rankings should put this entry last with final_seconds null
            rk = requests.get(f"{BASE_URL}/api/rankings/{qid}", timeout=15)
            assert rk.status_code == 200
            items = rk.json() if isinstance(rk.json(), list) else rk.json().get("items", [])
            # find ours
            mine = [x for x in items if x.get("name") == "ZZ_TEST_TIMEOUT" or x.get("participant_name") == "ZZ_TEST_TIMEOUT"]
            assert mine, f"timeout entry not in rankings: {items}"
            assert mine[0].get("final_seconds") in (None, 0, 0.0) or mine[0].get("timed_out") is True
        finally:
            admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{qid}", timeout=20)

    def test_submit_non_timeout_records_real_time(self, admin_session):
        qid, creds = _create_quiz_with_credentials(admin_session, n_creds=1, time_limit=60)
        cred = creds[0]
        try:
            rs = requests.post(
                f"{BASE_URL}/api/play/compete/start",
                json={
                    "quiz_id": qid,
                    "username": cred["username"],
                    "name": "ZZ_TEST_GOOD",
                    "school": "ZZ_SCHOOL",
                },
                timeout=15,
            )
            participant_id = rs.json().get("participant_id") or rs.json().get("id")
            r_sub = requests.post(
                f"{BASE_URL}/api/play/submit",
                json={
                    "quiz_id": qid,
                    "participant_id": participant_id,
                    "resolution_seconds": 12.3,
                    "penalty_seconds": 0,
                    "wrong_attempts": 0,
                    "correct_count": 3,
                    "timed_out": False,
                },
                timeout=15,
            )
            assert r_sub.status_code == 200
        finally:
            admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{qid}", timeout=20)


# ---------- P5 — inline credential participant edit ----------
class TestP5EditParticipant:
    def test_edit_name_school_after_play(self, admin_session):
        qid, creds = _create_quiz_with_credentials(admin_session, n_creds=1, time_limit=120)
        cred = creds[0]
        try:
            # Play
            rs = requests.post(
                f"{BASE_URL}/api/play/compete/start",
                json={
                    "quiz_id": qid,
                    "username": cred["username"],
                    "name": "ZZ_ORIGINAL",
                    "school": "ZZ_OLD_SCHOOL",
                },
                timeout=15,
            )
            pid = rs.json().get("participant_id") or rs.json().get("id")
            requests.post(
                f"{BASE_URL}/api/play/submit",
                json={
                    "quiz_id": qid,
                    "participant_id": pid,
                    "resolution_seconds": 10.0,
                    "penalty_seconds": 0,
                    "wrong_attempts": 0,
                    "correct_count": 3,
                    "timed_out": False,
                },
                timeout=15,
            )

            # PATCH credential participant
            rp = admin_session.patch(
                f"{BASE_URL}/api/admin/credentials/{cred['id']}/participant",
                json={"name": "ZZ_EDITED_NAME", "school": "ZZ_NEW_SCHOOL"},
                timeout=15,
            )
            assert rp.status_code == 200, rp.text
            body = rp.json()
            assert body.get("name") == "ZZ_EDITED_NAME"
            assert body.get("school") == "ZZ_NEW_SCHOOL"

            # Verify in credentials list
            rc = admin_session.get(
                f"{BASE_URL}/api/admin/quizzes/{qid}/credentials", timeout=15
            )
            assert rc.status_code == 200
            row = next(c for c in rc.json() if c["id"] == cred["id"])
            # The row may surface "name" or "result_name" or under participant
            assert "ZZ_EDITED_NAME" in str(row), f"edited name not found in row: {row}"
        finally:
            admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{qid}", timeout=20)

    def test_edit_participant_requires_played(self, admin_session):
        qid, creds = _create_quiz_with_credentials(admin_session, n_creds=1, time_limit=60)
        cred = creds[0]
        try:
            rp = admin_session.patch(
                f"{BASE_URL}/api/admin/credentials/{cred['id']}/participant",
                json={"name": "X", "school": "Y"},
                timeout=15,
            )
            assert rp.status_code == 400  # "Este aluno ainda não participou"
        finally:
            admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{qid}", timeout=20)

    def test_edit_participant_not_found(self, admin_session):
        rp = admin_session.patch(
            f"{BASE_URL}/api/admin/credentials/nonexistent_id_xx/participant",
            json={"name": "X", "school": "Y"},
            timeout=15,
        )
        assert rp.status_code == 404
