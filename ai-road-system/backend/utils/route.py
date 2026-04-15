import math
from datetime import datetime


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def should_split_route(
    last_lat: float,
    last_lon: float,
    last_time: datetime,
    new_lat: float,
    new_lon: float,
    new_time: datetime,
) -> bool:
    dist = haversine(last_lat, last_lon, new_lat, new_lon)
    time_gap = (new_time - last_time).total_seconds()
    return dist > 200 or time_gap > 300
