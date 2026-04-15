import math
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from . import models

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371000  # meters
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def get_or_create_route(db: Session, vehicle_id: str, lat: float, lon: float, timestamp: datetime) -> int:
    active_route = (
        db.query(models.Route)
        .filter(models.Route.vehicle_id == vehicle_id, models.Route.is_active == True)
        .first()
    )

    create_new = False
    if active_route is None:
        create_new = True
    else:
        last_point = (
            db.query(models.RoutePoint)
            .filter(models.RoutePoint.route_id == active_route.id)
            .order_by(models.RoutePoint.sequence.desc())
            .first()
        )
        if last_point:
            time_gap = (timestamp - last_point.timestamp).total_seconds()
            dist = haversine(last_point.lat, last_point.lon, lat, lon)
            if time_gap > 300 or dist > 200:
                active_route.is_active = False
                active_route.end_time = timestamp
                db.commit()
                create_new = True

    if create_new:
        active_route = models.Route(vehicle_id=vehicle_id, start_time=timestamp, is_active=True)
        db.add(active_route)
        db.commit()
        db.refresh(active_route)

    return active_route.id
