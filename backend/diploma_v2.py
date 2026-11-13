"""Diploma v2 — tier-based PDF generation.

Four tiers (diamond, sapphire, amethyst, quartz) assigned by percentile of the
quiz's resolution-time distribution. Each tier × language (pt/br/en) carries:

* a background template image (optional — falls back to blank A4 landscape)
* six free-text fields, each with its own font family / size / colour / offset

Template variables substituted into every field:
    {nome}, {escola}, {quiz}, {tempo_feito}, {ranking},
    {tempo_medio_dos_partipantes}, {total_participantes}

Fields left empty are simply skipped — the admin can grow a template from one
to six lines without any special markers.
"""
from __future__ import annotations

import io
import os
from typing import Any, Optional

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


TIERS = ["diamond", "sapphire", "amethyst", "quartz"]
TIER_LABELS = {
    "diamond":  {"pt": "Diamond",  "br": "Diamond",  "en": "Diamond"},
    "sapphire": {"pt": "Sapphire", "br": "Sapphire", "en": "Sapphire"},
    "amethyst": {"pt": "Amethyst", "br": "Amethyst", "en": "Amethyst"},
    "quartz":   {"pt": "Quartz",   "br": "Quartz",   "en": "Quartz"},
}
LANGS = ["pt", "br", "en"]
FIELD_COUNT = 6

# System + 6 decorative fonts bundled with ReportLab or the frontend. Admin picks
# a key from here; _resolve_font maps it to the actual family registered with
# ReportLab, registering decoratives lazily on first use.
AVAILABLE_FONTS = [
    # System (always available)
    {"key": "helvetica", "label": "Helvetica", "builtin": True},
    {"key": "helvetica-bold", "label": "Helvetica Bold", "builtin": True},
    {"key": "helvetica-oblique", "label": "Helvetica Italic", "builtin": True},
    {"key": "times-roman", "label": "Times New Roman", "builtin": True},
    {"key": "times-bold", "label": "Times Bold", "builtin": True},
    {"key": "courier", "label": "Courier", "builtin": True},
    # Decoratives (lazy-loaded from /app/backend/fonts)
    {"key": "playfair", "label": "Playfair Display", "builtin": False, "file": "PlayfairDisplay-Regular.ttf"},
    {"key": "playfair-bold", "label": "Playfair Display Bold", "builtin": False, "file": "PlayfairDisplay-Bold.ttf"},
    {"key": "cinzel", "label": "Cinzel", "builtin": False, "file": "Cinzel-Regular.ttf"},
    {"key": "great-vibes", "label": "Great Vibes", "builtin": False, "file": "GreatVibes-Regular.ttf"},
    {"key": "dancing-script", "label": "Dancing Script", "builtin": False, "file": "DancingScript-Regular.ttf"},
    {"key": "pacifico", "label": "Pacifico", "builtin": False, "file": "Pacifico-Regular.ttf"},
]

_BUILTIN_MAP = {
    "helvetica": "Helvetica",
    "helvetica-bold": "Helvetica-Bold",
    "helvetica-oblique": "Helvetica-Oblique",
    "times-roman": "Times-Roman",
    "times-bold": "Times-Bold",
    "courier": "Courier",
}

_LAZY_REGISTERED: set[str] = set()


def _resolve_font(key: str) -> str:
    """Return the ReportLab font name for a config key, registering lazily."""
    if key in _BUILTIN_MAP:
        return _BUILTIN_MAP[key]
    for f in AVAILABLE_FONTS:
        if f["key"] == key and not f.get("builtin"):
            name = f["key"]
            if name in _LAZY_REGISTERED:
                return name
            fonts_dir = os.path.join(os.path.dirname(__file__), "fonts")
            path = os.path.join(fonts_dir, f["file"])
            if not os.path.exists(path):
                # Font file missing — graceful fallback to Helvetica so the PDF
                # still renders instead of 500-ing.
                return "Helvetica"
            try:
                pdfmetrics.registerFont(TTFont(name, path))
                _LAZY_REGISTERED.add(name)
                return name
            except Exception:
                return "Helvetica"
    return "Helvetica"


def default_field() -> dict:
    """A blank field; empty text means 'do not render'."""
    return {"text": "", "font": "helvetica", "size": 20, "color": "#0B1D3A", "x": 0, "y": 0, "align": "center"}


def default_tier_lang() -> dict:
    """Default config for one tier × one language."""
    return {
        "template_path": "",      # storage path of the background image (empty = blank page)
        "fields": [default_field() for _ in range(FIELD_COUNT)],
    }


def default_tier() -> dict:
    return {lang: default_tier_lang() for lang in LANGS}


def default_config() -> dict:
    return {
        "enabled": False,         # global on/off, applies to all tiers
        "thresholds": {           # percentile thresholds (top-X) by tier (hard-coded for now;
                                  # admin can tweak via /thresholds endpoint if desired)
            "diamond": 15,
            "sapphire": 30,
            "amethyst": 50,
            # quartz = everything else
        },
        "tiers": {t: default_tier() for t in TIERS},
    }


