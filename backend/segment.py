from sqlalchemy.orm import Session
from . import models
from datetime import datetime

def get_or_create_segment(db: Session, lat: float, lon: float) -> models.Segment:
    lat_key = round(lat, 4)
    lon_key = round(lon, 4)
    segment = (
        db.query(models.Segment)
        .filter(models.Segment.lat_key == lat_key, models.Segment.lon_key == lon_key)
        .first()
    )
    if segment is None:
        segment = models.Segment(lat_key=lat_key, lon_key=lon_key)
        db.add(segment)
        db.commit()
        db.refresh(segment)
    return segment
