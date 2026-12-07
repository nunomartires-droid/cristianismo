"""Lightweight performance monitoring: per-worker sliding window of /api/* requests
+ system (CPU/mem) snapshot + rate-limit counter + sustained-overload email alerts.

Kept in-process (per worker, per pod): under auto-scaling each worker reports
its own slice; the admin UI aggregates visually.
"""
import asyncio
import os
import time
from collections import deque
from typing import Deque, Tuple, Optional

import psutil
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from core import logger, db, _now_iso

# ---------- Request window --------------------------------------------------
# Each entry: (monotonic_time, duration_ms, status_code)
_WINDOW_SEC = 300  # 5 minutes
_requests: Deque[Tuple[float, float, int]] = deque()
_rate_limited: Deque[float] = deque()  # timestamps of 429 responses

_process = psutil.Process(os.getpid())


def _cgroup_memory_limit_bytes() -> int:
    """Return the real memory ceiling of this container, or 0 if unknown.

    cgroup v2 exposes `/sys/fs/cgroup/memory.max` (an int or the literal "max"
    when unbounded). cgroup v1 uses `/sys/fs/cgroup/memory/memory.limit_in_bytes`.
    Some runtimes also pass a huge sentinel (1 << 62) meaning "no limit".
    """
    paths = (
        "/sys/fs/cgroup/memory.max",                     # cgroup v2
        "/sys/fs/cgroup/memory/memory.limit_in_bytes",   # cgroup v1
    )
    SENTINEL = 1 << 62
    for p in paths:
        try:
            with open(p) as f:
                raw = f.read().strip()
            if raw == "max" or not raw:
                continue
            n = int(raw)
            if n <= 0 or n >= SENTINEL:
                continue
            return n
        except Exception:
            continue
    return 0


_MEM_LIMIT_BYTES = _cgroup_memory_limit_bytes()


class PerfMiddleware(BaseHTTPMiddleware):
    """Record every /api/* request latency and status into the sliding window.

    Admin-only paths (/api/admin/*) are tagged so we can exclude them from the
    public p95 — a sysadmin doing a heavy export or clicking the diploma
    Preview 6× should not wake the alert; only participant-facing latency
    does. Admin traffic is still recorded separately so the admin dashboard
    can show it if needed.
    """

    async def dispatch(self, request, call_next):
        path = request.url.path
        if not path.startswith("/api"):
            return await call_next(request)
        t0 = time.monotonic()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            dur = (time.monotonic() - t0) * 1000.0
            now = time.monotonic()
            is_admin = path.startswith("/api/admin")
            _requests.append((now, dur, status, is_admin))
            if status == 429:
                _rate_limited.append(now)
            # Log any slow request so the admin can see WHICH endpoint caused
            # a p95 spike. Threshold matches the alert default (1200 ms) and
            # falls back to the DB override via a cached read handled below.
            if dur >= _SLOW_LOG_MS:
                # Strip IDs from the path so the log groups routes properly
                # (e.g. /api/diploma-v2/abc123 -> /api/diploma-v2/:id).
                route = _normalize_path(path)
                logger.warning("SLOW %.0fms %s %s status=%d", dur, request.method, route, status)
                _slow.append((now, route, request.method, round(dur, 1), status))
                # Trim slow-log window
                scut = now - _WINDOW_SEC
                while _slow and _slow[0][0] < scut:
                    _slow.popleft()
            # Trim both windows
            cutoff = now - _WINDOW_SEC
            while _requests and _requests[0][0] < cutoff:
                _requests.popleft()
            while _rate_limited and _rate_limited[0] < cutoff:
                _rate_limited.popleft()


# Threshold for "slow request" logging. Deliberately matches the alert default
# — if a request is slow enough to inflate p95, we want to see WHICH one.
_SLOW_LOG_MS = float(os.environ.get("SLOW_LOG_MS", "1000"))

