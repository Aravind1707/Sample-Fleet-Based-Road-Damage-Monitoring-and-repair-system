from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List
from . import models, schemas
from .deps import get_db, get_current_user, require_role
from .config import settings
from .route import get_or_create_route
from .segment import get_or_create_segment
from .gis import reverse_geocode, get_or_create_road
from .damage import compute_damage_increment
from .decision import make_decision
from .emailer import send_email
from .gov_api import push_to_gov_api
from .audit import write_audit_event
from .prediction import predict_segment_score
from .temporal import compute_growth_rate
from .report import generate_complaint_pdf

router = APIRouter(prefix="/vehicle", tags=["vehicle"])

async def _process_vehicle_data(data: schemas.VehicleData, db: Session) -> schemas.VehicleDataResponse:
    if not (-90 <= data.lat <= 90) or not (-180 <= data.lon <= 180):
        raise HTTPException(status_code=422, detail="Invalid coordinates")

    vehicle = db.query(models.Vehicle).filter(models.Vehicle.vehicle_id == data.vehicle_id).first()
    if vehicle is None:
        vehicle = models.Vehicle(vehicle_id=data.vehicle_id)
        db.add(vehicle)
    vehicle.last_seen = data.timestamp
    db.commit()

    gps_point = models.GPSPoint(vehicle_id=data.vehicle_id, lat=data.lat, lon=data.lon, timestamp=data.timestamp)
    db.add(gps_point)
    db.commit()

    route_id = get_or_create_route(db, data.vehicle_id, data.lat, data.lon, data.timestamp)

    seq = db.query(models.RoutePoint).filter(models.RoutePoint.route_id == route_id).count()
    route_point = models.RoutePoint(
        route_id=route_id, lat=data.lat, lon=data.lon, timestamp=data.timestamp, sequence=seq
    )
    db.add(route_point)
    db.commit()

    segment = get_or_create_segment(db, data.lat, data.lon)

    road_name = await reverse_geocode(data.lat, data.lon)
    road = get_or_create_road(db, road_name)
    if segment.road_id is None:
        segment.road_id = road.id
        db.commit()

    increment = compute_damage_increment(data.damage_score, data.confidence, str(data.severity))
    segment.cumulative_damage = (segment.cumulative_damage or 0.0) + increment
    segment.last_updated = data.timestamp
    db.commit()

    observation = models.DamageObservation(
        vehicle_id=data.vehicle_id,
        segment_id=segment.id,
        lat=data.lat,
        lon=data.lon,
        severity=str(data.severity),
        damage_type=data.damage_type,
        confidence=data.confidence,
        raw_score=data.damage_score,
        timestamp=data.timestamp,
    )
    db.add(observation)
    db.commit()

    severity, action, is_critical = make_decision(segment, settings)

    if is_critical:
        complaint = models.Complaint(
            segment_id=segment.id,
            vehicle_id=data.vehicle_id,
            severity=severity,
            damage_type=data.damage_type,
            status="open",
        )
        db.add(complaint)
        db.commit()
        send_email(
            to="admin@example.com",
            subject=f"Critical Road Damage at segment {segment.id}",
            body=f"Segment {segment.id} at ({segment.lat_key},{segment.lon_key}) has critical damage score {segment.cumulative_damage:.4f}.",
        )
        push_to_gov_api({
            "segment_id": segment.id,
            "lat": segment.lat_key,
            "lon": segment.lon_key,
            "severity": severity,
            "damage_type": data.damage_type,
        })
        write_audit_event(
            db,
            event_type="critical_damage",
            description=f"Critical damage detected at segment {segment.id}",
            vehicle_id=data.vehicle_id,
            segment_id=segment.id,
        )

    predicted = predict_segment_score(segment, db)
    growth = compute_growth_rate(segment, db)

    segment.repair_priority = severity
    db.commit()

    return schemas.VehicleDataResponse(
        prediction=predicted,
        growth=growth,
        segment_id=segment.id,
        route_id=route_id,
        severity=severity,
        action=action,
        damage_score=data.damage_score,
    )

@router.post("/upload", response_model=schemas.VehicleDataResponse)
async def upload(data: schemas.VehicleData, db: Session = Depends(get_db)):
    return await _process_vehicle_data(data, db)

