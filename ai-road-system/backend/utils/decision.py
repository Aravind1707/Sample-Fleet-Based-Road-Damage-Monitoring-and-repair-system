from ..config import settings


def classify_segment(damage_score: float) -> tuple[str, str]:
    if damage_score >= settings.DAMAGE_CRITICAL_THRESHOLD:
        return "Critical", "Immediate repair required. Auto-complaint filed."
    elif damage_score >= settings.DAMAGE_MODERATE_THRESHOLD:
        return "Moderate", "Schedule repair within 2 weeks."
    else:
        return "Low", "Monitor regularly."
