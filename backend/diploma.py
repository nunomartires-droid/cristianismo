"""Diploma PDF generation - overlays name + final time on uploaded template image."""
import io
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader


def generate_diploma_pdf(template_bytes: bytes | None, name: str, final_seconds: float,
                         school: str, quiz_name: str, lang: str = "pt",
                         name_y_pct: float = 0.55, time_y_pct: float = 0.40,
                         name_size: int = 36, time_size: int = 24,
                         text_color: str = "#0B1D3A") -> bytes:
    buf = io.BytesIO()
    page = landscape(A4)  # 842 x 595 pt
    w, h = page
    c = canvas.Canvas(buf, pagesize=page)
    # Background
    if template_bytes:
        try:
            img = ImageReader(io.BytesIO(template_bytes))
            c.drawImage(img, 0, 0, width=w, height=h, preserveAspectRatio=False, mask='auto')
        except Exception:
            c.setFillColor(HexColor("#FDFBF7"))
            c.rect(0, 0, w, h, fill=1, stroke=0)
    else:
        c.setFillColor(HexColor("#FDFBF7"))
        c.rect(0, 0, w, h, fill=1, stroke=0)
        c.setFillColor(HexColor("#FF6B6B"))
        c.setFont("Helvetica-Bold", 30)
        title = "NATALMÁTICO 2026" if lang == "pt" else "X-MATHS Challenge 2026"
        c.drawCentredString(w / 2, h - 90, title)
        c.setFillColor(HexColor("#0B1D3A"))
        c.setFont("Helvetica", 16)
        c.drawCentredString(w / 2, h - 130, "Diploma de Participação" if lang == "pt" else "Certificate of Participation")
    # Name
    c.setFillColor(HexColor(text_color))
    c.setFont("Helvetica-Bold", name_size)
    c.drawCentredString(w / 2, h * name_y_pct, name or "")
    # Time
    c.setFont("Helvetica", time_size)
    label = ("Tempo final: " if lang == "pt" else "Final time: ") + f"{final_seconds:.1f}s"
    c.drawCentredString(w / 2, h * time_y_pct, label)
    if school:
        c.setFont("Helvetica-Oblique", time_size - 6)
        c.drawCentredString(w / 2, h * time_y_pct - 30, school)
    if quiz_name:
        c.setFont("Helvetica", time_size - 8)
        c.drawCentredString(w / 2, h * time_y_pct - 55, quiz_name)
    c.showPage()
    c.save()
    return buf.getvalue()