# Sliding window of the last few slow requests so the admin can read them from
# an endpoint instead of grepping pod logs (handy on autoscaled deployments
# where logs are split across many pods).
_slow: Deque[Tuple[float, str, str, float, int]] = deque(maxlen=200)


_ID_LIKE = __import__("re").compile(r"/[0-9a-fA-F]{8,}|/[0-9]{3,}")
def _normalize_path(path: str) -> str:
    # Collapse path IDs (24-hex Mongo ids, UUIDs, long numeric ids) to :id so
    # that log grouping and the slow-ops endpoint stay useful under load.
    return _ID_LIKE.sub("/:id", path)


def _slice(secs: int, exclude_admin: bool = False) -> list:
    """Return request entries from the last `secs` seconds.

    Set `exclude_admin=True` to drop `/api/admin/*` rows. We use that for
    the public p95 metric that feeds the latency alert, so an admin running
    heavy exports or clicking Preview 6× doesn't trip the alert — only
    participant-facing latency should.
    """
    cutoff = time.monotonic() - secs
    if exclude_admin:
        # Row layout: (t, dur, status, is_admin). Backward-compatible with
        # rows recorded before the is_admin column existed (tuple length 3).
        return [r for r in _requests if r[0] >= cutoff and not (len(r) > 3 and r[3])]
    return [r for r in _requests if r[0] >= cutoff]


def _percentile(values, p):
    if not values:
        return 0.0
    values = sorted(values)
    k = max(0, min(len(values) - 1, int(round((p / 100.0) * (len(values) - 1)))))
    return values[k]


def snapshot() -> dict:
    """Compact perf snapshot for the admin UI (safe to serve many times/sec).

    `public_*` keys exclude /api/admin/* and are what the latency alert
    reads. `requests.*` keeps the all-traffic view for the admin dashboard.
    """
    now = time.monotonic()

    def stats_for(secs: int, exclude_admin: bool = False) -> dict:
        rows = _slice(secs, exclude_admin=exclude_admin)
        if not rows:
            return {"count": 0, "rps": 0.0, "p50_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0,
                    "ok": 0, "client_err": 0, "server_err": 0, "rate_limited": 0}
        durs = [r[1] for r in rows]
        ok = sum(1 for r in rows if 200 <= r[2] < 400)
        c4 = sum(1 for r in rows if 400 <= r[2] < 500 and r[2] != 429)
        s5 = sum(1 for r in rows if r[2] >= 500)
        rl = sum(1 for r in rows if r[2] == 429)
        return {
            "count": len(rows),
            "rps": round(len(rows) / secs, 2),
            "p50_ms": round(_percentile(durs, 50), 1),
            "p95_ms": round(_percentile(durs, 95), 1),
            "p99_ms": round(_percentile(durs, 99), 1),
            "ok": ok, "client_err": c4, "server_err": s5, "rate_limited": rl,
        }

    cpu = _process.cpu_percent(interval=None)  # non-blocking since first warmup
    mem_info = _process.memory_info()
    vm = psutil.virtual_memory()
    # Prefer the cgroup limit as the denominator: inside containers,
    # psutil.virtual_memory().percent compares against whatever /proc/meminfo
    # exposes, which on some runtimes is a tiny internal budget and triggers
    # false "memory elevated" alerts even though the pod has gigabytes free.
    # RCA from 01/12/2026 19:57 confirmed this: pod limit was 16 GiB but
    # vm.percent reported 85.9% against a ~280 MB number.
    if _MEM_LIMIT_BYTES:
        mem_percent = round(100.0 * mem_info.rss / _MEM_LIMIT_BYTES, 1)
        mem_limit_mb = round(_MEM_LIMIT_BYTES / (1024 * 1024), 1)
    else:
        mem_percent = round(vm.percent, 1)
        mem_limit_mb = round(vm.total / (1024 * 1024), 1)
    try:
        load1, _, _ = os.getloadavg()
    except Exception:
        load1 = 0.0

    return {
        "pid": _process.pid,
        "uptime_s": int(now),
        "system": {
            "cpu_percent": round(cpu, 1),
            "mem_percent": mem_percent,
            "process_rss_mb": round(mem_info.rss / (1024 * 1024), 1),
            "mem_limit_mb": mem_limit_mb,
            "load_avg_1m": round(load1, 2),
        },
        "requests": {
            # "public_*" excludes /api/admin/*. This is the metric the alert
            # reads — admin-only latency never pages the owner.
            "last_1m": stats_for(60, exclude_admin=True),
            "last_5m": stats_for(300, exclude_admin=True),
            # "all_*" keeps the full view for the admin dashboard.
            "all_last_1m": stats_for(60, exclude_admin=False),
            "all_last_5m": stats_for(300, exclude_admin=False),
        },
    }


