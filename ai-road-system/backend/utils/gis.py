import requests


def reverse_geocode(lat: float, lon: float) -> str:
    try:
        url = "https://nominatim.openstreetmap.org/reverse"
        params = {"format": "json", "lat": lat, "lon": lon}
        headers = {"User-Agent": "RoadDamageSystem/1.0"}
        resp = requests.get(url, params=params, headers=headers, timeout=5)
        data = resp.json()
        address = data.get("address", {})
        return address.get("road") or address.get("suburb") or "Unknown Road"
    except Exception:
        return "Unknown Road"
