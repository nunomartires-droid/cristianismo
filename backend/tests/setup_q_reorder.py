# Setup/cleanup helper for question drag-reorder UI test (iteration 53)
import os, sys, json, requests
BASE = open('/app/frontend/.env').read().split('REACT_APP_BACKEND_URL=')[1].split('\n')[0].rstrip('/')
s = requests.Session()
r = s.post(f"{BASE}/api/auth/login", json={"email": "admin@natalmatico.pt", "password": "Natal2026!"})
tok = r.json().get("access_token") or r.json().get("token")
if tok:
    s.headers["Authorization"] = f"Bearer {tok}"
IMG = 'natalmatico/images/b0638c30-713e-4273-8992-d699977ddbb9.png'
STATE = '/tmp/q_reorder_state.json'

if sys.argv[1] == 'setup':
    q = s.post(f"{BASE}/api/admin/quizzes", json={"name_pt": "TEST_ReorderQ", "name_en": "TEST_ReorderQ", "type": "training", "question_order": "created"})
    print(q.status_code, q.text[:200])
    qid = q.json()["id"]
    ids = []
    for i in range(4):
        rr = s.post(f"{BASE}/api/admin/quizzes/{qid}/questions", json={
            "image_path": IMG, "question_pt": f"TEST_Q{i+1}", "question_en": f"TEST_Q{i+1}",
            "options_pt": ["a", "b", "c", "d", "e"], "options_en": ["a", "b", "c", "d", "e"], "correct_index": 0})
        print(rr.status_code, rr.text[:150])
        ids.append(rr.json()["id"])
    json.dump({"quiz": qid, "qs": ids, "token": tok}, open(STATE, 'w'))
    print(json.dumps({"quiz": qid, "qs": ids, "token": tok}))
elif sys.argv[1] == 'order':
    st = json.load(open(STATE))
    a = s.get(f"{BASE}/api/admin/quizzes/{st['quiz']}/questions").json()
    p = requests.get(f"{BASE}/api/quizzes/{st['quiz']}/questions")
    print("ADMIN", [x["question_pt"] for x in a])
    try:
        pj = p.json()
        items = pj if isinstance(pj, list) else pj.get("questions", pj)
        print("PUBLIC", p.status_code, [x.get("question_pt") or x.get("question") for x in items] if isinstance(items, list) else str(pj)[:300])
    except Exception as e:
        print("PUBLIC", p.status_code, p.text[:300])
elif sys.argv[1] == 'cleanup':
    st = json.load(open(STATE))
    a = s.get(f"{BASE}/api/admin/quizzes/{st['quiz']}/questions").json()
    allids = set(st['qs']) | {x["id"] for x in a if x.get("question_pt", "").startswith("TEST_")}
    for i in allids:
        print("del q", i, s.delete(f"{BASE}/api/admin/questions/{i}").status_code)
    print("del quiz", s.delete(f"{BASE}/api/admin/quizzes/{st['quiz']}").status_code)