# ---------- Sustained overload alerts --------------------------------------
# Monitor CPU and p95 latency; if sustained above threshold for ALERT_HOLD_SEC,
# write a row into db.alerts and email the admin. One email per 30 min per rule.
#
# These are *defaults* for the SCALE tier. The admin UI can override them per
# site via db.settings.{alert_cpu_pct, alert_p95_ms, alert_hold_sec}.

ALERT_CPU_PCT = 90.0
ALERT_P95_MS = 1200.0
ALERT_HOLD_SEC = 120
ALERT_COOLDOWN_SEC = 30 * 60

# Extra capacity guardrails added for the December traffic spike (2026-11-27).
# Fire earlier and on dimensions the base CPU/p95 alerts don't catch.
ALERT_MEM_PCT = 85.0              # process RSS vs node mem OR system mem.
ALERT_MEM_HOLD_SEC = 60           # OOM-kill is sudden; don't wait 2 min.
ALERT_5XX_RATIO = 0.05            # >5% 5xx out of last-minute traffic.
ALERT_5XX_MIN_COUNT = 30          # ignore ratio noise on empty minutes.
ALERT_429_WINDOW_S = 120          # count 429s in a 2-min window.
ALERT_429_THRESHOLD = 60          # >60 legitimate users throttled = scale up.
ALERT_WARN_CPU_PCT = 70.0         # "amarelo" - pre-scale signal.
ALERT_WARN_P95_MS = 900.0
ALERT_WARN_HOLD_SEC = 300         # 5 minutes - longer hold to avoid noise.
ALERT_WARN_COOLDOWN_SEC = 60 * 60 # warns are chattier; back off for an hour.

_alert_first_hit = {}  # rule -> monotonic timestamp when first exceeded
_alert_last_email = {}  # rule -> monotonic timestamp of last email sent


async def _thresholds() -> tuple[float, float, int]:
    """Resolve current thresholds from DB settings with env/code defaults."""
    try:
        s = await db.settings.find_one({"id": "global"}) or {}
    except Exception:
        s = {}
    try:
        cpu = float(s.get("alert_cpu_pct") or ALERT_CPU_PCT)
    except (TypeError, ValueError):
        cpu = ALERT_CPU_PCT
    try:
        p95 = float(s.get("alert_p95_ms") or ALERT_P95_MS)
    except (TypeError, ValueError):
        p95 = ALERT_P95_MS
    try:
        hold = int(s.get("alert_hold_sec") or ALERT_HOLD_SEC)
    except (TypeError, ValueError):
        hold = ALERT_HOLD_SEC
    return cpu, p95, hold


async def _alert_recipients() -> list:
    """Resolve recipients from DB settings (alert_email_1, alert_email_2) with
    ALERT_EMAIL/admin fallback."""
    try:
        s = await db.settings.find_one({"id": "global"}) or {}
    except Exception:
        s = {}
    emails = []
    for key in ("alert_email_1", "alert_email_2"):
        v = (s.get(key) or "").strip()
        if v and v not in emails:
            emails.append(v)
    if not emails:
        v = (os.environ.get("ALERT_EMAIL", "") or "admin@natalmatico.pt").strip()
        if v:
            emails.append(v)
    return emails


