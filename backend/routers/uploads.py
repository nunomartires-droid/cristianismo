"""File upload + serving (object storage)."""
import asyncio
import hashlib
import time
import uuid
from collections import OrderedDict
from fastapi import UploadFile, File, Request, Response, HTTPException
from core import api, db, logger, _ensure_admin, _gen_id, _now_iso
from storage import put_object, get_object, APP_NAME, MIME_TYPES


# Fixed origin for Last-Modified: files are UUID-named and immutable, so any
# stable date in the past makes CDNs/browsers treat them as "never modified".
_LAST_MODIFIED = "Mon, 01 Jan 2024 00:00:00 GMT"


def _etag_for(path: str) -> str:
    """Stable, weak ETag derived from the (immutable) storage path.
    Weak ETag is appropriate for Range responses and still enables 304s."""
    return 'W/"' + hashlib.sha1(path.encode("utf-8")).hexdigest()[:20] + '"'


# In-process LRU cache for served assets. The remote object storage is a sync
# HTTP call (blocks a thread-pool worker); caching eliminates it for repeated
# requests of the same immutable UUID-named asset. Cap total bytes so the pod
# memory stays bounded even with many distinct images.
_CACHE_MAX_BYTES = 48 * 1024 * 1024   # 48 MB
_CACHE_MAX_ITEM = 2 * 1024 * 1024     # don't cache files > 2 MB
_cache: "OrderedDict[str, tuple[bytes, str, float]]" = OrderedDict()
_cache_bytes = 0


def _cache_get(path: str):
    item = _cache.get(path)
    if not item:
        return None
    _cache.move_to_end(path)
    return item[0], item[1]


def cache_evict(paths) -> None:
    """Drop paths from the in-process file cache (e.g. after a purge)."""
    global _cache_bytes
    for p in paths or []:
        item = _cache.pop(p, None)
        if item:
            _cache_bytes -= len(item[0])


def _cache_put(path: str, data: bytes, ct: str) -> None:
    global _cache_bytes
    size = len(data)
    if size > _CACHE_MAX_ITEM:
        return
    if path in _cache:
        old = _cache.pop(path)
        _cache_bytes -= len(old[0])
    while _cache and _cache_bytes + size > _CACHE_MAX_BYTES:
        _, (old_data, _, _) = _cache.popitem(last=False)
        _cache_bytes -= len(old_data)
    _cache[path] = (data, ct, time.time())
    _cache_bytes += size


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
        result = await asyncio.to_thread(put_object, path, data, ct)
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
    # Shortcut: if the browser / Cloudflare already has the file, answer 304
    # with ZERO Mongo and ZERO object-store work. Paths are UUID-named and
    # immutable so the ETag never changes for a given path.
    etag = _etag_for(path)
    inm = request.headers.get("if-none-match")
    if inm and etag in inm:
        return Response(status_code=304, headers={
            "ETag": etag,
            "Last-Modified": _LAST_MODIFIED,
            "Cache-Control": "public, max-age=31536000, immutable",
        })
    ims = request.headers.get("if-modified-since")
    if ims and ims.strip() == _LAST_MODIFIED:
        return Response(status_code=304, headers={
            "ETag": etag,
            "Last-Modified": _LAST_MODIFIED,
            "Cache-Control": "public, max-age=31536000, immutable",
        })
    # Check the in-process cache FIRST so hot paths do zero Mongo work.
    # On the home page dozens of images are requested; each one was previously
    # hitting `db.files.find_one` even on cache hits.
    cached = _cache_get(path)
    if cached is not None:
        data, ct = cached
        return _range_response(request, data, ct, ct, etag)
    rec = await db.files.find_one({"storage_path": path, "is_deleted": False})
    if not rec:
        raise HTTPException(404, "Not found")
    try:
        # Blocking HTTP call -> offload to the thread pool so it never
        # starves the FastAPI event loop (otherwise one page's many images
        # serialize behind one another and p95 spikes).
        data, ct = await asyncio.to_thread(get_object, path)
    except Exception as e:
        logger.error(f"Fetch failed: {e}")
        raise HTTPException(500, "Fetch failed")
    _cache_put(path, data, ct)
    return _range_response(request, data, ct, rec.get("content_type", ct), etag)


def _range_response(request: Request, data: bytes, ct: str, media: str, etag: str) -> Response:
    """Build a 200 or 206 response honouring HTTP Range (<audio>/<video> need
    206 or playback breaks). Objects are UUID-named and immutable so we can
    cache aggressively — 1 year immutable + ETag + Last-Modified so Cloudflare
    and every browser serve subsequent hits from their own cache, taking the
    load off the backend entirely."""
    total = len(data)
    headers = {
        "Accept-Ranges": "bytes",
        # 1 year public immutable: browsers reuse without revalidation; CDNs
        # treat it as long-term cacheable. `s-maxage` is a belt-and-braces
        # hint for shared caches (Cloudflare).
        "Cache-Control": "public, max-age=31536000, s-maxage=31536000, immutable",
        "ETag": etag,
        "Last-Modified": _LAST_MODIFIED,
        # Prevent accidental Vary-based cache partitioning on Accept-Encoding
        # for already-compressed media (images/audio are not re-compressed by
        # Cloudflare anyway, but we make it explicit).
        "Vary": "Accept-Encoding",
    }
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

