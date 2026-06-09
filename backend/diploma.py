"""Diploma PDF generation.

If a template image is uploaded in admin, name/time/school/quiz are overlaid on it.
Otherwise a built-in festive diploma (PT/EN) is rendered using admin-configurable texts.
"""
import io
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader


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
    c.setFont("Helvetica-Bold", 40)
    c.drawCentredString(w / 2, h - 130, title or ("NATALMÁTICO" if lang != "en" else "X-MATHS Challenge"))
    # Subtitle
    c.setFillColor(HexColor(ink))
    c.setFont("Helvetica", 18)
    c.drawCentredString(w / 2, h - 165, subtitle or ("Diploma de Participação" if lang != "en" else "Certificate of Participation"))
    # "Awarded to" label
    c.setFillColor(HexColor(ink))
    c.setFont("Helvetica-Oblique", 14)
    c.drawCentredString(w / 2, h - 225, "Atribuído a" if lang != "en" else "Awarded to")
    # Name
    c.setFillColor(HexColor(ink))
    c.setFont("Helvetica-Bold", 40)
    c.drawCentredString(w / 2, h - 270, name or "")
    # Underline under name
    c.setStrokeColor(HexColor(gold))
    c.setLineWidth(2)
    c.line(w / 2 - 200, h - 282, w / 2 + 200, h - 282)
    # School + quiz
    c.setFillColor(HexColor(ink))
    if school:
        c.setFont("Helvetica", 15)
        c.drawCentredString(w / 2, h - 312, school)
    if quiz_name:
        c.setFont("Helvetica-Bold", 15)
        c.drawCentredString(w / 2, h - 338, quiz_name)
    # Final time chip
    label = ("Tempo final: " if lang != "en" else "Final time: ") + f"{final_seconds:.1f}s"
    c.setFillColor(HexColor(ink))
    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(w / 2, h - 380, label)
    # Footer
    if footer:
        c.setFillColor(HexColor(ink))
        c.setFont("Helvetica-Oblique", 13)
        c.drawCentredString(w / 2, 70, footer)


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
        c.setFont("Helvetica-Bold", name_size)
        c.drawCentredString(w / 2, h * name_y_pct, name or "")
        c.setFont("Helvetica", time_size)
        label = ("Tempo final: " if lang != "en" else "Final time: ") + f"{final_seconds:.1f}s"
        c.drawCentredString(w / 2, h * time_y_pct, label)
        if school:
            c.setFont("Helvetica-Oblique", time_size - 6)
            c.drawCentredString(w / 2, h * time_y_pct - 30, school)
        if quiz_name:
            c.setFont("Helvetica", time_size - 8)
            c.drawCentredString(w / 2, h * time_y_pct - 55, quiz_name)
    else:
        # Built-in designed diploma using admin texts
        _draw_designed_diploma(c, w, h, name, final_seconds, school, quiz_name, lang,
                               title, subtitle, footer, text_color)

    c.showPage()
    c.save()
    return buf.getvalue()
