from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from datetime import datetime, timezone
from collections import defaultdict
from ..database import get_db
from ..models import Vehicle, GPSData, Route, RoutePoint, DamageData, Segment, Complaint, Road
from ..schemas import (
    VehicleUpload,
    VehicleUploadResponse,
    ComplaintOut,
    ComplaintUpdate,
    RouteOut,
    RoutePointOut,
    PredictionOut,
    InferenceResult,
    RoadOverlayOut,
    RoadLookupOut,
    RoadSearchResultOut,
    DamagePointOut,
)
from ..routes.deps import require_role
from ..utils import damage, decision
from ..utils import segment as seg_utils
from ..utils import route as route_utils
from ..utils import prediction as pred_utils
from ..utils import lstm_trend, yolo_inference, gis, emailer, gov_api, report
from ..utils.audit import log_event

router = APIRouter(prefix="/vehicle", tags=["vehicle"])


def _uploaded_severity_label(severity: float) -> str:
    value = max(0.0, float(severity))
    if value <= 1.0:
        value *= 100.0
    if value >= 80.0:
        return "Critical"
    if value >= 50.0:
        return "Moderate"
    return "Low"


@router.get("/damage-points", response_model=List[DamagePointOut])
def get_damage_points(
    limit: int = Query(300, ge=1, le=1000),
    db: Session = Depends(get_db),
    _=Depends(require_role(["admin", "manager", "vehicle"])),
):
    rows = (
        db.query(DamageData, Segment, Road, Complaint)
        .outerjoin(Segment, Segment.segment_id == DamageData.segment_id)
        .outerjoin(Road, Road.road_id == Segment.road_id)
        .outerjoin(Complaint, Complaint.segment_id == DamageData.segment_id)
        .order_by(DamageData.timestamp.desc())
        .limit(limit)
        .all()
    )

    points: List[DamagePointOut] = []
    seen = set()
    for dmg, segment, road, complaint in rows:
        key = f"{dmg.segment_id}:{round(float(dmg.lat), 5)}:{round(float(dmg.lon), 5)}"
        if key in seen:
            continue
        seen.add(key)

        details = gis.reverse_geocode_details(float(dmg.lat), float(dmg.lon))
        score = float(segment.damage_score if segment else dmg.rdi_score or 0.0)
        severity = decision.classify_segment(score)[0]

        points.append(
            DamagePointOut(
                id=dmg.id,
                vehicle_id=dmg.vehicle_id,
                segment_id=dmg.segment_id,
                road_name=(road.road_name if road and road.road_name else details.get("road", "Unknown Road")),
                area=details.get("area", "Unknown Area"),
                city=details.get("city", "Unknown City"),
                lat=float(dmg.lat),
                lon=float(dmg.lon),
                score=score,
                severity=severity,
                complaint_status=complaint.status if complaint else None,
                timestamp=dmg.timestamp,
            )
        )

    return points


@router.get("/roads/overlay", response_model=List[RoadOverlayOut])
def get_road_overlay(
    db: Session = Depends(get_db),
    _=Depends(require_role(["admin", "manager", "vehicle"])),
):
    rows = (
        db.query(Road.road_name, DamageData.lat, DamageData.lon, Segment.damage_score, DamageData.timestamp)
        .join(Segment, Segment.segment_id == DamageData.segment_id)
        .join(Road, Road.road_id == Segment.road_id)
        .order_by(Road.road_name.asc(), DamageData.timestamp.asc())
        .all()
    )

    grouped = defaultdict(lambda: {"points": [], "score": 0.0})
    for road_name, lat, lon, damage_score, _timestamp in rows:
        if not road_name:
            continue
        grouped[road_name]["points"].append([lat, lon])
        grouped[road_name]["score"] = max(grouped[road_name]["score"], float(damage_score or 0.0))

    overlays: List[RoadOverlayOut] = []
    for road_name, road_data in grouped.items():
        points = road_data["points"]
        if len(points) < 2:
            continue
        score = round(road_data["score"], 4)
        severity, _action = decision.classify_segment(score)
        overlays.append(
            RoadOverlayOut(
                road_name=road_name,
                score=score,
                severity=severity,
                points=points,
            )
        )

    overlays.sort(key=lambda item: item.score, reverse=True)
    return overlays


