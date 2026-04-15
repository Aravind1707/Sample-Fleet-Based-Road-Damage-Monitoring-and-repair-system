import httpx
from .config import settings

def push_to_gov_api(complaint_data: dict) -> bool:
    if not settings.GOV_API_URL or not settings.GOV_API_KEY:
        return False
    try:
        resp = httpx.post(
            settings.GOV_API_URL,
            json=complaint_data,
            headers={"Authorization": f"Bearer {settings.GOV_API_KEY}"},
            timeout=5.0,
        )
        return resp.status_code < 300
    except Exception:
        return False