@router.get("/predict/segment/{segment_id}", response_model=schemas.SegmentPrediction)
def get_segment_prediction(segment_id: int, db: Session = Depends(get_db)):
    segment = db.query(models.Segment).filter(models.Segment.id == segment_id).first()
    if not segment:
        raise HTTPException(status_code=404, detail="Segment not found")
    predicted = predict_segment_score(segment, db)
    growth = compute_growth_rate(segment, db)
    from .config import settings as cfg
    if predicted >= cfg.PREDICTION_THRESHOLD_CRITICAL:
        severity, action = "Critical", "Immediate repair required"
    elif predicted >= cfg.PREDICTION_THRESHOLD_HIGH:
        severity, action = "High", "Schedule repair"
    else:
        severity, action = "Low", "Monitor"
    return schemas.SegmentPrediction(
        segment_id=segment.id,
        predicted_score=predicted,
        severity=severity,
        action=action,
        growth_rate=growth,
    )

@router.get("/route/{route_id}/points")
def get_route_points(route_id: int, db: Session = Depends(get_db)):
    points = (
        db.query(models.RoutePoint)
        .filter(models.RoutePoint.route_id == route_id)
        .order_by(models.RoutePoint.sequence)
        .all()
    )
    return [
        {"id": p.id, "lat": p.lat, "lon": p.lon, "timestamp": p.timestamp.isoformat(), "sequence": p.sequence}
        for p in points
    ]

@router.get("/complaints")
def list_complaints(
    db: Session = Depends(get_db),
    current_user=Depends(require_role("manager", "admin")),
):
    complaints = db.query(models.Complaint).order_by(models.Complaint.created_at.desc()).all()
    return [
        {
            "id": c.id,
            "segment_id": c.segment_id,
            "vehicle_id": c.vehicle_id,
            "severity": c.severity,
            "damage_type": c.damage_type,
            "status": c.status,
            "remarks": c.remarks,
            "created_at": c.created_at.isoformat(),
        }
        for c in complaints
    ]

@router.post("/complaints/{complaint_id}/report-email")
def send_complaint_email(
    complaint_id: int,
    to: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("manager", "admin")),
):
    complaint = db.query(models.Complaint).filter(models.Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    segment = db.query(models.Segment).filter(models.Segment.id == complaint.segment_id).first()
    body = f"Complaint #{complaint.id}: {complaint.severity} damage at ({segment.lat_key},{segment.lon_key}). Status: {complaint.status}"
    sent = send_email(to=to, subject=f"Complaint Report #{complaint.id}", body=body)
    return {"sent": sent}

@router.post("/complaints/{complaint_id}/pdf")
def get_complaint_pdf(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("manager", "admin")),
):
    complaint = db.query(models.Complaint).filter(models.Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    segment = db.query(models.Segment).filter(models.Segment.id == complaint.segment_id).first()
    pdf_bytes = generate_complaint_pdf(complaint, segment, db)
    return Response(content=pdf_bytes, media_type="application/pdf")

@router.patch("/complaints/{complaint_id}")
def update_complaint(
    complaint_id: int,
    update: schemas.ComplaintUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("manager", "admin")),
):
    complaint = db.query(models.Complaint).filter(models.Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    if update.status is not None:
        complaint.status = update.status
    if update.remarks is not None:
        complaint.remarks = update.remarks
    complaint.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(complaint)
    return {"id": complaint.id, "status": complaint.status, "remarks": complaint.remarks}

@router.get("/hotspots")
def get_hotspots(db: Session = Depends(get_db)):
    from .hotspot import compute_hotspots
    return compute_hotspots(db)

@router.post("/offline/sync")
async def offline_sync(data_list: List[schemas.VehicleData], db: Session = Depends(get_db)):
    results = []
    for data in data_list:
        try:
            result = await _process_vehicle_data(data, db)
            results.append({"vehicle_id": data.vehicle_id, "status": "ok", "segment_id": result.segment_id})
        except HTTPException as e:
            results.append({"vehicle_id": data.vehicle_id, "status": "error", "detail": e.detail})
        except Exception:
            results.append({"vehicle_id": data.vehicle_id, "status": "error", "detail": "Processing failed"})
    return {"synced": len(results), "results": results}

@router.get("/routes")
def list_routes(db: Session = Depends(get_db)):
    routes = db.query(models.Route).order_by(models.Route.start_time.desc()).limit(50).all()
    return [
        {
            "id": r.id,
            "vehicle_id": r.vehicle_id,
            "start_time": r.start_time.isoformat(),
            "end_time": r.end_time.isoformat() if r.end_time else None,
            "is_active": r.is_active,
        }
        for r in routes
    ]
