# Latency Alert RCA — yuletide-calc-zone

**Alert:** p95 1889.1 ms > 1200 ms for >120s @ Seg 30/11/2026 15:54 (Europe/Lisbon = UTC+0 / WET)
**Prod:** https://yuletide-calc-zone.emergent.host
**Active run:** e6f5b440-eb96-4dab-bc51-f6c121f6d6e6 (redeploy, success, tier_3, cloudflare frontend)
**Source:** backend `perf.py` `WARNING - SLOW` lines from the running pod (Loki), filtered to the 15:50–15:58 window.

## Verdict
The alert was driven **entirely by the ifthenpay MB WAY endpoints** (synchronous outbound HTTP in the request path). It was **NOT** the diploma pipeline.

In the 15:50:00–15:58:00 window there were **40 SLOW lines, 100% ifthenpay mbway**:
- **ZERO** `/api/diploma/teacher/pdf` or `/png` (the new v2 bulk/PyMuPDF merge) — not present at all.
- **ZERO** `/api/diploma-v2/{id}` (single-student v2 render).
- **ZERO** `/api/files/*` (the only `/api/files/*` SLOW lines were at 10:20:52, ~2.4s PNG cold fetches — far outside the window, unrelated to this alert).

So the "N=30+ students sequential render" hypothesis is **ruled out for this alert** — that path never fired a slow line in the window.

## Top slow paths in window (avg / p95 / count)
| # | Path (normalized) | Count | Avg | p95 | Max |
|---|---|---|---|---|---|
| 1 | `GET /api/payments/ifthenpay/mbway/status/{token}` | 35 | ~1253 ms | ~3156 ms | 3267 ms |
| 2 | `POST /api/payments/enrollment/{id}/ifthenpay/mbway` | 5 | ~1858 ms | ~1976 ms | 1976 ms |
| 3 | — | — | — | — | — |
| 4 | — | — | — | — | — |
| 5 | — | — | — | — | — |

Only two distinct paths produced slow lines in the window; there is no 3rd–5th. The reported p95 of **1889 ms** lines up with the POST-enrollment cluster (1740/1770/1889/1914/1976 ms) plus two GET-status tail spikes at **3156 ms (15:57:08)** and **3267 ms (15:52:18)**.

## Key observations
- **The 3s ifthenpay timeout tightening did NOT fully clip the tail.** Two status polls still landed at ~3.2s (3156 ms @15:57:08, 3267 ms @15:52:18) — the 3s upstream timeout plus handler overhead exceeds 3s, and these drive p95.
- **The floor is the problem, not just the tail.** The overwhelming majority of `GET .../mbway/status/{token}` polls sit at **1.0–1.4s** — consistently over the 1000 ms SLOW threshold. This is steady-state behaviour of a synchronous outbound call to ifthenpay on every status poll, amplified by client polling (same token polled 5+ times, e.g. token `mETLQG...` and `BloixgNaI...`).
- **POST enrollment/.../mbway** is consistently ~1.7–2.0s (creates the MB WAY charge upstream, inline).

## Suggested fix (Code — E1; diploma change is NOT the culprit)
1. The real cost is the **synchronous ifthenpay HTTP round-trip inside the request**. Options:
   - Make the mbway **status poll** cheap: cache/last-known status in Mongo updated by ifthenpay callback/webhook, and serve the poll from DB instead of calling ifthenpay upstream on every poll; or back off client polling interval.
   - Move the **create/charge** upstream call off the hot path (already ~1.8s) or return early and reconcile via webhook.
2. The 3s timeout still yields ~3.2s total — if the intent was a hard clip, budget for handler overhead (e.g. 2.5s upstream) and ensure the timeout cancels cleanly.
3. The diploma teacher-bulk parallelization work can be **deferred** — it did not contribute to this alert. (Keep it for load-driven alerts where `/api/diploma/teacher/*` actually appears.)

## Caveats
- Window mapped as Lisbon = UTC+0 (WET, correct for 30 Nov). Timestamps in logs are UTC and align 1:1 with the stated local window.
- p95 computed by nearest-rank over the in-window sample; treat as approximate given modest per-path counts.
