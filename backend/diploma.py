"""Diploma PDF generation.

If a template image is uploaded in admin, name/time/school/quiz are overlaid on it.
Otherwise a built-in festive diploma (PT/EN) is rendered using admin-configurable texts.
Emojis in the configurable texts are rendered with a bundled monochrome emoji font.
"""
import io
import os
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


def _draw_centred(c, cx, y, text, font, size, emoji_size=None):
    """Draw a centred string mixing a base font with the emoji font for emoji chars."""
    if not text:
        return
    emoji_size = emoji_size or size
    runs = _runs(text)
    if not _EMOJI_OK:
        runs = [("".join(s for s, _ in runs), False)]
    total = 0
    for seg, is_e in runs:
        f = EMOJI_FONT if (is_e and _EMOJI_OK) else font
        sz = emoji_size if is_e else size
        total += pdfmetrics.stringWidth(seg, f, sz)
    x = cx - total / 2
    for seg, is_e in runs:
        f = EMOJI_FONT if (is_e and _EMOJI_OK) else font
        sz = emoji_size if is_e else size
        c.setFont(f, sz)
        c.drawString(x, y, seg)
        x += pdfmetrics.stringWidth(seg, f, sz)


def _draw_designed_diploma(c, w, h, name, final_seconds, school, quiz_name, lang,
                           title, subtitle, footer, text_color):
    accent = "#FF6B6B"
    gold = "#FFD93D"
    ink = text_color or "#0B1D3A"
    # Background
    c.setFillColor(HexColor("#FDFBF7"))
    c.rect(0, 0, w, h, fill=1, stroke=0)
    # Decorative double border
    c.setStrokeColor(HexColor(ink))
    c.setLineWidth(3)
    c.rect(28, 28, w - 56, h - 56, fill=0, stroke=1)
    c.setStrokeColor(HexColor(gold))
    c.setLineWidth(1.5)
    c.rect(38, 38, w - 76, h - 76, fill=0, stroke=1)
    # Corner dots
    c.setFillColor(HexColor(accent))
    for cx, cy in [(50, 50), (w - 50, 50), (50, h - 50), (w - 50, h - 50)]:
        c.circle(cx, cy, 6, fill=1, stroke=0)
    # Title
    c.setFillColor(HexColor(accent))
    _draw_centred(c, w / 2, h - 130, title or ("NATALMÁTICO" if lang != "en" else "X-MATHS Challenge"),
                  "Helvetica-Bold", 40)
    # Subtitle
    c.setFillColor(HexColor(ink))
    _draw_centred(c, w / 2, h - 165, subtitle or ("Diploma de Participação" if lang != "en" else "Certificate of Participation"),
                  "Helvetica", 18)
    # "Awarded to" label
    _draw_centred(c, w / 2, h - 225, "Atribuído a" if lang != "en" else "Awarded to", "Helvetica-Oblique", 14)
    # Name
    _draw_centred(c, w / 2, h - 270, name or "", "Helvetica-Bold", 40)
    # Underline under name
    c.setStrokeColor(HexColor(gold))
    c.setLineWidth(2)
    c.line(w / 2 - 200, h - 282, w / 2 + 200, h - 282)
    # School + quiz
    c.setFillColor(HexColor(ink))
    if school:
        _draw_centred(c, w / 2, h - 312, school, "Helvetica", 15)
    if quiz_name:
        _draw_centred(c, w / 2, h - 338, quiz_name, "Helvetica-Bold", 15)
    # Final time
    label = ("Tempo final: " if lang != "en" else "Final time: ") + f"{final_seconds:.1f}s"
    _draw_centred(c, w / 2, h - 380, label, "Helvetica-Bold", 20)
    # Footer
    if footer:
        _draw_centred(c, w / 2, 70, footer, "Helvetica-Oblique", 13)


def generate_diploma_pdf(template_bytes: bytes | None, name: str, final_seconds: float,
                         school: str, quiz_name: str, lang: str = "pt",
                         name_y_pct: float = 0.55, time_y_pct: float = 0.40,
                         name_size: int = 36, time_size: int = 24,
                         text_color: str = "#0B1D3A",
                         title: str = "", subtitle: str = "", footer: str = "") -> bytes:
    buf = io.BytesIO()
    page = landscape(A4)  # 842 x 595 pt
    w, h = page
    c = canvas.Canvas(buf, pagesize=page)

    if template_bytes:
        # Overlay mode on uploaded template image
        try:
            img = ImageReader(io.BytesIO(template_bytes))
            c.drawImage(img, 0, 0, width=w, height=h, preserveAspectRatio=False, mask='auto')
        except Exception:
            c.setFillColor(HexColor("#FDFBF7"))
            c.rect(0, 0, w, h, fill=1, stroke=0)
        c.setFillColor(HexColor(text_color))
        _draw_centred(c, w / 2, h * name_y_pct, name or "", "Helvetica-Bold", name_size)
        label = ("Tempo final: " if lang != "en" else "Final time: ") + f"{final_seconds:.1f}s"
        _draw_centred(c, w / 2, h * time_y_pct, label, "Helvetica", time_size)
        if school:
            _draw_centred(c, w / 2, h * time_y_pct - 30, school, "Helvetica-Oblique", time_size - 6)
        if quiz_name:
            _draw_centred(c, w / 2, h * time_y_pct - 55, quiz_name, "Helvetica", time_size - 8)
    else:
        # Built-in designed diploma using admin texts
        _draw_designed_diploma(c, w, h, name, final_seconds, school, quiz_name, lang,
                               title, subtitle, footer, text_color)

    c.showPage()
    c.save()
    return buf.getvalue()