async def _maybe_alert(rule: str, title: str, detail: str, hold_sec: int = ALERT_HOLD_SEC,
                       cooldown_sec: int = ALERT_COOLDOWN_SEC):
    now = time.monotonic()
    first = _alert_first_hit.setdefault(rule, now)
    if now - first < hold_sec:
        return  # not sustained yet
    last_email = _alert_last_email.get(rule, 0)
    if now - last_email < cooldown_sec:
        return
    _alert_last_email[rule] = now
    row = {
        "id": f"perf-{int(time.time())}-{rule}",
        "rule": rule,
        "title": title,
        "detail": detail,
        "created_at": _now_iso(),
    }
    try:
        await db.alerts.insert_one(row)
    except Exception as e:
        logger.warning("alerts insert failed: %s", e)
    # Fire-and-forget email to all configured recipients.
    try:
        from email_service import send_email  # local import to avoid import cycle at startup
        recipients = await _alert_recipients()
        import brand as _brand
        subject = f"[{_brand.brand('pt')}] {title}"
        html = (
            f"<p><strong>{title}</strong></p>"
            f"<p>{detail}</p>"
            f"<p>Verifica Admin → Health &amp; Métricas → <em>Performance ao vivo</em>.</p>"
            f"<hr><p style='color:#888;font-size:12px'>Alerta automático · {row['created_at']}</p>"
        )
        for to in recipients:
            try:
                # SMTP is synchronous: run off the event loop.
                await asyncio.to_thread(send_email, to, subject, html, f"{title}\n\n{detail}", "pt")
            except Exception as e:
                logger.warning("alert email to %s failed: %s", to, e)
    except Exception as e:
        logger.warning("alert email failed: %s", e)


def _clear_alert(rule: str):
    _alert_first_hit.pop(rule, None)


