"""Compute metrics from segmentation masks."""
import numpy as np

def compute_crack_metrics(mask: np.ndarray) -> dict:
    area = int(np.sum(mask > 0))
    total = mask.size
    density = area / total if total > 0 else 0.0

    rows = np.any(mask > 0, axis=1)
    cols = np.any(mask > 0, axis=0)
    height = int(np.sum(rows))
    width = int(np.sum(cols))
    length = max(height, width)

    return {
        "area": area,
        "length": length,
        "width": width,
        "density": round(density, 6),
    }
