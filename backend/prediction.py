from sqlalchemy.orm import Session
from . import models

def predict_segment_score(segment: models.Segment, db: Session) -> float:
    observations = (
        db.query(models.DamageObservation)
        .filter(models.DamageObservation.segment_id == segment.id)
        .order_by(models.DamageObservation.timestamp)
        .all()
    )
    if len(observations) < 2:
        return segment.cumulative_damage
    scores = [o.raw_score for o in observations]
    n = len(scores)
    x_mean = (n - 1) / 2
    y_mean = sum(scores) / n
    numerator = sum((i - x_mean) * (scores[i] - y_mean) for i in range(n))
    denominator = sum((i - x_mean) ** 2 for i in range(n))
    slope = numerator / denominator if denominator != 0 else 0
    predicted = scores[-1] + slope
    return max(0.0, min(1.0, predicted))
