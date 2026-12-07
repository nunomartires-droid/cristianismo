"""Admin settings (base + X overlay), config export/import, and PT->EN i18n sync."""
from fastapi import Request, HTTPException, UploadFile, File, Response
from core import api, db, _ensure_admin, _gen_id, _now_iso, logger
from storage import put_object, get_object, APP_NAME
from cache_util import invalidate
from models import SettingsUpdate
from routers.settings import get_settings, _base_settings



_LANGS = ("pt", "br", "en")


def _validate_langs(upd: dict) -> None:
    """active_langs: at least one of pt/br/en (kept in that order);
    default_lang must be one of the active ones."""
    if "active_langs" in upd:
        act = [lg for lg in _LANGS if lg in (upd["active_langs"] or [])]
        if not act:
            raise HTTPException(status_code=400, detail="Tem de ficar pelo menos um idioma ativo")
        upd["active_langs"] = act
    if "default_lang" in upd:
        if upd["default_lang"] not in _LANGS:
            raise HTTPException(status_code=400, detail="Idioma principal inválido")
        act = upd.get("active_langs")
        if act and upd["default_lang"] not in act:
            upd["default_lang"] = act[0]


@api.put("/admin/settings")
async def admin_update_settings(body: SettingsUpdate, request: Request):
    await _ensure_admin(request)
    upd = {k: v for k, v in body.model_dump().items() if v is not None}
    _validate_langs(upd)
    if upd:
        await db.settings.update_one({"id": "global"}, {"$set": upd}, upsert=True)
    invalidate("settings-effective")
    return await get_settings()


@api.get("/admin/settings/base")
async def admin_get_base_settings(request: Request):
    """Raw base settings (without the 'Definições X' overlay) for the legacy editor."""
    await _ensure_admin(request)
    return await _base_settings()


@api.get("/admin/settings_x")
async def admin_get_settings_x(request: Request):
    """The 'Definições X' overlay (sparse: only fields explicitly set override the base)."""
    await _ensure_admin(request)
    overlay = await db.settings.find_one({"id": "x_overlay"}, {"_id": 0})
    if not overlay:
        return {}
    overlay.pop("id", None)
    return overlay


@api.put("/admin/settings_x")
async def admin_update_settings_x(request: Request):
    """Merge provided fields into the overlay. Only fields sent here override the base settings."""
    await _ensure_admin(request)
    body = await request.json()
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Corpo inválido")
    upd = {k: v for k, v in body.items() if k not in ("id", "_id")}
    _validate_langs(upd)
    if upd:
        await db.settings.update_one({"id": "x_overlay"}, {"$set": upd}, upsert=True)
    invalidate("settings-effective")
    return await admin_get_settings_x(request)


@api.delete("/admin/settings_x/{key}")
async def admin_clear_settings_x_key(key: str, request: Request):
    """Remove ONE field from the `x_overlay` document so the base value takes
    effect again. Added after a production incident (01/12/2026) where an old
    overlay value kept overriding admin edits in Efeitos for the same key.
    """
    await _ensure_admin(request)
    # Deny dangerous keys (shouldn't exist in overlay, but belt + braces).
    if key in {"id", "_id"}:
        raise HTTPException(400, "Chave inválida")
    res = await db.settings.update_one({"id": "x_overlay"}, {"$unset": {key: ""}})
    invalidate("settings-effective")
    return {"ok": True, "modified": res.modified_count, "key": key}


# --- Configuration Export / Import (preview -> production migration) ---------
CONFIG_COLLECTIONS = ["settings", "site_texts", "side_buttons", "home_buttons",
                      "home_fixed_buttons", "diploma_configs", "enrollment_config"]
CONTENT_COLLECTIONS = ["quizzes", "questions"]


def _collect_storage_paths(value, out: set):
    """Recursively gather all storage object paths (start with APP_NAME/) inside a doc."""
    if isinstance(value, str):
        if value.startswith(f"{APP_NAME}/"):
            out.add(value)
    elif isinstance(value, dict):
        for v in value.values():
            _collect_storage_paths(v, out)
    elif isinstance(value, list):
        for v in value:
            _collect_storage_paths(v, out)


