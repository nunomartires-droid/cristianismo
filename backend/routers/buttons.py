"""Home buttons (custom + fixed) and side buttons ('Botões X')."""
from fastapi import Request, HTTPException
from core import api, db, _ensure_admin, _gen_id, _now_iso, _clean
from models import (
    HomeButtonCreate, HomeButtonUpdate, FixedButtonUpdate,
    SideButtonCreate, SideButtonUpdate,
)


@api.get("/home-buttons")
async def list_home_buttons():
    items = await db.home_buttons.find(
        {"active": {"$ne": False}, "visible": {"$ne": False}}, {"_id": 0}
    ).sort("order", 1).to_list(200)
    return [_clean(d) for d in items]


# ----- Fixed (built-in) main-screen buttons -----
FIXED_BUTTON_DEFS = [
    {"key": "train", "label_pt": "Sou aluno e quero treinar", "label_en": "I'm a student and want to train", "color": "coral", "subtitle_pt": "Pratica quizzes para te divertires", "subtitle_en": "Practice quizzes for fun"},
    {"key": "compete", "label_pt": "Sou aluno e quero participar no NATALMÁTICO 26", "label_en": "I'm a student and want to compete in X-MATHS 26", "color": "teal", "subtitle_pt": "Entra com a tua credencial", "subtitle_en": "Log in with your credential"},
    {"key": "enroll", "label_pt": "Sou professor e quero inscrever a minha turma", "label_en": "I'm a teacher and want to enroll my class", "color": "pine", "subtitle_pt": "Inscreve a turma no concurso", "subtitle_en": "Enroll your class in the contest"},
    {"key": "rules", "label_pt": "Sou professor e quero saber as regras", "label_en": "I'm a teacher and want to know the rules", "color": "gold", "subtitle_pt": "Lê as regras do concurso", "subtitle_en": "Read the contest rules"},
    {"key": "results", "label_pt": "Quero saber os resultados", "label_en": "I want to know the results", "color": "midnight", "subtitle_pt": "Vê o ranking dos melhores", "subtitle_en": "See the top rankings"},
    {"key": "student_diploma", "label_pt": "Sou aluno e quero o meu diploma", "label_en": "I am a student and want my diploma", "color": "gold", "subtitle_pt": "Entra com a tua credencial", "subtitle_en": "Log in with your credential"},
    {"key": "teacher_diploma", "label_pt": "Sou professor e quero os diplomas dos meus alunos", "label_en": "I am a teacher and want my students' diplomas", "color": "pine", "subtitle_pt": "Indica o teu email", "subtitle_en": "Enter your email"},
]


async def _fixed_buttons_list():
    out = []
    for i, d in enumerate(FIXED_BUTTON_DEFS):
        cfg = await db.home_fixed_buttons.find_one({"id": d["key"]}, {"_id": 0}) or {}
        out.append({
            "key": d["key"],
            "label_pt": cfg.get("label_pt") or d["label_pt"],
            "label_en": cfg.get("label_en") or d["label_en"],
            "subtitle_pt": cfg.get("subtitle_pt") if cfg.get("subtitle_pt") is not None else d["subtitle_pt"],
            "subtitle_en": cfg.get("subtitle_en") if cfg.get("subtitle_en") is not None else d["subtitle_en"],
            "color": cfg.get("color") or d["color"],
            "format": cfg.get("format") or "clay",
            "effect": cfg.get("effect") or "lift",
            "icon": cfg.get("icon") or "",
            "active": cfg.get("active", True),
            "visible": cfg.get("visible", True),
            "order": cfg.get("order", i),
        })
    out.sort(key=lambda x: x["order"])
    return out


@api.get("/home-fixed-buttons")
async def list_home_fixed_buttons():
    return await _fixed_buttons_list()


@api.put("/admin/home-fixed-buttons/{key}")
async def admin_update_fixed_button(key: str, body: FixedButtonUpdate, request: Request):
    await _ensure_admin(request)
    if key not in [d["key"] for d in FIXED_BUTTON_DEFS]:
        raise HTTPException(404, "Botão fixo inválido")
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    upd["id"] = key
    await db.home_fixed_buttons.update_one({"id": key}, {"$set": upd}, upsert=True)
    return {"ok": True}


@api.get("/admin/home-buttons")
async def admin_list_home_buttons(request: Request):
    await _ensure_admin(request)
    items = await db.home_buttons.find({}, {"_id": 0}).sort("order", 1).to_list(200)
    return [_clean(d) for d in items]


@api.post("/admin/home-buttons")
async def admin_create_home_button(body: HomeButtonCreate, request: Request):
    await _ensure_admin(request)
    doc = body.model_dump()
    doc["id"] = _gen_id()
    doc["created_at"] = _now_iso()
    await db.home_buttons.insert_one(doc)
    return _clean(doc)


@api.put("/admin/home-buttons/{btn_id}")
async def admin_update_home_button(btn_id: str, body: HomeButtonUpdate, request: Request):
    await _ensure_admin(request)
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    if upd:
        await db.home_buttons.update_one({"id": btn_id}, {"$set": upd})
    doc = await db.home_buttons.find_one({"id": btn_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Not found")
    return _clean(doc)


@api.delete("/admin/home-buttons/{btn_id}")
async def admin_delete_home_button(btn_id: str, request: Request):
    await _ensure_admin(request)
    await db.home_buttons.delete_one({"id": btn_id})
    return {"ok": True}


# ----- Side buttons ("Botões X") — corner columns on the home page -----
@api.get("/side-buttons")
async def list_side_buttons():
    items = await db.side_buttons.find(
        {"active": {"$ne": False}}, {"_id": 0}
    ).sort("order", 1).to_list(200)
    return [_clean(d) for d in items]


@api.get("/admin/side-buttons")
async def admin_list_side_buttons(request: Request):
    await _ensure_admin(request)
    items = await db.side_buttons.find({}, {"_id": 0}).sort("order", 1).to_list(200)
    return [_clean(d) for d in items]


@api.post("/admin/side-buttons")
async def admin_create_side_button(body: SideButtonCreate, request: Request):
    await _ensure_admin(request)
    doc = body.model_dump()
    doc["id"] = _gen_id()
    doc["created_at"] = _now_iso()
    await db.side_buttons.insert_one(doc)
    return _clean(doc)


@api.put("/admin/side-buttons/{btn_id}")
async def admin_update_side_button(btn_id: str, body: SideButtonUpdate, request: Request):
    await _ensure_admin(request)
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    if upd:
        await db.side_buttons.update_one({"id": btn_id}, {"$set": upd})
    doc = await db.side_buttons.find_one({"id": btn_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Not found")
    return _clean(doc)


@api.post("/admin/side-buttons/{btn_id}/duplicate")
async def admin_duplicate_side_button(btn_id: str, request: Request):
    await _ensure_admin(request)
    src = await db.side_buttons.find_one({"id": btn_id}, {"_id": 0})
    if not src:
        raise HTTPException(404, "Not found")
    src.pop("id", None)
    src["id"] = _gen_id()
    src["order"] = (src.get("order", 0) or 0) + 1
    src["created_at"] = _now_iso()
    src["label_pt"] = (src.get("label_pt") or "") + " (cópia)"
    src["label_en"] = (src.get("label_en") or "") + " (copy)"
    await db.side_buttons.insert_one(src)
    return _clean(src)


@api.delete("/admin/side-buttons/{btn_id}")
async def admin_delete_side_button(btn_id: str, request: Request):
    await _ensure_admin(request)
    await db.side_buttons.delete_one({"id": btn_id})
    return {"ok": True}

