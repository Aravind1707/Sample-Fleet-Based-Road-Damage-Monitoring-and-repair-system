from sqlalchemy.orm import Session
from ..models import AuditLog


def log_event(db: Session, event_type: str, source: str, details: str):
    log = AuditLog(event_type=event_type, source=source, details=details)
    db.add(log)
    db.commit()
