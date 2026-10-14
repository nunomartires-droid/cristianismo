"""Printable quiz sheet PDF.

Renders one page per active question, mirroring the in-game 3-zone layout:
  Zone 1 (left)   : time + penalties labels, but with NO values (blank placeholders).
  Zone 2 (center) : the question image.
  Zone 3 (right)  : the question text + answer options (A, B, C, ...).

Column proportions follow the admin-configured quiz layout (quiz_col_left/center/right).
"""
import io
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader, simpleSplit

INK = "#0B1D3A"
MUTED = "#8A93A6"
RED = "#E63946"
GREEN = "#2D9C5A"
CARD_BG = "#F1F5F9"
PAGE_BG = "#FDFBF7"


def _clamp(v, lo, hi, default):
    try:
        n = float(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, n))


def _draw_placeholder_line(c, x, y, width):
    """A faint dashed line standing in for an empty (blank) value."""
    c.setStrokeColor(HexColor("#CBD2DE"))
    c.setLineWidth(1.4)
    c.setDash(3, 3)
    c.line(x, y, x + width, y)
    c.setDash()


def _draw_left_zone(c, x, w, top, bottom, idx, total, lang):
    """Time + penalties labels with blank values, plus the question counter."""
    y = top - 14
    # Tempo restante
    c.setFillColor(HexColor(GREEN))
    c.setFont("Helvetica-Bold", 9)
    c.drawString(x, y, ("TEMPO RESTANTE" if lang != "en" else "TIME LEFT"))
    _draw_placeholder_line(c, x, y - 18, min(w, 90))
    c.setFillColor(HexColor(MUTED))
    c.setFont("Helvetica", 8)
    c.drawString(x + min(w, 90) - 14, y - 16, "s")

    # Penalizações
    y -= 56
    c.setFillColor(HexColor(RED))
    c.setFont("Helvetica-Bold", 9)
    c.drawString(x, y, ("PENALIZAÇÕES" if lang != "en" else "PENALTIES"))
    _draw_placeholder_line(c, x, y - 18, min(w, 90))
    c.setFillColor(HexColor(MUTED))
    c.setFont("Helvetica", 8)
    c.drawString(x + min(w, 90) - 14, y - 16, "s")

    # Question counter
    y -= 56
    c.setFillColor(HexColor(MUTED))
    c.setFont("Helvetica-Bold", 9)
    c.drawString(x, y, ("PERGUNTA" if lang != "en" else "QUESTION"))
    c.setFillColor(HexColor(INK))
    c.setFont("Helvetica-Bold", 14)
    c.drawString(x, y - 20, f"{idx} {'de' if lang != 'en' else 'of'} {total}")


def _draw_image_zone(c, x, w, top, bottom, image_bytes):
    """Draw the question image centred and contained inside a white card."""
    h = top - bottom
    # white card
    c.setFillColor(HexColor("#FFFFFF"))
    c.setStrokeColor(HexColor("#E2E8F0"))
    c.setLineWidth(1)
    c.roundRect(x, bottom, w, h, 14, fill=1, stroke=1)
    if not image_bytes:
        return
    try:
        img = ImageReader(io.BytesIO(image_bytes))
        iw, ih = img.getSize()
        pad = 16
        max_w, max_h = w - 2 * pad, h - 2 * pad
        ratio = min(max_w / iw, max_h / ih)
        dw, dh = iw * ratio, ih * ratio
        dx = x + (w - dw) / 2
        dy = bottom + (h - dh) / 2
        c.drawImage(img, dx, dy, width=dw, height=dh, preserveAspectRatio=True, mask="auto")
    except Exception:
        pass


def _draw_right_zone(c, x, w, top, bottom, question, options, lang):
    """Question text + answer options (letter badge + wrapped text)."""
    y = top
    # Question text
    c.setFillColor(HexColor(INK))
    q_size = 15
    for line in simpleSplit(question or "", "Helvetica-Bold", q_size, w):
        if y < bottom:
            break
        c.setFont("Helvetica-Bold", q_size)
        c.drawString(x, y - q_size, line)
        y -= q_size * 1.3
    y -= 14

    # Options
    opt_size = 12
    badge = 22
    gap_in = 10
    text_x = x + badge + gap_in
    text_w = w - badge - gap_in - 16
    for i, opt in enumerate(options):
        lines = simpleSplit(str(opt), "Helvetica", opt_size, text_w) or [""]
        box_h = max(badge + 12, len(lines) * opt_size * 1.3 + 14)
        box_top = y
        box_bottom = y - box_h
        if box_bottom < bottom:
            break
        # option card
        c.setFillColor(HexColor(CARD_BG))
        c.setStrokeColor(HexColor("#D7DEE8"))
        c.setLineWidth(1)
        c.roundRect(x, box_bottom, w, box_h, 10, fill=1, stroke=1)
        # letter badge
        bx, by = x + 8, box_top - 8 - badge
        c.setFillColor(HexColor(INK))
        c.roundRect(bx, by, badge, badge, 6, fill=1, stroke=0)
        c.setFillColor(HexColor("#FFFFFF"))
        c.setFont("Helvetica-Bold", 13)
        c.drawCentredString(bx + badge / 2, by + badge / 2 - 5, chr(65 + i))
        # option text
        c.setFillColor(HexColor(INK))
        ty = box_top - 8 - opt_size
        for line in lines:
            c.setFont("Helvetica", opt_size)
            c.drawString(text_x, ty, line)
            ty -= opt_size * 1.3
        y = box_bottom - 10


def generate_quiz_sheet_pdf(questions: list, quiz_name: str, lang: str = "pt",
                            col_left=2, col_center=11, col_right=5) -> bytes:
    buf = io.BytesIO()
    page = landscape(A4)  # 842 x 595 pt
    w, h = page
    c = canvas.Canvas(buf, pagesize=page)

    margin = 30
    gap = 22
    header_h = 34
    cl = _clamp(col_left, 1, 16, 2)
    cc = _clamp(col_center, 1, 16, 11)
    cr = _clamp(col_right, 1, 16, 5)
    total_fr = cl + cc + cr
    avail = w - 2 * margin - 2 * gap
    left_w = avail * cl / total_fr
    center_w = avail * cc / total_fr
    right_w = avail * cr / total_fr
    left_x = margin
    center_x = left_x + left_w + gap
    right_x = center_x + center_w + gap

    content_top = h - margin - header_h
    content_bottom = margin

    for n, q in enumerate(questions, start=1):
        # page background
        c.setFillColor(HexColor(PAGE_BG))
        c.rect(0, 0, w, h, fill=1, stroke=0)
        # header: quiz name
        c.setFillColor(HexColor(INK))
        c.setFont("Helvetica-Bold", 16)
        c.drawString(margin, h - margin - 16, quiz_name or "")

        opts_raw = (
            q.get("options_en") if lang == "en"
            else (q.get("options_br") or q.get("options_pt")) if lang == "br"
            else q.get("options_pt")
        ) or []
        options = [str(o) for o in opts_raw if o and str(o).strip()]
        question_text = (
            q.get("question_en") if lang == "en"
            else (q.get("question_br") or q.get("question_pt")) if lang == "br"
            else q.get("question_pt")
        ) or ""
        image_bytes = q.get("image_bytes")

        _draw_left_zone(c, left_x, left_w, content_top, content_bottom, n, len(questions), lang)
        _draw_image_zone(c, center_x, center_w, content_top, content_bottom, image_bytes)
        _draw_right_zone(c, right_x, right_w, content_top, content_bottom, question_text, options, lang)

        c.showPage()

    c.save()
    return buf.getvalue()
