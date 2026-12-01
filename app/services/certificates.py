"""
Certificates of participation (PDF, made with ReportLab).

A student gets a certificate when:
    their registration is 'registered'  AND  they were checked in (attended)
    AND  the event is completed.

issue_certificate(reg)  -> the Certificate row (created the first time, with a unique number)
certificate_pdf(cert)   -> path of the PDF file (drawn the first time, then reused)
"""
import os
from datetime import datetime

from flask import current_app
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas

from app.extensions import db
from app.models import Certificate

# The CEMS colours (same as the CSS variables in cems.css)
SKY = colors.HexColor("#1A8FD6")
SKY_LIGHT = colors.HexColor("#CDEBFC")
ICE = colors.HexColor("#E3F3FD")
ORANGE = colors.HexColor("#FF8A1F")
INK = colors.HexColor("#0F2A3D")
MUTED = colors.HexColor("#5A6B7A")


def is_eligible(reg):
    return reg.status == "registered" and reg.attended and reg.event.time_status == "completed"


def certificate_number(reg):
    """Unique and easy to read: CERT-<year>-<registration id with 6 digits>, e.g. CERT-2026-000042.
    Unique because every registration has a different id."""
    return f"CERT-{reg.event.start_at.year}-{reg.id:06d}"


def issue_certificate(reg):
    """Return the student's certificate for this registration, creating it the first time."""
    if not is_eligible(reg):
        return None
    if reg.certificate is None:
        reg.certificate = Certificate(certificate_no=certificate_number(reg), issued_at=datetime.now())
        db.session.commit()
    return reg.certificate


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

def draw_logo(pdf, x, y, size):
    """The CEMS logo drawn with shapes (same design as partials/_logo.html):
    sky rounded square, white 'C', small orange square."""
    pdf.setFillColor(SKY)
    pdf.roundRect(x, y, size, size, size * 0.3, stroke=0, fill=1)
    pdf.setStrokeColor(colors.white)
    pdf.setLineWidth(size * 0.12)
    pdf.setLineCap(1)                                         # round ends
    # 'C' = arc from 45° to 315° around the centre (leaves the right side open)
    r = size * 0.24
    cx, cy = x + size * 0.44, y + size * 0.5
    pdf.arc(cx - r, cy - r, cx + r, cy + r, startAng=45, extent=270)
    pdf.setFillColor(ORANGE)
    pdf.roundRect(x + size * 0.63, y + size * 0.44, size * 0.12, size * 0.12, size * 0.035, stroke=0, fill=1)


def certificate_pdf(cert):
    """Draw the certificate once and save it; later downloads reuse the same file."""
    folder = current_app.config["CERTIFICATE_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{cert.certificate_no}.pdf")
    if os.path.exists(path):
        return path

    reg = cert.registration
    student, event = reg.user, reg.event
    width, height = landscape(A4)                             # 842 x 595 points
    pdf = canvas.Canvas(path, pagesize=landscape(A4))
    pdf.setTitle(f"Certificate {cert.certificate_no}")
    pdf.setAuthor("CEMS – College Event Management System")

    # background + soft frame
    pdf.setFillColor(ICE)
    pdf.rect(0, 0, width, height, stroke=0, fill=1)
    pdf.setFillColor(colors.white)
    pdf.roundRect(30, 30, width - 60, height - 60, 28, stroke=0, fill=1)
    pdf.setFillColor(SKY_LIGHT)
    pdf.roundRect(30, height - 150, width - 60, 120, 28, stroke=0, fill=1)

    # logo + name
    draw_logo(pdf, 60, height - 125, 70)
    pdf.setFillColor(INK)
    pdf.setFont("Helvetica-Bold", 30)
    pdf.drawString(145, height - 88, "CEMS")
    pdf.setFont("Helvetica", 12)
    pdf.setFillColor(MUTED)
    pdf.drawString(145, height - 108, "College Event Management System")

    # main text, centred
    centre = width / 2
    pdf.setFillColor(INK)
    pdf.setFont("Helvetica-Bold", 34)
    pdf.drawCentredString(centre, height - 215, "Certificate of Participation")
    pdf.setFont("Helvetica", 15)
    pdf.setFillColor(MUTED)
    pdf.drawCentredString(centre, height - 255, "This is to certify that")
    pdf.setFont("Helvetica-Bold", 30)
    pdf.setFillColor(SKY)
    pdf.drawCentredString(centre, height - 300, student.name)
    pdf.setFont("Helvetica", 15)
    pdf.setFillColor(MUTED)
    details = f"{student.department or ''} {student.semester or ''} Semester · Roll no. {student.roll_no or '–'}"
    pdf.drawCentredString(centre, height - 325, details)
    pdf.drawCentredString(centre, height - 360, "has participated in")
    pdf.setFont("Helvetica-Bold", 22)
    pdf.setFillColor(INK)
    pdf.drawCentredString(centre, height - 395, event.title)
    pdf.setFont("Helvetica", 14)
    pdf.setFillColor(MUTED)
    pdf.drawCentredString(centre, height - 420,
                          f"held on {event.start_at.strftime('%d %B %Y')} at {event.venue}")

    # bottom: number + date (left), signature (right), orange accent
    pdf.setFillColor(ORANGE)
    pdf.rect(60, 120, 40, 4, stroke=0, fill=1)
    pdf.setFillColor(INK)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(60, 100, f"Certificate no. {cert.certificate_no}")
    pdf.setFont("Helvetica", 11)
    pdf.setFillColor(MUTED)
    pdf.drawString(60, 82, f"Issued on {cert.issued_at.strftime('%d %B %Y')}")

    pdf.setStrokeColor(INK)
    pdf.setLineWidth(1)
    pdf.line(width - 280, 110, width - 60, 110)
    pdf.setFillColor(INK)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawCentredString(width - 170, 92, event.organizer.name)
    pdf.setFont("Helvetica", 11)
    pdf.setFillColor(MUTED)
    pdf.drawCentredString(width - 170, 76, "Event Organizer")

    pdf.showPage()
    pdf.save()
    return path
