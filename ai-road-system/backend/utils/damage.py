SEVERITY_WEIGHTS = {"low": 1.0, "medium": 2.0, "high": 3.5, "critical": 5.0}
ROAD_TYPE_WEIGHTS = {
    "highway": 1.5,
    "primary": 1.3,
    "secondary": 1.0,
    "residential": 0.8,
    "service": 0.7,
}


def _normalize_severity(severity: float) -> float:
    value = max(0.0, float(severity))
    return value * 100.0 if value <= 1.0 else value


def calculate_rdi(
    severity: float,
    length: float,
    vibration: float,
    traffic_density: float,
    road_type: str,
) -> float:
    normalized_severity = _normalize_severity(severity)
    vibration_factor = 1.0 + (vibration / 10.0)
    density_factor = 1.0 + (traffic_density * 0.5)
    road_type_weight = ROAD_TYPE_WEIGHTS.get(road_type, 1.0)
    rdi = normalized_severity * length * vibration_factor * density_factor * road_type_weight
    return round(rdi, 4)