@router.get("/roads/lookup", response_model=RoadLookupOut)
def lookup_road_by_coordinates(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    db: Session = Depends(get_db),
    _=Depends(require_role(["admin", "manager", "vehicle"])),
):
    details = gis.reverse_geocode_details(lat, lon)
    segment_id = seg_utils.get_segment_id(lat, lon)
    segment = db.query(Segment).filter(Segment.segment_id == segment_id).first()
    score = float(segment.damage_score) if segment else None
    severity = decision.classify_segment(score)[0] if score is not None else None

    return RoadLookupOut(
        road_name=details.get("road", "Unknown Road"),
        area=details.get("area", "Unknown Area"),
        city=details.get("city", "Unknown City"),
        lat=lat,
        lon=lon,
        segment_id=segment_id,
        score=score,
        severity=severity,
    )


@router.get("/roads/search", response_model=List[RoadSearchResultOut])
def search_roads_by_name(
    road_name: str = Query(..., min_length=2),
    area: str = Query(""),
    city: str = Query(""),
    limit: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db),
    _=Depends(require_role(["admin", "manager", "vehicle"])),
):
    name_filter = road_name.strip().lower()
    area_filter = area.strip().lower()
    city_filter = city.strip().lower()

    rows = (
        db.query(DamageData.lat, DamageData.lon, DamageData.segment_id, Segment.damage_score, Road.road_name)
        .outerjoin(Segment, Segment.segment_id == DamageData.segment_id)
        .outerjoin(Road, Road.road_id == Segment.road_id)
        .order_by(DamageData.timestamp.desc())
        .limit(500)
        .all()
    )

    if not rows:
        return []

    dedup = set()
    results: List[RoadSearchResultOut] = []
    for lat, lon, segment_id, damage_score, db_road_name in rows:
        key = f"{round(float(lat), 5)}_{round(float(lon), 5)}"
        if key in dedup:
            continue

        details = gis.reverse_geocode_details(float(lat), float(lon))
        resolved_road_name = db_road_name or details.get("road", "Unknown Road")
        if name_filter not in resolved_road_name.lower():
            continue

        area_name = details.get("area", "Unknown Area")
        city_name = details.get("city", "Unknown City")

        if area_filter and area_filter not in area_name.lower():
            continue
        if city_filter and city_filter not in city_name.lower():
            continue

        score = float(damage_score or 0.0)
        severity = decision.classify_segment(score)[0]
        results.append(
            RoadSearchResultOut(
                road_name=resolved_road_name,
                area=area_name,
                city=city_name,
                lat=float(lat),
                lon=float(lon),
                segment_id=segment_id,
                score=score,
                severity=severity,
            )
        )
        dedup.add(key)

        if len(results) >= limit:
            break

    return results


