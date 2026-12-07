# Helper (iter46): create / delete a TEST_ training quiz for Olimpíada theme QuizPlay check
import os, sys, json, requests
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
s = requests.Session()
r = s.post(f"{BASE}/api/auth/login", json={"email": "admin@natalmatico.pt", "password": "Natal2026!"})
print("login", r.status_code)
tok = r.json().get("token") or r.json().get("access_token")
if tok:
    s.headers["Authorization"] = f"Bearer {tok}"
if sys.argv[1] == "create":
    img = sys.argv[2]
    q = s.post(f"{BASE}/api/admin/quizzes", json={"name_pt": "TEST_Olimpiada Treino", "name_en": "TEST_Olympiad Practice", "type": "training", "active": True, "global_time_seconds": 300, "penalty_seconds": 10})
    print("quiz", q.status_code, q.text[:200])
    qid = q.json()["id"]
    for i, (pt, en) in enumerate([("TEST_ Quanto é 2+2?", "TEST_ What is 2+2?"), ("TEST_ Capital de Portugal?", "TEST_ Capital of Portugal?")]):
        opts = [["3", "4", "5", "6", "7"], ["Porto", "Lisboa", "Braga", "Faro", "Évora"]][i]
        r = s.post(f"{BASE}/api/admin/quizzes/{qid}/questions", json={"image_path": img, "question_pt": pt, "question_en": en, "options_pt": opts, "options_en": opts, "correct_index": 1})
        print("question", r.status_code, r.json().get("id"))
    print("QID", qid)
elif sys.argv[1] == "delete":
    qid = sys.argv[2]
    qs = s.get(f"{BASE}/api/admin/quizzes/{qid}/questions").json()
    r = s.delete(f"{BASE}/api/admin/quizzes/{qid}")
    print("delete quiz", r.status_code, r.text[:200])
    for qq in qs if isinstance(qs, list) else []:
        rr = s.delete(f"{BASE}/api/admin/questions/{qq['id']}")
        print("delete question", qq["id"], rr.status_code)
