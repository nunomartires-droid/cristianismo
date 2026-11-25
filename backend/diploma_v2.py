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

from PIL import Image, ImageEnhance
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


def default_overlay() -> dict:
    """Optional PNG overlay (e.g. coordinator signature / seal) positioned
    freely on top of the diploma. `path` empty means 'not rendered'.
    width is a percentage of page width (1-100). x/y offsets in -100..100
    (same scheme as text fields). Effects are Pillow enhancement factors."""
    return {
        "path": "",
        "x": 0, "y": -30,       # default: slightly below centre (coordinator strip area)
        "width": 25,            # 25% of page width
        "opacity": 1.0,         # 0.0–1.0
        "brightness": 1.0,      # 0.5–1.5 typical
        "contrast": 1.0,        # 0.5–2.0 typical
        "saturation": 1.0,      # 0.0–2.0 (0 = greyscale)
        "grayscale": False,     # convert to pure B/W
    }


def default_tier_lang() -> dict:
    """Default config for one tier × one language."""
    return {
        "template_path": "",      # storage path of the background image (empty = blank page)
        "fields": [default_field() for _ in range(FIELD_COUNT)],
        "overlay": default_overlay(),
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


def _apply_image_effects(img_bytes: bytes, overlay: dict) -> bytes:
    """Apply Pillow brightness/contrast/saturation/grayscale/opacity to an
    uploaded PNG. Returns PNG bytes ready for ReportLab (RGBA preserved so
    transparent backgrounds stay transparent and partial opacity is honoured).
    """
    try:
        im = Image.open(io.BytesIO(img_bytes))
    except Exception:
        return img_bytes
    im = im.convert("RGBA")
    # Grayscale first so the saturation slider works independently afterwards
    if overlay.get("grayscale"):
        rgb = im.convert("L").convert("RGB")
        r, g, b = rgb.split()
        _, _, _, a = im.split()
        im = Image.merge("RGBA", (r, g, b, a))
    # Order: saturation → contrast → brightness → opacity
    sat = float(overlay.get("saturation", 1.0) or 1.0)
    if abs(sat - 1.0) > 1e-3:
        rgb = im.convert("RGB")
        _, _, _, a = im.split()
        rgb = ImageEnhance.Color(rgb).enhance(max(0.0, sat))
        r, g, b = rgb.split()
        im = Image.merge("RGBA", (r, g, b, a))
    con = float(overlay.get("contrast", 1.0) or 1.0)
    if abs(con - 1.0) > 1e-3:
        rgb = im.convert("RGB")
        _, _, _, a = im.split()
        rgb = ImageEnhance.Contrast(rgb).enhance(max(0.0, con))
        r, g, b = rgb.split()
        im = Image.merge("RGBA", (r, g, b, a))
    bri = float(overlay.get("brightness", 1.0) or 1.0)
    if abs(bri - 1.0) > 1e-3:
        rgb = im.convert("RGB")
        _, _, _, a = im.split()
        rgb = ImageEnhance.Brightness(rgb).enhance(max(0.0, bri))
        r, g, b = rgb.split()
        im = Image.merge("RGBA", (r, g, b, a))
    # Opacity: scale alpha channel. 0.0 = invisible, 1.0 = unchanged.
    op = float(overlay.get("opacity", 1.0) or 1.0)
    op = max(0.0, min(1.0, op))
    if op < 0.999:
        r, g, b, a = im.split()
        a = a.point(lambda v: int(v * op))
        im = Image.merge("RGBA", (r, g, b, a))
    out = io.BytesIO()
    im.save(out, format="PNG")
    return out.getvalue()


def _draw_official_seal(c: canvas.Canvas, overlay: dict, w: float, h: float) -> None:
    """Draw a faded red circular "OFFICIAL" seal on top of the signature.

    The seal is centred on the same spot as the overlay (the admin-defined
    signature position), slightly larger than it, at ~35% opacity and a mild
    rotation so it reads as a genuine rubber stamp.
    """
    # Figure out where the signature is drawn (same math as _draw_overlay).
    try:
        ox = float((overlay or {}).get("x", 0) or 0)
        oy = float((overlay or {}).get("y", 0) or 0)
    except (TypeError, ValueError):
        ox, oy = 0, 0
    ox = max(-100, min(100, ox))
    oy = max(-100, min(100, oy))
    cx = (w * 0.5) + (ox / 100.0) * (w * 0.4)
    cy = (h * 0.5) + (oy / 100.0) * (h * 0.4)
    # Seal radius: ~12% of page width. Keeps it visible but not overwhelming.
    r = w * 0.09
    try:
        c.saveState()
        c.translate(cx, cy)
        c.rotate(-14)
        # Faded warm red (#B23A3A at 35% alpha).
        c.setStrokeColorRGB(0.70, 0.23, 0.23, alpha=0.38)
        c.setFillColorRGB(0.70, 0.23, 0.23, alpha=0.38)
        # Outer and inner rings.
        c.setLineWidth(max(1.2, r * 0.045))
        c.circle(0, 0, r, stroke=1, fill=0)
        c.setLineWidth(max(0.8, r * 0.022))
        c.circle(0, 0, r * 0.78, stroke=1, fill=0)
        # Five-pointed stars evenly distributed in the ring BETWEEN the two
        # circles — that's where real rubber stamps have decorative stars, so
        # they never collide with the "OFFICIAL" word (which sits inside the
        # inner ring).
        import math as _m
        star_r = r * 0.055
        ring = r * 0.89  # halfway between r*0.78 (inner) and r (outer)
        for i in range(12):
            ang = 2 * _m.pi * i / 12
            sx, sy = ring * _m.cos(ang), ring * _m.sin(ang)
            _draw_filled_star(c, sx, sy, star_r)
        # "OFFICIAL" centred inside the inner ring.
        try:
            c.setFont("Helvetica-Bold", max(10.0, r * 0.32))
        except Exception:
            c.setFont("Helvetica", max(10.0, r * 0.32))
        c.drawCentredString(0, -r * 0.11, "OFFICIAL")
        c.restoreState()
    except Exception:
        # Never let a decorative failure break the whole PDF render.
        try:
            c.restoreState()
        except Exception:
            pass


def _draw_filled_star(c: canvas.Canvas, cx: float, cy: float, r: float) -> None:
    """Draw a solid 5-pointed star centred on (cx, cy) with outer radius r."""
    import math as _m
    p = c.beginPath()
    for i in range(10):
        ang = _m.pi / 2 + i * _m.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        x, y = cx + rr * _m.cos(ang), cy + rr * _m.sin(ang)
        if i == 0:
            p.moveTo(x, y)
        else:
            p.lineTo(x, y)
    p.close()
    c.drawPath(p, stroke=0, fill=1)


def _draw_eudactica_footer(c: canvas.Canvas, w: float, h: float,
                           logo_bytes: Optional[bytes]) -> None:
    """Bottom-left watermark: round site logo + "www.eudactica.com".

    Applied to every diploma automatically so the brand footer never has to be
    reconfigured per-tier or per-language.
    """
    pad = w * 0.028
    # Logo square (actual image is round on its own transparent background).
    logo_size = w * 0.038
    base_y = pad
    text = "www.eudactica.com"
    gap = w * 0.012
    try:
        # Draw the logo first.
        if logo_bytes:
            try:
                img = ImageReader(io.BytesIO(logo_bytes))
                c.drawImage(img, pad, base_y, width=logo_size, height=logo_size,
                            preserveAspectRatio=True, mask="auto")
            except Exception:
                pass
        # Thin vertical divider between the logo and the URL.
        divider_x = pad + logo_size + gap * 0.55
        c.setStrokeColorRGB(0.10, 0.18, 0.30, alpha=0.35)
        c.setLineWidth(1.0)
        c.line(divider_x, base_y + logo_size * 0.12,
               divider_x, base_y + logo_size * 0.88)
        # URL label — dark navy, uppercase, decent size.
        try:
            c.setFont("Helvetica-Bold", max(8.5, w * 0.012))
        except Exception:
            c.setFont("Helvetica", max(8.5, w * 0.012))
        c.setFillColorRGB(0.043, 0.114, 0.227, alpha=0.9)  # #0B1D3A
        c.drawString(divider_x + gap, base_y + logo_size * 0.30, text)
    except Exception:
        # Decorative-only: never raise.
        pass


def _draw_overlay(c: canvas.Canvas, overlay: dict, overlay_bytes: Optional[bytes], w: float, h: float) -> None:
    """Draw the processed overlay image on top of the diploma. Position +
    size driven by the overlay config; falls back to a sensible centre spot."""
    if not overlay or not overlay_bytes:
        return
    try:
        processed = _apply_image_effects(overlay_bytes, overlay)
        img = ImageReader(io.BytesIO(processed))
    except Exception:
        return
    # width is % of page width (1-100). Keep aspect ratio from the image itself.
    try:
        wpct = float(overlay.get("width", 25) or 25)
    except (TypeError, ValueError):
        wpct = 25
    wpct = max(1.0, min(100.0, wpct))
    try:
        iw, ih = img.getSize()
    except Exception:
        iw, ih = 300, 100
    target_w = w * (wpct / 100.0)
    target_h = target_w * (ih / iw) if iw else 0
    # Position: same -100..100 scheme as text fields, centred around page centre.
    try:
        ox = float(overlay.get("x", 0) or 0)
        oy = float(overlay.get("y", 0) or 0)
    except (TypeError, ValueError):
        ox, oy = 0, 0
    ox = max(-100, min(100, ox))
    oy = max(-100, min(100, oy))
    cx = (w * 0.5) + (ox / 100.0) * (w * 0.4)
    cy = (h * 0.5) + (oy / 100.0) * (h * 0.4)
    x = cx - target_w / 2
    y = cy - target_h / 2
    try:
        c.drawImage(img, x, y, width=target_w, height=target_h,
                    preserveAspectRatio=True, mask="auto")
    except Exception:
        pass


def build_pdf(tier: str, lang: str, ctx: dict, tier_cfg: dict,
              template_bytes: Optional[bytes],
              overlay_bytes: Optional[bytes] = None,
              logo_bytes: Optional[bytes] = None) -> bytes:
    """Render the PDF for one participant.

    `ctx` holds the substitution variables. `tier_cfg` is the resolved
    config for this specific tier × lang. `template_bytes` is the optional
    background image already fetched from object storage. `overlay_bytes`
    is the optional PNG stamp (coordinator signature / seal) layered on top.
    `logo_bytes` is the round site logo, drawn together with the "OFFICIAL"
    seal and the "www.eudactica.com" footer on every diploma automatically.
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
    # Overlay first so the "OFFICIAL" seal stamps ON TOP of the signature.
    overlay_cfg = tier_cfg.get("overlay") or {}
    _draw_overlay(c, overlay_cfg, overlay_bytes, w, h)
    _draw_official_seal(c, overlay_cfg, w, h)
    # Permanent Eudactica footer on every diploma (auto — not configurable).
    _draw_eudactica_footer(c, w, h, logo_bytes)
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
    """Produce the dict of template variables for one participant.

    The quiz name respects the diploma language: `en` uses the English title,
    `br` uses the PT-BR title (falling back to PT-PT if the admin hasn't
    filled it in), and anything else (`pt`, legacy) uses the PT-PT title.
    """
    if lang == "en":
        quiz_name = quiz.get("name_en") or ""
    elif lang == "br":
        quiz_name = quiz.get("name_br") or quiz.get("name_pt") or ""
    else:
        quiz_name = quiz.get("name_pt") or ""
    return {
        "nome": participation.get("participant_name") or "",
        "escola": participation.get("school") or "",
        "quiz": quiz_name,
        "tempo_feito": _format_time(participation.get("final_seconds")),
        "ranking": f"{ranking}º de {total}" if lang != "en" else f"{ranking} of {total}",
        "tempo_medio_dos_partipantes": _format_time(avg_seconds),
        "total_participantes": str(total),
    }
