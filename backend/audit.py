from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime
from . import models
from .deps import get_db, require_role

router = APIRouter(prefix="/audit", tags=["audit"])

def write_audit_event(
    db: Session,
    event_type: str,
    description: str,
    user_id: int = None,
    vehicle_id: str = None,
    segment_id: int = None,
):
    log = models.AuditLog(
        event_type=event_type,
        user_id=user_id,
        vehicle_id=vehicle_id,
        segment_id=segment_id,
        description=description,
        timestamp=datetime.utcnow(),
    )
    db.add(log)
    db.commit()

@router.get("/logs")
def list_audit_logs(
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    logs = db.query(models.AuditLog).order_by(models.AuditLog.timestamp.desc()).limit(200).all()
    return [
        {
            "id": log.id,
            "event_type": log.event_type,
            "description": log.description,
            "user_id": log.user_id,
            "vehicle_id": log.vehicle_id,
            "segment_id": log.segment_id,
            "timestamp": log.timestamp.isoformat(),
        }
        for log in logs
    ]
