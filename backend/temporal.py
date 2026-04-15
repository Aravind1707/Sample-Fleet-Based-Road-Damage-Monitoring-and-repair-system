from sqlalchemy.orm import Session
from . import models

def compute_growth_rate(segment: models.Segment, db: Session) -> float:
    observations = (
        db.query(models.DamageObservation)
        .filter(models.DamageObservation.segment_id == segment.id)
        .order_by(models.DamageObservation.timestamp)
        .all()
    )
    if len(observations) < 2:
        return 0.0
    first = observations[0]
    last = observations[-1]
    time_diff = (last.timestamp - first.timestamp).total_seconds() / 86400  # days
    if time_diff == 0:
        return 0.0
    score_diff = last.raw_score - first.raw_score
    return score_diff / time_diff
