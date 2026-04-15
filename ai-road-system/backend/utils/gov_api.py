import requests
from ..config import settings


def notify_gov_portal(segment_id: str, damage_score: float, lat: float, lon: float):
    try:
        payload = {
            "segment_id": segment_id,
            "damage_score": damage_score,
            "lat": lat,
            "lon": lon,
            "priority": "critical",
        }
        requests.post(settings.GOV_API_URL, json=payload, timeout=5)
    except Exception as e:
        print(f"Gov API error: {e}")
