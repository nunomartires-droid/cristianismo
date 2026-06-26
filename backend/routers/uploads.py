"""File upload + serving (object storage)."""
import uuid
from fastapi import UploadFile, File, Request, Response, HTTPException
from core import api, db, logger, _ensure_admin, _gen_id, _now_iso
from storage import put_object, get_object, APP_NAME, MIME_TYPES


@api.post("/admin/upload")
async def upload_file(request: Request, file: UploadFile = File(...)):
    await _ensure_admin(request)
    ext = (file.filename.rsplit(".", 1)[-1] if "." in file.filename else "bin").lower()
    if ext not in MIME_TYPES:
        raise HTTPException(400, "Unsupported file type")
    path = f"{APP_NAME}/images/{uuid.uuid4()}.{ext}"
    data = await file.read()
    ct = file.content_type or MIME_TYPES.get(ext, "application/octet-stream")
    try:
        result = put_object(path, data, ct)
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(500, "Upload failed")
    await db.files.insert_one({
        "id": _gen_id(),
        "storage_path": result["path"],
        "original_filename": file.filename,
        "content_type": ct,
        "size": result.get("size", len(data)),
        "is_deleted": False,
        "created_at": _now_iso(),
    })
    return {"path": result["path"], "url": f"/api/files/{result['path']}"}


@api.get("/files/{path:path}")
async def serve_file(path: str, request: Request):
    rec = await db.files.find_one({"storage_path": path, "is_deleted": False})
    if not rec:
        raise HTTPException(404, "Not found")
    try:
        data, ct = get_object(path)
    except Exception as e:
        logger.error(f"Fetch failed: {e}")
        raise HTTPException(500, "Fetch failed")
    media = rec.get("content_type", ct)
    total = len(data)
    # Honour HTTP Range requests (browsers require 206 for <audio>/<video> playback,
    # otherwise media requests get aborted and audio fails to start reliably).
    headers = {"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=86400"}
    range_header = request.headers.get("range")
    if range_header and range_header.strip().lower().startswith("bytes="):
        try:
            rng = range_header.split("=", 1)[1].split(",")[0]
            start_s, end_s = (rng.split("-") + [""])[:2]
            start = int(start_s) if start_s.strip() else 0
            end = int(end_s) if end_s.strip() else total - 1
        except Exception:
            start, end = 0, total - 1
        start = max(0, start)
        end = min(end, total - 1)
        if start > end:
            start = 0
            end = total - 1
        chunk = data[start:end + 1]
        headers["Content-Range"] = f"bytes {start}-{end}/{total}"
        headers["Content-Length"] = str(len(chunk))
        return Response(content=chunk, status_code=206, media_type=media, headers=headers)
    headers["Content-Length"] = str(total)
    return Response(content=data, media_type=media, headers=headers)