async def alerts_loop():
    """Check thresholds every 15s. Warm up psutil's cpu_percent once."""
    _process.cpu_percent(interval=None)
    await asyncio.sleep(2)
    while True:
        try:
            snap = snapshot()
            cpu = snap["system"]["cpu_percent"]
            p95 = snap["requests"]["last_1m"]["p95_ms"]
            cpu_th, p95_th, hold = await _thresholds()
            if cpu >= cpu_th:
                await _maybe_alert("cpu", f"CPU elevado ({cpu}%)",
                                   f"CPU acima de {cpu_th}% durante mais de {hold}s "
                                   f"neste worker. Considera subir de tier ou aumentar réplicas.",
                                   hold)
            else:
                _clear_alert("cpu")
            if p95 >= p95_th:
                await _maybe_alert("p95", f"Latência elevada (p95 {p95} ms)",
                                   f"p95 do último minuto acima de {p95_th} ms durante mais de "
                                   f"{hold}s. Investiga queries lentas ou aumenta réplicas.",
                                   hold)
            else:
                _clear_alert("p95")

            # --- yellow (early-warning) tier: fires 5 min before the red ones.
            # Hourly cooldown so these don't spam during a slow ramp-up.
            if cpu >= ALERT_WARN_CPU_PCT and cpu < cpu_th:
                await _maybe_alert("cpu_warn",
                                   f"[AVISO] CPU acima de {ALERT_WARN_CPU_PCT:.0f}% ({cpu}%)",
                                   f"CPU acima de {ALERT_WARN_CPU_PCT:.0f}% há mais de "
                                   f"{ALERT_WARN_HOLD_SEC}s. Ainda saudável, mas prepara-te "
                                   f"para escalar (subir réplicas / tier Elite) antes de "
                                   f"chegar aos {cpu_th:.0f}%.",
                                   ALERT_WARN_HOLD_SEC, ALERT_WARN_COOLDOWN_SEC)
            else:
                _clear_alert("cpu_warn")
            if p95 >= ALERT_WARN_P95_MS and p95 < p95_th:
                await _maybe_alert("p95_warn",
                                   f"[AVISO] Latência p95 {p95} ms",
                                   f"p95 do último minuto acima de {ALERT_WARN_P95_MS:.0f} ms "
                                   f"há mais de {ALERT_WARN_HOLD_SEC}s. Monitoriza — se continuar "
                                   f"a subir vais receber o alerta vermelho em breve.",
                                   ALERT_WARN_HOLD_SEC, ALERT_WARN_COOLDOWN_SEC)
            else:
                _clear_alert("p95_warn")

            # --- memory: avoid silent OOM-kills. Alert when EITHER the process
            # RSS or the system memory crosses 85%. The pod memory ceiling can
            # be read from /sys/fs/cgroup; psutil.virtual_memory() already
            # reflects that inside most Kubernetes images.
            mem_pct = snap["system"]["mem_percent"]
            if mem_pct >= ALERT_MEM_PCT:
                await _maybe_alert("mem",
                                   f"Memória elevada ({mem_pct}%)",
                                   f"RAM acima de {ALERT_MEM_PCT:.0f}% há mais de "
                                   f"{ALERT_MEM_HOLD_SEC}s (RSS={snap['system']['process_rss_mb']} MB). "
                                   f"Se continuar a subir o pod será terminado por OOM. "
                                   f"Sobe o tier (Elite) ou investiga leak/upload grande em curso.",
                                   ALERT_MEM_HOLD_SEC)
            else:
                _clear_alert("mem")

            # --- 5xx error rate (last 1m, all traffic including admin): a
            # steady >5% error rate with meaningful volume means the server
            # is struggling, not a one-off failure.
            last1m = snap["requests"]["all_last_1m"]
            total = last1m.get("count", 0)
            s5 = last1m.get("server_err", 0)
            if total >= ALERT_5XX_MIN_COUNT and (s5 / total) >= ALERT_5XX_RATIO:
                pct = round(100 * s5 / total, 1)
                await _maybe_alert("err5xx",
                                   f"Pico de erros 5xx ({pct}%)",
                                   f"{s5} de {total} respostas do último minuto foram 5xx. "
                                   f"Verifica logs e dependências externas; se a carga é alta, "
                                   f"sobe de tier ou aumenta réplicas.",
                                   60)
            else:
                _clear_alert("err5xx")

            # --- 429 surge: count rate-limit hits in the configured window.
            now_mono = time.monotonic()
            cutoff = now_mono - ALERT_429_WINDOW_S
            rl_count = sum(1 for ts in _rate_limited if ts >= cutoff)
            if rl_count >= ALERT_429_THRESHOLD:
                await _maybe_alert("rl_surge",
                                   f"Surto de 429 ({rl_count} em {ALERT_429_WINDOW_S // 60} min)",
                                   f"{rl_count} pedidos rate-limited nos últimos "
                                   f"{ALERT_429_WINDOW_S}s. Utilizadores legítimos podem estar a "
                                   f"ser rejeitados. Sobe limites de rate ou escala horizontalmente.",
                                   30)
            else:
                _clear_alert("rl_surge")
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.warning("alerts_loop error: %s", e)
        await asyncio.sleep(15)


async def recent_alerts(limit: int = 10) -> list:
    docs = await db.alerts.find({}, {"_id": 0}).sort("created_at", -1).to_list(limit)
    return docs


def recent_slow(limit: int = 50) -> list:
    """Return the most recent slow requests (route, method, duration, status)."""
    rows = list(_slow)[-limit:]
    return [{"age_s": round(time.monotonic() - t, 1), "route": r, "method": m, "duration_ms": d, "status": s}
            for (t, r, m, d, s) in reversed(rows)]


__all__ = ["PerfMiddleware", "snapshot", "alerts_loop", "recent_alerts", "recent_slow",
           "ALERT_CPU_PCT", "ALERT_P95_MS"]