@api.get("/admin/config/export")
async def admin_config_export(request: Request, include_content: bool = True):
    """Export all site configuration (+ optional quizzes/questions) and the referenced
    media files (base64) as a single JSON bundle for importing into another environment."""
    await _ensure_admin(request)
    import base64
    cols = list(CONFIG_COLLECTIONS) + (CONTENT_COLLECTIONS if include_content else [])
    collections: dict = {}
    paths: set = set()
    for name in cols:
        docs = await db[name].find({}, {"_id": 0}).to_list(10000)
        collections[name] = docs
        for d in docs:
            _collect_storage_paths(d, paths)
    files: dict = {}
    for p in sorted(paths):
        try:
            data, ct = get_object(p)
        except Exception:
            continue
        rec = await db.files.find_one({"storage_path": p}, {"_id": 0})
        files[p] = {
            "content_type": (rec or {}).get("content_type") or ct or "application/octet-stream",
            "original_filename": (rec or {}).get("original_filename", ""),
            "data_b64": base64.b64encode(data).decode("ascii"),
        }
    bundle = {
        "version": 1,
        "app_name": APP_NAME,
        "exported_at": _now_iso(),
        "include_content": include_content,
        "collections": collections,
        "files": files,
    }
    import json as _json
    payload = _json.dumps(bundle).encode("utf-8")
    return Response(content=payload, media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="natalmatico-config-{_now_iso()[:10]}.json"'})


@api.post("/admin/config/import")
async def admin_config_import(request: Request, file: UploadFile = File(...)):
    """Import a configuration bundle: re-upload media files to this environment's storage
    and apply the configuration. Config collections are replaced; quizzes/questions are
    upserted by id (production-only content is preserved)."""
    await _ensure_admin(request)
    import base64, json as _json
    raw = await file.read()
    try:
        bundle = _json.loads(raw.decode("utf-8"))
    except Exception:
        raise HTTPException(400, "Ficheiro inválido (não é JSON)")
    if not isinstance(bundle, dict) or "collections" not in bundle:
        raise HTTPException(400, "Bundle de configuração inválido")

    report = {"files": 0, "files_failed": 0, "collections": {}}

    # 1) Restore media files into this environment's storage + db.files index.
    for path, meta in (bundle.get("files") or {}).items():
        try:
            data = base64.b64decode(meta["data_b64"])
            ct = meta.get("content_type") or "application/octet-stream"
            put_object(path, data, ct)
            await db.files.update_one(
                {"storage_path": path},
                {"$set": {
                    "id": _gen_id(),
                    "storage_path": path,
                    "original_filename": meta.get("original_filename", ""),
                    "content_type": ct,
                    "size": len(data),
                    "is_deleted": False,
                    "created_at": _now_iso(),
                }},
                upsert=True,
            )
            report["files"] += 1
        except Exception as e:
            logger.error(f"Import file failed {path}: {e}")
            report["files_failed"] += 1

    # 2) Apply configuration collections.
    for name, docs in (bundle.get("collections") or {}).items():
        if not isinstance(docs, list):
            continue
        clean = [{k: v for k, v in d.items() if k != "_id"} for d in docs]
        if name in CONFIG_COLLECTIONS:
            await db[name].delete_many({})
            if clean:
                await db[name].insert_many(clean)
        elif name in CONTENT_COLLECTIONS:
            for d in clean:
                if d.get("id"):
                    await db[name].update_one({"id": d["id"]}, {"$set": d}, upsert=True)
        else:
            continue
        report["collections"][name] = len(clean)

    return {"ok": True, "report": report}



@api.post("/admin/i18n/sync-pt-to-en")
async def sync_i18n_pt_to_en(request: Request):
    """Copy the whole Home configuration PT -> EN: AI-translate every text field,
    copy non-logo media assets, keep links and EN logo images. Idempotent."""
    await _ensure_admin(request)
    from i18n_sync import collect_translatable, translate_strings

    text_jobs = []        # (node, en_key, pt_value)
    docs_to_write = []    # (collection_name, filter, doc)

    base = await db.settings.find_one({"id": "global"})
    if base:
        text_jobs += collect_translatable(base)
        docs_to_write.append(("settings", {"id": "global"}, base))
    overlay = await db.settings.find_one({"id": "x_overlay"})
    if overlay:
        text_jobs += collect_translatable(overlay)
        docs_to_write.append(("settings", {"id": "x_overlay"}, overlay))
    side = await db.side_buttons.find({}).to_list(1000)
    for sb in side:
        text_jobs += collect_translatable(sb)
        docs_to_write.append(("side_buttons", {"id": sb.get("id")}, sb))

    texts = await db.site_texts.find({}).to_list(2000)
    text_text_jobs = []   # (text_doc, pt_value)
    for tdoc in texts:
        pt = tdoc.get("pt")
        if isinstance(pt, str) and pt.strip():
            text_text_jobs.append((tdoc, pt))

    all_strings = [pt for (_n, _ek, pt) in text_jobs] + [pt for (_t, pt) in text_text_jobs]
    translations = await translate_strings(all_strings)

    i = 0
    for (node, ek, _pt) in text_jobs:
        node[ek] = translations[i]
        i += 1
    for (tdoc, _pt) in text_text_jobs:
        tdoc["en"] = translations[i]
        i += 1

    for (coll, filt, doc) in docs_to_write:
        d = {k: v for k, v in doc.items() if k != "_id"}
        await db[coll].update_one(filt, {"$set": d}, upsert=True)
    for (tdoc, _pt) in text_text_jobs:
        await db.site_texts.update_one({"key": tdoc.get("key")}, {"$set": {"en": tdoc.get("en")}})

    return {
        "ok": True,
        "translated_fields": len(text_jobs),
        "translated_texts": len(text_text_jobs),
        "side_buttons": len(side),
    }