def assign_tier(final_seconds: Optional[float], all_times: list[float], cfg: dict) -> str:
    """Return the tier a participant lands in given the full distribution of
    resolution times for the quiz (lower = faster = better)."""
    if final_seconds is None:
        return "quartz"
    times = sorted([t for t in all_times if t is not None])
    if not times:
        return "diamond"
    # Place the participant among the sorted times; how many finished faster?
    faster = sum(1 for t in times if t < final_seconds)
    percentile = (faster / len(times)) * 100  # 0 = fastest, 100 = slowest
    th = cfg.get("thresholds") or default_config()["thresholds"]
    if percentile < th.get("diamond", 15):
        return "diamond"
    if percentile < th.get("sapphire", 30):
        return "sapphire"
    if percentile < th.get("amethyst", 50):
        return "amethyst"
    return "quartz"


def _format_time(seconds: Optional[float]) -> str:
    if seconds is None:
        return "—"
    s = int(round(seconds))
    mm, ss = divmod(s, 60)
    return f"{mm}m {ss:02d}s" if mm else f"{ss}s"


def _substitute(text: str, ctx: dict) -> str:
    """Replace {var} placeholders. Missing variables become empty."""
    if not text:
        return ""
    out = text
    for k, v in ctx.items():
        out = out.replace("{" + k + "}", "" if v is None else str(v))
    return out


def _page_size() -> tuple[float, float]:
    """Diploma is always A4 landscape."""
    return landscape(A4)


def _draw_text_line(c: canvas.Canvas, field: dict, ctx: dict, w: float, h: float) -> None:
    """Draw one field onto the canvas, skipping when empty."""
    text = _substitute((field.get("text") or "").strip(), ctx)
    if not text:
        return
    font_name = _resolve_font(field.get("font") or "helvetica")
    try:
        size = max(6, min(200, int(field.get("size") or 20)))
    except (TypeError, ValueError):
        size = 20
    color = field.get("color") or "#0B1D3A"
    try:
        c.setFillColor(HexColor(color))
    except Exception:
        c.setFillColor(HexColor("#0B1D3A"))
    c.setFont(font_name, size)
    # Positive x = right, positive y = up. Offsets are 0–100 scaled to +/- 40%
    # of page half-width/height so there's meaningful room to move.
    try:
        ox = float(field.get("x") or 0)
        oy = float(field.get("y") or 0)
    except (TypeError, ValueError):
        ox, oy = 0, 0
    ox = max(-100, min(100, ox))
    oy = max(-100, min(100, oy))
    dx = (ox / 100.0) * (w * 0.4)
    dy = (oy / 100.0) * (h * 0.4)
    # Each field is anchored to a baseline column: field 1 on top, field 6 on
    # bottom, spaced evenly in the central 70% of the page. Admin tunes exact
    # placement via x/y offsets.
    # Note: this baseline is only used when no template image is present; with
    # a background image the admin still uses offsets to align on top of it.
    try:
        align = (field.get("align") or "center").lower()
    except AttributeError:
        align = "center"
    if align == "left":
        draw = c.drawString
        x_anchor = w * 0.1
    elif align == "right":
        draw = c.drawRightString
        x_anchor = w * 0.9
    else:
        draw = c.drawCentredString
        x_anchor = w * 0.5
    draw(x_anchor + dx, (h * 0.5) + dy, text)


def build_pdf(tier: str, lang: str, ctx: dict, tier_cfg: dict, template_bytes: Optional[bytes]) -> bytes:
    """Render the PDF for one participant.

    `ctx` holds the substitution variables. `tier_cfg` is the resolved
    config for this specific tier × lang. `template_bytes` is the optional
    background image already fetched from object storage.
    """
    buf = io.BytesIO()
    w, h = _page_size()
    c = canvas.Canvas(buf, pagesize=(w, h))
    if template_bytes:
        try:
            c.drawImage(ImageReader(io.BytesIO(template_bytes)), 0, 0, width=w, height=h,
                        preserveAspectRatio=False, mask="auto")
        except Exception:
            # Bad template image — ignore and render on blank page.
            pass
    for field in (tier_cfg.get("fields") or [])[:FIELD_COUNT]:
        _draw_text_line(c, field, ctx, w, h)
    c.showPage()
    c.save()
    return buf.getvalue()


def build_context(
    participation: dict,
    quiz: dict,
    ranking: int,
    total: int,
    avg_seconds: Optional[float],
    lang: str,
) -> dict:
    """Produce the dict of template variables for one participant."""
    quiz_name = (quiz.get("name_en") if lang == "en" else quiz.get("name_pt")) or ""
    return {
        "nome": participation.get("participant_name") or "",
        "escola": participation.get("school") or "",
        "quiz": quiz_name,
        "tempo_feito": _format_time(participation.get("final_seconds")),
        "ranking": f"{ranking}º de {total}" if lang != "en" else f"{ranking} of {total}",
        "tempo_medio_dos_partipantes": _format_time(avg_seconds),
        "total_participantes": str(total),
    }
