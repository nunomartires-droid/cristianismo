"""
Iteration 14 — Backend tests for:
- Ranking ties (competition ranking 1,2,2,4 + timed-out last + nationality field)
- Nationality on compete flow (start/submit/login result)
- Nationality in admin (credentials + results)
- Test Zone CRUD (generate / count / delete + diploma PDF)
- Bug-fix regression: POST /api/diploma/teacher/check returns configured BO message
"""
import os
import time
import uuid
import requests
import pytest

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
ADMIN_EMAIL = "admin@natalmatico.pt"
ADMIN_PASSWORD = "Natal2026!"


# -------------------- Fixtures --------------------

@pytest.fixture(scope="session")
def admin_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
               timeout=30)
    assert r.status_code == 200, f"Admin login failed: {r.status_code} {r.text}"
    return s


@pytest.fixture(scope="session")
def quiz_id(admin_session):
    """Create a fresh ZZ_TEST competition quiz with 2 simple questions."""
    suffix = uuid.uuid4().hex[:6]
    body = {
        "type": "competition",
        "name_pt": f"ZZ_TEST_ITER14_{suffix}",
        "name_en": f"ZZ_TEST_ITER14_{suffix}",
        "global_time_seconds": 120,
        "active": True,
    }
    r = admin_session.post(f"{BASE_URL}/api/admin/quizzes", json=body, timeout=20)
    assert r.status_code in (200, 201), f"create quiz: {r.status_code} {r.text}"
    qid = r.json()["id"]
    # Add 2 questions
    for i in range(2):
        admin_session.post(
            f"{BASE_URL}/api/admin/quizzes/{qid}/questions",
            json={
                "statement_pt": f"Q{i+1}?",
                "statement_en": f"Q{i+1}?",
                "options": ["A", "B", "C", "D"],
                "correct_index": 0,
                "order": i,
            }, timeout=20)
    yield qid
    # cleanup test users (in case) then the quiz
    admin_session.delete(f"{BASE_URL}/api/admin/test-users", params={"quiz_id": qid}, timeout=30)
    admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{qid}", timeout=30)


# -------------------- Test Zone (generate/count/delete) --------------------

