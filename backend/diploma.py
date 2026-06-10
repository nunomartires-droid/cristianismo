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
                           title, subtitle, footer, text_color, score=None, ranking=None,
                           ranking_total=None, custom_text=""):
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
    _draw_centred(c, w / 2, h - 120, title or ("NATALMÁTICO" if lang != "en" else "X-MATHS Challenge"),
                  "Helvetica-Bold", 38)
    # Subtitle
    c.setFillColor(HexColor(ink))
    _draw_centred(c, w / 2, h - 152, subtitle or ("Diploma de Participação" if lang != "en" else "Certificate of Participation"),
                  "Helvetica", 17)
    # "Awarded to" label
    _draw_centred(c, w / 2, h - 205, "Atribuído a" if lang != "en" else "Awarded to", "Helvetica-Oblique", 13)
    # Name
    _draw_centred(c, w / 2, h - 248, name or "", "Helvetica-Bold", 38)
    # Underline under name
    c.setStrokeColor(HexColor(gold))
    c.setLineWidth(2)
    c.line(w / 2 - 200, h - 260, w / 2 + 200, h - 260)
    # School + custom text + quiz
    c.setFillColor(HexColor(ink))
    cur_y = h - 288
    if school:
        _draw_centred(c, w / 2, cur_y, school, "Helvetica", 14)
        cur_y -= 23
    if custom_text:
        for line in str(custom_text).split("\n"):
            _draw_centred(c, w / 2, cur_y, line.strip(), "Helvetica-Oblique", 12)
            cur_y -= 18
    if quiz_name:
        _draw_centred(c, w / 2, cur_y, quiz_name, "Helvetica-Bold", 14)
        cur_y -= 30
    # Final time (global, with penalties)
    label = ("Tempo final: " if lang != "en" else "Final time: ") + f"{final_seconds:.1f}s"
    _draw_centred(c, w / 2, cur_y - 4, label, "Helvetica-Bold", 18)
    # Ranking position pill
    if ranking is not None:
        pos = (f"{ranking}\u00ba" if lang != "en" else f"#{ranking}")
        if ranking_total:
            pos += (f" de {ranking_total}" if lang != "en" else f" of {ranking_total}")
        chip = (("Posi\u00e7\u00e3o no ranking: " if lang != "en" else "Ranking position: ") + pos)
        c.setFont("Helvetica-Bold", 12)
        bw = pdfmetrics.stringWidth(chip, "Helvetica-Bold", 12) + 28
        x = w / 2 - bw / 2
        y = cur_y - 40
        c.setFillColor(HexColor("#0B1D3A"))
        c.roundRect(x, y - 8, bw, 26, 13, fill=1, stroke=0)
        c.setFillColor(HexColor("#FFD93D"))
        c.drawString(x + 14, y, chip)
    # Footer
    if footer:
        c.setFillColor(HexColor(ink))
        _draw_centred(c, w / 2, 64, footer, "Helvetica-Oblique", 13)


def _render_page(c, w, h, template_bytes, name, final_seconds, school, quiz_name, lang,
                 name_y_pct, time_y_pct, name_size, time_size, text_color,
                 title, subtitle, footer, score, ranking, ranking_total, custom_text=""):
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
        cy = h * time_y_pct - 30
        if school:
            _draw_centred(c, w / 2, cy, school, "Helvetica-Oblique", time_size - 6)
            cy -= 22
        if custom_text:
            for line in str(custom_text).split("\n"):
                _draw_centred(c, w / 2, cy, line.strip(), "Helvetica-Oblique", max(time_size - 10, 10))
                cy -= 18
        if quiz_name:
            _draw_centred(c, w / 2, cy, quiz_name, "Helvetica", time_size - 8)
            cy -= 26
        if ranking is not None:
            pos = (f"{ranking}\u00ba" if lang != "en" else f"#{ranking}")
            if ranking_total:
                pos += (f" de {ranking_total}" if lang != "en" else f" of {ranking_total}")
            txt = ("Posi\u00e7\u00e3o no ranking: " if lang != "en" else "Ranking position: ") + pos
            _draw_centred(c, w / 2, cy, txt, "Helvetica-Bold", max(time_size - 8, 11))
    else:
        # Built-in designed diploma using admin texts
        _draw_designed_diploma(c, w, h, name, final_seconds, school, quiz_name, lang,
                               title, subtitle, footer, text_color,
                               score=score, ranking=ranking, ranking_total=ranking_total,
                               custom_text=custom_text)


def generate_diploma_pdf(template_bytes: bytes | None, name: str, final_seconds: float,
                         school: str, quiz_name: str, lang: str = "pt",
                         name_y_pct: float = 0.55, time_y_pct: float = 0.40,
                         name_size: int = 36, time_size: int = 24,
                         text_color: str = "#0B1D3A",
                         title: str = "", subtitle: str = "", footer: str = "",
                         score=None, ranking=None, ranking_total=None, custom_text="") -> bytes:
    buf = io.BytesIO()
    page = landscape(A4)  # 842 x 595 pt
    w, h = page
    c = canvas.Canvas(buf, pagesize=page)
    _render_page(c, w, h, template_bytes, name, final_seconds, school, quiz_name, lang,
                 name_y_pct, time_y_pct, name_size, time_size, text_color,
                 title, subtitle, footer, score, ranking, ranking_total, custom_text)
    c.showPage()
    c.save()
    return buf.getvalue()


def generate_diplomas_pdf(entries: list, common: dict) -> bytes:
    """Render one diploma page per entry into a single PDF.

    `entries` is a list of dicts with keys: name, final_seconds, school, quiz_name,
    score, ranking, ranking_total. `common` holds shared style/text kwargs.
    """
    buf = io.BytesIO()
    page = landscape(A4)
    w, h = page
    c = canvas.Canvas(buf, pagesize=page)
    for e in entries:
        _render_page(
            c, w, h, common.get("template_bytes"),
            e.get("name", ""), float(e.get("final_seconds", 0)),
            e.get("school", ""), e.get("quiz_name", ""), common.get("lang", "pt"),
            common.get("name_y_pct", 0.55), common.get("time_y_pct", 0.40),
            common.get("name_size", 36), common.get("time_size", 24),
            common.get("text_color", "#0B1D3A"),
            common.get("title", ""), common.get("subtitle", ""), common.get("footer", ""),
            e.get("score"), e.get("ranking"), e.get("ranking_total"), common.get("custom_text", ""),
        )
        c.showPage()
    c.save()
    return buf.getvalue()