@router.post("/upload", response_model=VehicleUploadResponse)
def upload_data(
    data: VehicleUpload,
    db: Session = Depends(get_db),
    _=Depends(require_role(["vehicle", "admin", "manager"])),
):
    # Upsert vehicle
    vehicle = db.query(Vehicle).filter(Vehicle.vehicle_id == data.vehicle_id).first()
    if not vehicle:
        vehicle = Vehicle(vehicle_id=data.vehicle_id)
        db.add(vehicle)
    vehicle.last_seen = func.now()

    # GPS data
    gps = GPSData(vehicle_id=data.vehicle_id, lat=data.lat, lon=data.lon)
    db.add(gps)

    # Route management
    last_route = (
        db.query(Route)
        .filter(Route.vehicle_id == data.vehicle_id)
        .order_by(Route.id.desc())
        .first()
    )
    now = datetime.now(timezone.utc)
    need_new_route = True
    if last_route:
        last_point = (
            db.query(RoutePoint)
            .filter(RoutePoint.route_id == last_route.id)
            .order_by(RoutePoint.id.desc())
            .first()
        )
        if last_point:
            need_new_route = route_utils.should_split_route(
                last_point.lat,
                last_point.lon,
                last_point.timestamp,
                data.lat,
                data.lon,
                now,
            )
        else:
            need_new_route = False

    if need_new_route:
        if last_route and not last_route.end_time:
            last_route.end_time = now
        last_route = Route(vehicle_id=data.vehicle_id)
        db.add(last_route)
        db.flush()

    rp = RoutePoint(route_id=last_route.id, lat=data.lat, lon=data.lon)
    db.add(rp)

    # Segment
    segment_id = seg_utils.get_segment_id(data.lat, data.lon)
    segment = db.query(Segment).filter(Segment.segment_id == segment_id).first()
    if not segment:
        segment = Segment(segment_id=segment_id, damage_score=0.0)
        db.add(segment)
        db.flush()

    # Road (GIS)
    road_name = gis.reverse_geocode(data.lat, data.lon)
    road = db.query(Road).filter(Road.road_name == road_name).first()
    if not road:
        road = Road(road_name=road_name)
        db.add(road)
        db.flush()
    segment.road_id = road.road_id

    # RDI calculation
    rdi = damage.calculate_rdi(
        data.severity,
        data.length,
        data.vibration,
        data.traffic_density,
        data.road_type,
    )
    segment.damage_score = (segment.damage_score or 0) + rdi

    # DamageData record
    dmg = DamageData(
        vehicle_id=data.vehicle_id,
        lat=data.lat,
        lon=data.lon,
        severity=data.severity,
        length=data.length,
        vibration=data.vibration,
        speed=data.speed,
        road_type=data.road_type,
        traffic_density=data.traffic_density,
        segment_id=segment_id,
        rdi_score=rdi,
    )
    db.add(dmg)
    db.commit()

    # Classify and decide action
    severity_label, action = decision.classify_segment(segment.damage_score)
    uploaded_severity_label = _uploaded_severity_label(data.severity)

    # Auto-complaint for Moderate and Critical segments
    if severity_label in {"Moderate", "Critical"}:
        existing = (
            db.query(Complaint)
            .filter(Complaint.segment_id == segment_id, Complaint.status == "open")
            .first()
        )
        if not existing:
            priority = "High" if severity_label == "Critical" else "Medium"
            complaint = Complaint(
                segment_id=segment_id,
                damage_score=segment.damage_score,
                priority=priority,
                status="open",
            )
            db.add(complaint)
            db.commit()
            log_event(
                db,
                "complaint_created",
                data.vehicle_id,
                f"segment={segment_id} uploaded_severity={uploaded_severity_label} segment_severity={severity_label} score={segment.damage_score:.3f} priority={priority}",
            )
            emailer.send_alert_email(segment_id, segment.damage_score, road_name)
            gov_api.notify_gov_portal(segment_id, segment.damage_score, data.lat, data.lon)

    # 7-day linear forecast
    scores = [
        d.rdi_score
        for d in db.query(DamageData)
        .filter(DamageData.segment_id == segment_id)
        .order_by(DamageData.timestamp)
        .all()
    ]
    pred_7day = pred_utils.linear_forecast(scores)

    log_event(
        db,
        "upload",
        data.vehicle_id,
        f"segment={segment_id} uploaded_severity={uploaded_severity_label} segment_severity={severity_label} rdi={rdi:.3f}",
    )

    return VehicleUploadResponse(
        segment_id=segment_id,
        segment_severity=severity_label,
        rdi_score=rdi,
        recommended_action=action,
        prediction_7day=pred_7day,
    )


@router.get("/routes/{vehicle_id}", response_model=List[RouteOut])
def get_routes(
    vehicle_id: str,
    db: Session = Depends(get_db),
    _=Depends(require_role(["admin", "manager", "vehicle"])),
):
    return (
        db.query(Route)
        .filter(Route.vehicle_id == vehicle_id)
        .order_by(Route.id.desc())
        .limit(20)
        .all()
    )


