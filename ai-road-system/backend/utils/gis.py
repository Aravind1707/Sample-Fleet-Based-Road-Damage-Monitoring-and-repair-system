import requests


def reverse_geocode_details(lat: float, lon: float) -> dict:
    try:
        url = "https://nominatim.openstreetmap.org/reverse"
        params = {"format": "json", "lat": lat, "lon": lon, "addressdetails": 1}
        headers = {"User-Agent": "RoadDamageSystem/1.0"}
        resp = requests.get(url, params=params, headers=headers, timeout=5)
        data = resp.json()
        address = data.get("address", {})

        road_name = address.get("road") or address.get("pedestrian") or address.get("suburb") or "Unknown Road"
        area_name = (
            address.get("suburb")
            or address.get("neighbourhood")
            or address.get("quarter")
            or address.get("hamlet")
            or "Unknown Area"
        )
        city_name = (
            address.get("city")
            or address.get("town")
            or address.get("municipality")
            or address.get("village")
            or "Unknown City"
        )

        return {
            "road": road_name,
            "area": area_name,
            "city": city_name,
            "display_name": data.get("display_name", ""),
        }
    except Exception:
        return {
            "road": "Unknown Road",
            "area": "Unknown Area",
            "city": "Unknown City",
            "display_name": "",
        }


def reverse_geocode(lat: float, lon: float) -> str:
    return reverse_geocode_details(lat, lon).get("road", "Unknown Road")
