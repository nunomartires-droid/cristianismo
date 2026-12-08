# Helper: set active languages via admin overlay. Usage: python set_langs.py pt,en pt | show
import os, sys, requests, json
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
s = requests.Session()
r = s.post(f"{BASE}/api/auth/login", json={"email": "admin@natalmatico.pt", "password": "Natal2026!"})
s.headers["Authorization"] = f"Bearer {r.json()['token']}"
if sys.argv[1] != "show":
    r = s.put(f"{BASE}/api/admin/settings_x", json={"active_langs": sys.argv[1].split(","), "default_lang": sys.argv[2]})
    print(r.status_code)
x = s.get(f"{BASE}/api/admin/settings_x").json()
print({k: x.get(k) for k in ("active_langs", "default_lang")})
p = requests.get(f"{BASE}/api/settings").json()
print("public:", {k: p.get(k) for k in ("active_langs", "default_lang", "intro_enabled", "intro_language_select", "intro_enter_effect", "intro_duration", "intro_require_click", "intro_frequency", "intro_button_enabled")})
