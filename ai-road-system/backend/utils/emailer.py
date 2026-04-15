import smtplib
from email.mime.text import MIMEText
from ..config import settings


def send_alert_email(segment_id: str, damage_score: float, road_name: str = "Unknown"):
    if not settings.SMTP_USER or not settings.ALERT_EMAIL:
        return  # Skip if not configured
    msg = MIMEText(
        f"CRITICAL ROAD DAMAGE ALERT\n\n"
        f"Segment: {segment_id}\n"
        f"Road: {road_name}\n"
        f"Damage Score: {damage_score:.2f}\n\n"
        f"Immediate repair required."
    )
    msg["Subject"] = f"[ALERT] Critical Road Damage - {segment_id}"
    msg["From"] = settings.SMTP_USER
    msg["To"] = settings.ALERT_EMAIL
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
    except Exception as e:
        print(f"Email error: {e}")
