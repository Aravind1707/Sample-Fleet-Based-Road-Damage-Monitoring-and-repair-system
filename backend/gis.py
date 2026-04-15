import httpx
from sqlalchemy.orm import Session
from . import models

async def reverse_geocode(lat: float, lon: float) -> str:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                "https://nominatim.openstreetmap.org/reverse",
                params={"lat": lat, "lon": lon, "format": "json"},
                headers={"User-Agent": "RoadDamageMonitor/1.0"},
            )
            data = resp.json()
            addr = data.get("address", {})
            return addr.get("road") or addr.get("display_name", f"Unknown Road ({lat:.4f},{lon:.4f})")
    except Exception:
        return f"Unknown Road ({lat:.4f},{lon:.4f})"

def get_or_create_road(db: Session, name: str, osm_id: str = None) -> models.Road:
    road = db.query(models.Road).filter(models.Road.name == name).first()
    if road is None:
        road = models.Road(name=name, osm_id=osm_id)
        db.add(road)
        db.commit()
        db.refresh(road)
    return road