@router.get("/route/{route_id}/points", response_model=List[RoutePointOut])
def get_route_points(
    route_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_role(["admin", "manager", "vehicle"])),
):
    return (
        db.query(RoutePoint)
        .filter(RoutePoint.route_id == route_id)
        .order_by(RoutePoint.timestamp)
        .all()
    )


@router.get("/complaints", response_model=List[ComplaintOut])
def list_complaints(
    db: Session = Depends(get_db),
    _=Depends(require_role(["admin", "manager", "vehicle"])),
):
    return db.query(Complaint).order_by(Complaint.created_at.desc()).limit(50).all()


@router.patch("/complaints/{complaint_id}", response_model=ComplaintOut)
def update_complaint(
    complaint_id: int,
    update: ComplaintUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_role(["admin", "manager"])),
):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    c.status = update.status
    if update.status == "resolved":
        c.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(c)
    return c


@router.post("/complaints/{complaint_id}/send")
def resend_complaint(
    complaint_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_role(["admin", "manager"])),
):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    emailer.send_alert_email(c.segment_id, c.damage_score)
    return {"message": "Email sent"}


@router.get("/complaints/{complaint_id}/pdf")
def get_complaint_pdf(
    complaint_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_role(["admin", "manager", "vehicle"])),
):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    pdf_bytes = report.generate_complaint_pdf(c.id, c.segment_id, c.damage_score, c.priority)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=complaint_{complaint_id}.pdf"},
    )


@router.get("/predict/segment/{segment_id}", response_model=PredictionOut)
def predict_segment(
    segment_id: str,
    db: Session = Depends(get_db),
    _=Depends(require_role(["admin", "manager", "vehicle"])),
):
    segment = db.query(Segment).filter(Segment.segment_id == segment_id).first()
    if not segment:
        raise HTTPException(status_code=404, detail="Segment not found")
    scores = [
        d.rdi_score
        for d in db.query(DamageData)
        .filter(DamageData.segment_id == segment_id)
        .order_by(DamageData.timestamp)
        .all()
    ]
    pred_7day = pred_utils.linear_forecast(scores)
    lstm_next = lstm_trend.predict_next(scores)
    severity, _ = decision.classify_segment(segment.damage_score)
    return PredictionOut(
        segment_id=segment_id,
        current_score=segment.damage_score,
        prediction_7day=pred_7day,
        lstm_next=lstm_next,
        severity=severity,
    )


@router.post("/infer", response_model=InferenceResult)
async def infer_image(
    file: UploadFile = File(...),
    _=Depends(require_role(["admin", "manager", "vehicle"])),
):
    image_bytes = await file.read()
    detections = yolo_inference.infer_image(image_bytes)
    return InferenceResult(
        detections=detections,
        damage_detected=len(detections) > 0,
        count=len(detections),
    )


@router.post("/offline/sync")
def offline_sync(
    readings: List[VehicleUpload],
    db: Session = Depends(get_db),
    _=Depends(require_role(["vehicle", "admin"])),
):
    results = []
    for reading in readings:
        segment_id = seg_utils.get_segment_id(reading.lat, reading.lon)
        segment = db.query(Segment).filter(Segment.segment_id == segment_id).first()
        if not segment:
            segment = Segment(segment_id=segment_id, damage_score=0.0)
            db.add(segment)
            db.flush()
        rdi = damage.calculate_rdi(
            reading.severity,
            reading.length,
            reading.vibration,
            reading.traffic_density,
            reading.road_type,
        )
        segment.damage_score = (segment.damage_score or 0) + rdi
        dmg = DamageData(
            vehicle_id=reading.vehicle_id,
            lat=reading.lat,
            lon=reading.lon,
            severity=reading.severity,
            length=reading.length,
            vibration=reading.vibration,
            speed=reading.speed,
            road_type=reading.road_type,
            traffic_density=reading.traffic_density,
            segment_id=segment_id,
            rdi_score=rdi,
        )
        db.add(dmg)
        results.append({"segment_id": segment_id, "rdi": rdi})
    db.commit()
    log_event(db, "offline_sync", "iot", f"synced {len(readings)} readings")
    return {"synced": len(readings), "results": results}
