from sqlalchemy.orm import Session
from . import models
from .schemas import HotspotResponse

def compute_hotspots(db: Session) -> list:
    try:
        import numpy as np
        from sklearn.cluster import DBSCAN
    except ImportError:
        return []

    segments = db.query(models.Segment).all()
    if not segments:
        return []

    coords = np.array([[s.lat_key, s.lon_key] for s in segments])
    damages = np.array([s.cumulative_damage for s in segments])

    clustering = DBSCAN(eps=0.01, min_samples=2).fit(coords)
    labels = clustering.labels_

    hotspots = []
    for cluster_id in set(labels):
        if cluster_id == -1:
            continue
        mask = labels == cluster_id
        cluster_coords = coords[mask]
        cluster_damages = damages[mask]
        hotspots.append(
            HotspotResponse(
                cluster_id=int(cluster_id),
                center_lat=float(cluster_coords[:, 0].mean()),
                center_lon=float(cluster_coords[:, 1].mean()),
                count=int(mask.sum()),
                avg_damage=float(cluster_damages.mean()),
            )
        )
    return hotspots
