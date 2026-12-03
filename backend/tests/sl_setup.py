# Helper: setup for Segunda Vida UI test (create credential, inspect SL quiz)
import os, sys, json, requests
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") if os.environ.get("REACT_APP_BACKEND_URL") else open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/")
s = requests.Session()
r = s.post(f"{BASE}/api/auth/login", json={"email": "admin@natalmatico.pt", "password": "Natal2026!"})
s.headers["Authorization"] = f"Bearer {r.json()['token']}"
COMP = "cf381c2a-787f-42b5-8952-f6e8feb84edb"
cmd = sys.argv[1] if len(sys.argv) > 1 else "info"
qs = s.get(f"{BASE}/api/admin/quizzes").json()
sl = [q for q in qs if q.get("type") == "second_life"]
if cmd == "info":
    for q in sl:
        qq = s.get(f"{BASE}/api/admin/quizzes/{q['id']}/questions").json()
        print("SL", q["id"], q["name_pt"], q.get("active"), "questions:", len(qq), q.get("global_time_seconds"))
    print("public all:", [q["name_pt"] for q in s.get(f"{BASE}/api/quizzes").json() if q.get("type") == "second_life"])
    creds = s.get(f"{BASE}/api/admin/quizzes/{COMP}/credentials").json()
    items = creds if isinstance(creds, list) else creds.get("items", creds)
    print("creds count", len(items))
    for c in items:
        if "t@t.pt" in str(c.get("email")) or "TEST" in str(c.get("username")):
            print(json.dumps({k: c.get(k) for k in ("id", "username", "password", "email", "used", "second_life_quiz_id")}))
elif cmd == "create":
    r = s.post(f"{BASE}/api/admin/credentials", json={"quiz_id": COMP, "email": "t@t.pt", "username": sys.argv[2], "password": "4321"})
    print(r.status_code, r.text[:400])
elif cmd == "delete":
    r = s.delete(f"{BASE}/api/admin/credentials/{sys.argv[2]}")
    print(r.status_code, r.text[:200])
elif cmd == "results":
    for it in s.get(f"{BASE}/api/admin/quizzes/{sys.argv[2] if len(sys.argv)>2 else COMP}/results").json():
        if "TEST" in str(it.get("username")) or "TEST" in str(it.get("participant_name")):
            print(json.dumps({k: it.get(k) for k in ("id", "username", "participant_name", "final_seconds", "second_life", "played_quiz_id", "abandoned")}))
elif cmd == "history":
    print(s.get(f"{BASE}/api/admin/second-life/history", params={"quiz_id": COMP, "username": sys.argv[2]}).json())
if cmd == "addq":
    qq = s.get(f"{BASE}/api/admin/quizzes/{COMP}/questions").json()
    print(len(qq)); print(json.dumps(qq[0], ensure_ascii=False)[:1200])
    r = s.post(f"{BASE}/api/admin/quizzes/{sl[0]['id']}/questions/add-existing", json={"question_id": qq[0]["id"]})
    print(r.status_code, r.text)
if cmd == "newq":
    sid = sl[0]["id"]
    r = s.post(f"{BASE}/api/admin/quizzes/{sid}/questions", json={"image_path": "", "question_pt": "TEST_SV 2+2?", "question_en": "TEST_SV 2+2?", "options_pt": ["3","4","5","6",""], "options_en": ["3","4","5","6",""], "correct_index": 1, "max_time_seconds": 60, "penalty_seconds": 10, "active": True})
    print(r.status_code, r.text[:300])
    pass
    print([q["question_pt"] for q in s.get(f"{BASE}/api/admin/quizzes/{sid}/questions").json()])
