"""Diploma PDF generation.

Every text element (title, subtitle, name, school, message, quiz, time, ranking,
footer + the "awarded to" label) is positioned and styled from an admin-configurable
`layout` dict. Each element supports: x, y (fractions of page width/height, origin
bottom-left), size, font (regular/bold/italic), color (hex, "" = global text color),
align (center/left/right) and visible.

If a template image is uploaded it is drawn as the background; otherwise a built-in
festive frame is rendered. The text placement logic is identical for both modes.
Emojis in the configurable texts are rendered with a bundled monochrome emoji font.
"""
import io
import os
import qrcode
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Register the bundled emoji font once at import.
EMOJI_FONT = "NotoEmoji"
_EMOJI_OK = False
try:
    _font_path = os.path.join(os.path.dirname(__file__), "fonts", "NotoEmoji.ttf")
    if os.path.exists(_font_path):
        pdfmetrics.registerFont(TTFont(EMOJI_FONT, _font_path))
        _EMOJI_OK = True
except Exception:
    _EMOJI_OK = False

FONT_MAP = {
    "regular": "Helvetica",
    "bold": "Helvetica-Bold",
    "italic": "Helvetica-Oblique",
}

# Element order + per-element defaults (y is fraction of height from the bottom).
ELEMENT_KEYS = ["logo", "title", "subtitle", "awarded", "name", "school",
                "message", "quiz", "time", "avgtime", "ranking", "footer"]

DEFAULT_LAYOUT = {
    "logo":     {"x": 0.5, "y": 0.90,  "size": 80, "font": "regular", "color": "",        "align": "center", "visible": False},
    "title":    {"x": 0.5, "y": 0.80,  "size": 38, "font": "bold",    "color": "#FF6B6B", "align": "center", "visible": True},
    "subtitle": {"x": 0.5, "y": 0.745, "size": 17, "font": "regular", "color": "",        "align": "center", "visible": True},
    "awarded":  {"x": 0.5, "y": 0.655, "size": 13, "font": "italic",  "color": "",        "align": "center", "visible": True},
    "name":     {"x": 0.5, "y": 0.583, "size": 38, "font": "bold",    "color": "",        "align": "center", "visible": True},
    "school":   {"x": 0.5, "y": 0.516, "size": 14, "font": "regular", "color": "",        "align": "center", "visible": True},
    "message":  {"x": 0.5, "y": 0.46,  "size": 12, "font": "italic",  "color": "",        "align": "center", "visible": True},
    "quiz":     {"x": 0.5, "y": 0.40,  "size": 14, "font": "bold",    "color": "",        "align": "center", "visible": True},
    "time":     {"x": 0.5, "y": 0.34,  "size": 18, "font": "bold",    "color": "",        "align": "center", "visible": True},
    "avgtime":  {"x": 0.5, "y": 0.295, "size": 12, "font": "regular", "color": "",        "align": "center", "visible": True},
    "ranking":  {"x": 0.5, "y": 0.24,  "size": 12, "font": "bold",    "color": "",        "align": "center", "visible": True},
    "footer":   {"x": 0.5, "y": 0.108, "size": 13, "font": "italic",  "color": "",        "align": "center", "visible": True},
}


def _resolve_layout(layout: dict | None) -> dict:
    layout = layout or {}
    out = {}
    for key in ELEMENT_KEYS:
        cfg = dict(DEFAULT_LAYOUT[key])
        ov = layout.get(key) or {}
        for k, v in ov.items():
            if v is not None:
                cfg[k] = v
        out[key] = cfg
    return out


# QR code element: position (x,y fractions, centre), size in points, optional caption.
QR_DEFAULT = {"x": 0.86, "y": 0.20, "size": 92, "visible": True}


def _resolve_qr(layout: dict | None) -> dict:
    cfg = dict(QR_DEFAULT)
    ov = (layout or {}).get("qr") or {}
    for k, v in ov.items():
        if v is not None:
            cfg[k] = v
    return cfg


def _make_qr_png(url: str, ink: str = "#0B1D3A") -> bytes | None:
    if not url:
        return None
    try:
        qr = qrcode.QRCode(version=None, box_size=10, border=2,
                           error_correction=qrcode.constants.ERROR_CORRECT_M)
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(fill_color=ink, back_color="white").convert("RGB")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return None


def _is_emoji(ch: str) -> bool:
    o = ord(ch)
    return (
        0x1F000 <= o <= 0x1FAFF
        or 0x2600 <= o <= 0x27BF
        or 0x2B00 <= o <= 0x2BFF
        or 0x2190 <= o <= 0x21FF
        or 0xFE00 <= o <= 0xFE0F   # variation selectors
        or o == 0x200D             # zero-width joiner
        or o == 0x20E3             # combining enclosing keycap
        or 0x1F1E6 <= o <= 0x1F1FF # regional indicators
    )


