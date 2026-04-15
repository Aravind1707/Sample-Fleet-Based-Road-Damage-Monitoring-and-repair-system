def compute_damage_increment(damage_score: float, confidence: float, severity: str) -> float:
    base = damage_score * confidence
    multipliers = {"High": 1.5, "Medium": 1.0, "Low": 0.5}
    multiplier = multipliers.get(severity, 1.0)
    return base * multiplier