class TestTestZone:
    def test_initial_count_zero(self, admin_session, quiz_id):
        r = admin_session.get(f"{BASE_URL}/api/admin/test-users/count",
                              params={"quiz_id": quiz_id})
        assert r.status_code == 200
        assert r.json()["count"] == 0

    def test_generate_test_users(self, admin_session, quiz_id):
        r = admin_session.post(f"{BASE_URL}/api/admin/test-users/generate",
                               json={"quiz_id": quiz_id, "count": 8,
                                     "min_seconds": 40, "max_seconds": 60,
                                     "nationality": "random"}, timeout=30)
        assert r.status_code == 200, r.text
        assert r.json()["created"] == 8

        # count endpoint reflects creation
        c = admin_session.get(f"{BASE_URL}/api/admin/test-users/count",
                              params={"quiz_id": quiz_id}).json()["count"]
        assert c == 8

    def test_test_users_appear_in_credentials_results_rankings(self, admin_session, quiz_id):
        creds = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/credentials").json()
        assert len([c for c in creds if c.get("is_test")]) == 8
        # Each credential has result_nationality (ISO alpha-2)
        for c in creds:
            assert "result_nationality" in c
            assert len(c["result_nationality"]) == 2

        res = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/results").json()
        assert len(res) >= 8
        assert all("nationality" in r for r in res)

        rk = requests.get(f"{BASE_URL}/api/rankings/{quiz_id}").json()
        assert len(rk) >= 8
        assert all("nationality" in row for row in rk)

    def test_test_user_diploma_pdf(self, admin_session, quiz_id):
        res = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/results").json()
        assert res, "no results to test diploma on"
        part_id = res[0]["id"] if "id" in res[0] else res[0].get("participation_id")
        # admin_results returns participations docs — check keys
        # Try /api/diploma/{participation_id}
        # Need to find participation_id key
        pid = res[0].get("id") or res[0].get("participation_id")
        assert pid, f"no participation id in result row: keys={list(res[0].keys())}"
        r = requests.get(f"{BASE_URL}/api/diploma/{pid}", timeout=60)
        assert r.status_code == 200, f"diploma fetch failed: {r.status_code} {r.text[:200]}"
        assert r.headers.get("content-type", "").startswith("application/pdf")
        assert r.content[:4] == b"%PDF"

    def test_delete_test_users_removes_all(self, admin_session, quiz_id):
        r = admin_session.delete(f"{BASE_URL}/api/admin/test-users",
                                 params={"quiz_id": quiz_id}, timeout=30)
        assert r.status_code == 200
        d = r.json()
        assert d["deleted_credentials"] == 8
        # All disappear
        assert admin_session.get(f"{BASE_URL}/api/admin/test-users/count",
                                 params={"quiz_id": quiz_id}).json()["count"] == 0
        assert admin_session.get(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/results").json() == []
        assert requests.get(f"{BASE_URL}/api/rankings/{quiz_id}").json() == []
        creds = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/credentials").json()
        assert [c for c in creds if c.get("is_test")] == []

    def test_generate_with_specific_country(self, admin_session, quiz_id):
        r = admin_session.post(f"{BASE_URL}/api/admin/test-users/generate",
                               json={"quiz_id": quiz_id, "count": 3,
                                     "min_seconds": 30, "max_seconds": 35,
                                     "nationality": "pt"}, timeout=30)
        assert r.status_code == 200
        creds = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{quiz_id}/credentials").json()
        nats = [c["result_nationality"] for c in creds if c.get("is_test")]
        assert nats and all(n == "pt" for n in nats), f"expected all 'pt' got {nats}"
        # cleanup
        admin_session.delete(f"{BASE_URL}/api/admin/test-users",
                             params={"quiz_id": quiz_id}, timeout=30)


# -------------------- Ranking ties (1,2,2,4) --------------------

class TestRankingTies:
    def test_competition_ranking_ties_and_timed_out_last(self, admin_session):
        """Create isolated quiz, insert participants with controlled final_seconds via test-user generation,
        but we need exact times — use direct submit via compete flow."""
        suffix = uuid.uuid4().hex[:6]
        r = admin_session.post(f"{BASE_URL}/api/admin/quizzes", json={
            "type": "competition",
            "name_pt": f"ZZ_TIES_{suffix}", "name_en": f"ZZ_TIES_{suffix}",
            "global_time_seconds": 300, "active": True,
        })
        assert r.status_code in (200, 201), r.text
        qid = r.json()["id"]
        try:
            admin_session.post(f"{BASE_URL}/api/admin/quizzes/{qid}/questions", json={
                "statement_pt": "Q?", "statement_en": "Q?",
                "options": ["A", "B", "C", "D"], "correct_index": 0, "order": 0,
            })
            # Create 4 credentials manually & submit with controlled times: 10, 20, 20, 30 + 1 timed-out
            times = [10.0, 20.0, 20.0, 30.0]
            for i, t in enumerate(times):
                cr = admin_session.post(f"{BASE_URL}/api/admin/credentials",
                                        json={"quiz_id": qid, "email": f"t{i}@x.com"}).json()
                cred = next(c for c in admin_session.get(
                    f"{BASE_URL}/api/admin/quizzes/{qid}/credentials").json() if c["id"] == cr["id"])
                start = requests.post(f"{BASE_URL}/api/play/compete/start", json={
                    "quiz_id": qid, "username": cred["username"], "password": cred["password"],
                    "name": f"P{i}", "school": "S", "nationality": "pt",
                }).json()
                requests.post(f"{BASE_URL}/api/play/submit", json={
                    "quiz_id": qid, "participant_id": start["participant_id"],
                    "resolution_seconds": t, "penalty_seconds": 0.0,
                    "wrong_attempts": 0, "correct_count": 1, "timed_out": False,
                })
            # timed-out
            cr = admin_session.post(f"{BASE_URL}/api/admin/credentials",
                                    json={"quiz_id": qid, "email": "tout@x.com"}).json()
            cred = next(c for c in admin_session.get(
                f"{BASE_URL}/api/admin/quizzes/{qid}/credentials").json() if c["id"] == cr["id"])
            start = requests.post(f"{BASE_URL}/api/play/compete/start", json={
                "quiz_id": qid, "username": cred["username"], "password": cred["password"],
                "name": "PTO", "school": "S", "nationality": "fr",
            }).json()
            requests.post(f"{BASE_URL}/api/play/submit", json={
                "quiz_id": qid, "participant_id": start["participant_id"],
                "resolution_seconds": 0.0, "penalty_seconds": 0.0,
                "wrong_attempts": 0, "correct_count": 0, "timed_out": True,
            })
            rk = requests.get(f"{BASE_URL}/api/rankings/{qid}").json()
            assert len(rk) == 5, f"expected 5 rows, got {len(rk)}: {rk}"
            # Competition ranking: positions 1,2,2,4,5(timed-out)
            positions = [r["position"] for r in rk]
            assert positions == [1, 2, 2, 4, 5], f"expected [1,2,2,4,5] got {positions}"
            assert rk[-1]["timed_out"] is True
            assert rk[-1]["final_seconds"] is None
            # All rows include nationality
            assert all("nationality" in r for r in rk)
            # First 4 are 'pt', last is 'fr'
            assert [r["nationality"] for r in rk[:4]] == ["pt"] * 4
            assert rk[4]["nationality"] == "fr"
        finally:
            admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{qid}")


# -------------------- Nationality on compete flow --------------------

class TestCompeteNationality:
    def test_nationality_persists_through_full_flow(self, admin_session):
        suffix = uuid.uuid4().hex[:6]
        r = admin_session.post(f"{BASE_URL}/api/admin/quizzes", json={
            "type": "competition",
            "name_pt": f"ZZ_NAT_{suffix}", "name_en": f"ZZ_NAT_{suffix}",
            "global_time_seconds": 300, "active": True,
        })
        qid = r.json()["id"]
        try:
            admin_session.post(f"{BASE_URL}/api/admin/quizzes/{qid}/questions", json={
                "statement_pt": "Q?", "statement_en": "Q?",
                "options": ["A", "B", "C", "D"], "correct_index": 0, "order": 0,
            })
            cr = admin_session.post(f"{BASE_URL}/api/admin/credentials",
                                    json={"quiz_id": qid, "email": "nat@x.com"}).json()
            cred = next(c for c in admin_session.get(
                f"{BASE_URL}/api/admin/quizzes/{qid}/credentials").json() if c["id"] == cr["id"])
            # Start with nationality
            start = requests.post(f"{BASE_URL}/api/play/compete/start", json={
                "quiz_id": qid, "username": cred["username"], "password": cred["password"],
                "name": "Maria", "school": "Esc", "nationality": "br",
            })
            assert start.status_code == 200, start.text
            pid = start.json()["participant_id"]
            # Submit
            sub = requests.post(f"{BASE_URL}/api/play/submit", json={
                "quiz_id": qid, "participant_id": pid,
                "resolution_seconds": 12.5, "penalty_seconds": 0.0,
                "wrong_attempts": 0, "correct_count": 1, "timed_out": False,
            })
            assert sub.status_code == 200, sub.text
            assert sub.json().get("nationality") == "br"
            # Re-login: result payload should carry nationality
            again = requests.post(f"{BASE_URL}/api/play/compete/login", json={
                "quiz_id": qid, "username": cred["username"], "password": cred["password"],
            })
            assert again.status_code == 200, again.text
            d = again.json()
            assert d["already_used"] is True
            assert d["result"]["nationality"] == "br"
            # Admin credentials includes result_nationality
            creds_now = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{qid}/credentials").json()
            used = next(c for c in creds_now if c["id"] == cr["id"])
            assert used["result_nationality"] == "br"
            # Admin results includes nationality
            res = admin_session.get(f"{BASE_URL}/api/admin/quizzes/{qid}/results").json()
            assert res[0]["nationality"] == "br"
            # Rankings includes nationality
            rk = requests.get(f"{BASE_URL}/api/rankings/{qid}").json()
            assert rk[0]["nationality"] == "br"
        finally:
            admin_session.delete(f"{BASE_URL}/api/admin/quizzes/{qid}")


# -------------------- BUG-FIX: teacher/check returns configured BO message --------------------

class TestTeacherDiplomaCheckMessage:
    def test_unavailable_returns_403_with_configured_message(self, admin_session):
        # Save current settings
        cur = admin_session.get(f"{BASE_URL}/api/admin/settings").json()
        prev_avail = cur.get("diplomas_available", True)
        prev_pt = cur.get("diploma_unavailable_message_pt", "")
        prev_en = cur.get("diploma_unavailable_message_en", "")
        tag = uuid.uuid4().hex[:6]
        pt_msg = f"ZZ_TEST PT msg {tag}"
        en_msg = f"ZZ_TEST EN msg {tag}"
        try:
            r = admin_session.put(f"{BASE_URL}/api/admin/settings", json={
                "diplomas_available": False,
                "diploma_unavailable_message_pt": pt_msg,
                "diploma_unavailable_message_en": en_msg,
            })
            assert r.status_code == 200, r.text
            # PT branch
            r_pt = requests.post(f"{BASE_URL}/api/diploma/teacher/check?lang=pt",
                                 json={"email": "any@teacher.com"})
            assert r_pt.status_code == 403, r_pt.text
            assert r_pt.json().get("detail") == pt_msg
            # EN branch
            r_en = requests.post(f"{BASE_URL}/api/diploma/teacher/check?lang=en",
                                 json={"email": "any@teacher.com"})
            assert r_en.status_code == 403
            assert r_en.json().get("detail") == en_msg
        finally:
            admin_session.put(f"{BASE_URL}/api/admin/settings", json={
                "diplomas_available": prev_avail,
                "diploma_unavailable_message_pt": prev_pt,
                "diploma_unavailable_message_en": prev_en,
            })