def _runs(text: str):
    """Split text into (segment, is_emoji) runs."""
    runs, cur, cur_emoji = [], "", None
    for ch in text:
        e = _is_emoji(ch)
        if cur and e != cur_emoji:
            runs.append((cur, cur_emoji))
            cur = ""
        cur += ch
        cur_emoji = e
    if cur:
        runs.append((cur, cur_emoji))
    return runs


def _text_width(text, font, size):
    runs = _runs(text)
    if not _EMOJI_OK:
        runs = [("".join(s for s, _ in runs), False)]
    return sum(pdfmetrics.stringWidth(seg, EMOJI_FONT if (is_e and _EMOJI_OK) else font, size)
               for seg, is_e in runs)


def _draw_text(c, anchor_x, y, text, font, size, align="center"):
    """Draw a single line of text (mixing emoji font) anchored at anchor_x with align."""
    if not text:
        return
    width = _text_width(text, font, size)
    if align == "center":
        x = anchor_x - width / 2
    elif align == "right":
        x = anchor_x - width
    else:
        x = anchor_x
    runs = _runs(text)
    if not _EMOJI_OK:
        runs = [("".join(s for s, _ in runs), False)]
    for seg, is_e in runs:
        f = EMOJI_FONT if (is_e and _EMOJI_OK) else font
        c.setFont(f, size)
        c.drawString(x, y, seg)
        x += pdfmetrics.stringWidth(seg, f, size)


def _draw_element(c, w, h, cfg, text, default_color, multiline=False):
    if not cfg.get("visible", True) or not text:
        return
    color = cfg.get("color") or default_color
    try:
        c.setFillColor(HexColor(color))
    except Exception:
        c.setFillColor(HexColor(default_color))
    font = FONT_MAP.get(cfg.get("font", "regular"), "Helvetica")
    size = int(cfg.get("size", 14))
    align = cfg.get("align", "center")
    ax = float(cfg.get("x", 0.5)) * w
    y = float(cfg.get("y", 0.5)) * h
    if multiline:
        lines = [ln.strip() for ln in str(text).split("\n")]
        for i, ln in enumerate(lines):
            _draw_text(c, ax, y - i * size * 1.4, ln, font, size, align)
    else:
        _draw_text(c, ax, y, text, font, size, align)


def _draw_frame(c, w, h, ink):
    accent = "#FF6B6B"
    gold = "#FFD93D"
    c.setFillColor(HexColor("#FDFBF7"))
    c.rect(0, 0, w, h, fill=1, stroke=0)
    c.setStrokeColor(HexColor(ink))
    c.setLineWidth(3)
    c.rect(28, 28, w - 56, h - 56, fill=0, stroke=1)
    c.setStrokeColor(HexColor(gold))
    c.setLineWidth(1.5)
    c.rect(38, 38, w - 76, h - 76, fill=0, stroke=1)
    c.setFillColor(HexColor(accent))
    for cx, cy in [(50, 50), (w - 50, 50), (50, h - 50), (w - 50, h - 50)]:
        c.circle(cx, cy, 6, fill=1, stroke=0)


