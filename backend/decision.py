from . import models
from .config import Settings

def make_decision(segment: models.Segment, config: Settings) -> tuple:
    score = segment.cumulative_damage
    if score >= config.PREDICTION_THRESHOLD_CRITICAL:
        return "Critical", "Immediate repair required", True
    elif score >= config.PREDICTION_THRESHOLD_HIGH:
        return "High", "Schedule repair", False
    return "Low", "Monitor", False
