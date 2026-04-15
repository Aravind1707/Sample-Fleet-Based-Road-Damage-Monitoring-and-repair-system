def compute_ai_increment(damage_score: float, confidence: float, yolo_detected: bool = False) -> float:
    increment = damage_score * confidence
    if yolo_detected:
        increment *= 1.2
    return increment

def derive_severity_action(cumulative_score: float, thresholds: dict) -> tuple:
    critical = thresholds.get("critical", 0.75)
    high = thresholds.get("high", 0.5)
    if cumulative_score >= critical:
        return "Critical", "Immediate repair required"
    elif cumulative_score >= high:
        return "High", "Schedule repair"
    return "Low", "Monitor"