def _render_page(c, w, h, template_bytes, name, final_seconds, school, quiz_name, lang,
                 text_color, title, subtitle, footer, ranking, ranking_total,
                 custom_text="", layout=None, avg_seconds=None, logo_bytes=None,
                 qr_url="", qr_caption=""):
    ink = text_color or "#0B1D3A"
    if template_bytes:
        try:
            img = ImageReader(io.BytesIO(template_bytes))
            c.drawImage(img, 0, 0, width=w, height=h, preserveAspectRatio=False, mask='auto')
        except Exception:
            c.setFillColor(HexColor("#FDFBF7"))
            c.rect(0, 0, w, h, fill=1, stroke=0)
    else:
        _draw_frame(c, w, h, ink)

    L = _resolve_layout(layout)

    # Optional logo image (drawn centred on its anchor, width = element size in points).
    if logo_bytes and L["logo"].get("visible", True):
        try:
            limg = ImageReader(io.BytesIO(logo_bytes))
            iw, ih = limg.getSize()
            lw = float(L["logo"].get("size", 80))
            lh = lw * (ih / iw) if iw else lw
            lx = float(L["logo"].get("x", 0.5)) * w - lw / 2
            ly = float(L["logo"].get("y", 0.9)) * h - lh / 2
            c.drawImage(limg, lx, ly, width=lw, height=lh, preserveAspectRatio=True, mask='auto')
        except Exception:
            pass

    awarded = "Atribuído a" if lang != "en" else "Awarded to"
    time_label = ""
    if final_seconds is not None:
        time_label = ("Tempo final: " if lang != "en" else "Final time: ") + f"{float(final_seconds):.1f}s"
    avg_label = ""
    if avg_seconds is not None:
        avg_label = ("Tempo médio de resolução da prova: " if lang != "en"
                     else "Average test completion time: ") + f"{float(avg_seconds):.1f}s"
    rank_text = ""
    if ranking is not None:
        pos = (f"{ranking}\u00ba" if lang != "en" else f"#{ranking}")
        if ranking_total:
            pos += (f" de {ranking_total}" if lang != "en" else f" of {ranking_total}")
        rank_text = ("Posi\u00e7\u00e3o no ranking: " if lang != "en" else "Ranking position: ") + pos

    import brand as _brand
    _draw_element(c, w, h, L["title"], _brand.apply(title or ("NATALMÁTICO" if lang != "en" else "X-MATHS Challenge"), lang), ink)
    _draw_element(c, w, h, L["subtitle"], subtitle or ("Diploma de Participação" if lang != "en" else "Certificate of Participation"), ink)
    _draw_element(c, w, h, L["awarded"], awarded, ink)
    _draw_element(c, w, h, L["name"], name or "", ink)
    _draw_element(c, w, h, L["school"], school or "", ink)
    _draw_element(c, w, h, L["message"], custom_text or "", ink, multiline=True)
    _draw_element(c, w, h, L["quiz"], quiz_name or "", ink)
    _draw_element(c, w, h, L["time"], time_label, ink)
    _draw_element(c, w, h, L["avgtime"], avg_label, ink)
    _draw_element(c, w, h, L["ranking"], rank_text, ink)
    _draw_element(c, w, h, L["footer"], footer or "", ink)

    # QR code linking to the public ranking (drawn centred on its anchor).
    qr_cfg = _resolve_qr(layout)
    if qr_url and qr_cfg.get("visible", True):
        qr_png = _make_qr_png(qr_url, ink)
        if qr_png:
            try:
                qimg = ImageReader(io.BytesIO(qr_png))
                qs = float(qr_cfg.get("size", 92))
                qx = float(qr_cfg.get("x", 0.86)) * w - qs / 2
                qy = float(qr_cfg.get("y", 0.20)) * h - qs / 2
                # white backing card for contrast on templates/frames
                c.setFillColor(HexColor("#FFFFFF"))
                c.rect(qx - 6, qy - 6, qs + 12, qs + 12, fill=1, stroke=0)
                c.drawImage(qimg, qx, qy, width=qs, height=qs, mask='auto')
                if qr_caption:
                    c.setFillColor(HexColor(ink))
                    _draw_text(c, qx + qs / 2, qy - 16, qr_caption, "Helvetica-Bold", 9, "center")
            except Exception:
                pass

    # Decorative underline beneath the name (designed mode only).
    if not template_bytes and L["name"].get("visible", True) and name:
        ny = float(L["name"].get("y", 0.583)) * h
        nx = float(L["name"].get("x", 0.5)) * w
        c.setStrokeColor(HexColor("#FFD93D"))
        c.setLineWidth(2)
        c.line(nx - 200, ny - 12, nx + 200, ny - 12)


def generate_diploma_pdf(template_bytes: bytes | None, name: str, final_seconds: float,
                         school: str, quiz_name: str, lang: str = "pt",
                         text_color: str = "#0B1D3A",
                         title: str = "", subtitle: str = "", footer: str = "",
                         ranking=None, ranking_total=None, custom_text="",
                         layout: dict | None = None, avg_seconds=None,
                         logo_bytes: bytes | None = None,
                         qr_url: str = "", qr_caption: str = "") -> bytes:
    buf = io.BytesIO()
    page = landscape(A4)  # 842 x 595 pt
    w, h = page
    c = canvas.Canvas(buf, pagesize=page)
    _render_page(c, w, h, template_bytes, name, final_seconds, school, quiz_name, lang,
                 text_color, title, subtitle, footer, ranking, ranking_total,
                 custom_text, layout, avg_seconds, logo_bytes, qr_url, qr_caption)
    c.showPage()
    c.save()
    return buf.getvalue()


def generate_diplomas_pdf(entries: list, common: dict) -> bytes:
    """Render one diploma page per entry into a single PDF.

    `entries` is a list of dicts with keys: name, final_seconds, school, quiz_name,
    ranking, ranking_total, avg_seconds. `common` holds shared style/text kwargs.
    """
    buf = io.BytesIO()
    page = landscape(A4)
    w, h = page
    c = canvas.Canvas(buf, pagesize=page)
    for e in entries:
        _fs = e.get("final_seconds")
        _fs = float(_fs) if _fs is not None else None
        _render_page(
            c, w, h, e.get("template_bytes", common.get("template_bytes")),
            e.get("name", ""), _fs,
            e.get("school", ""), e.get("quiz_name", ""), common.get("lang", "pt"),
            e.get("text_color", common.get("text_color", "#0B1D3A")),
            e.get("title", common.get("title", "")),
            e.get("subtitle", common.get("subtitle", "")),
            e.get("footer", common.get("footer", "")),
            e.get("ranking"), e.get("ranking_total"),
            e.get("custom_text", common.get("custom_text", "")),
            common.get("layout"), e.get("avg_seconds"),
            e.get("logo_bytes", common.get("logo_bytes")),
            e.get("qr_url", common.get("qr_url", "")),
            common.get("qr_caption", ""),
        )
        c.showPage()
    c.save()
    return buf.getvalue()
