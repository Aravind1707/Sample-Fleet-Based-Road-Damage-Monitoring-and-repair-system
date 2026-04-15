from sqlalchemy.orm import Session
from . import models

def generate_complaint_pdf(complaint: models.Complaint, segment: models.Segment, db: Session) -> bytes:
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        import io

        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=letter)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(72, 750, "Road Damage Complaint Report")
        c.setFont("Helvetica", 12)
        c.drawString(72, 720, f"Complaint ID: {complaint.id}")
        c.drawString(72, 700, f"Segment ID: {segment.id}")
        c.drawString(72, 680, f"Location: ({segment.lat_key}, {segment.lon_key})")
        c.drawString(72, 660, f"Severity: {complaint.severity}")
        c.drawString(72, 640, f"Damage Type: {complaint.damage_type}")
        c.drawString(72, 620, f"Status: {complaint.status}")
        c.drawString(72, 600, f"Remarks: {complaint.remarks or 'N/A'}")
        c.drawString(72, 580, f"Cumulative Damage Score: {segment.cumulative_damage:.4f}")
        c.drawString(72, 560, f"Created At: {complaint.created_at.isoformat()}")
        c.save()
        return buffer.getvalue()
    except ImportError:
        return b"PDF generation not available (reportlab not installed)"
