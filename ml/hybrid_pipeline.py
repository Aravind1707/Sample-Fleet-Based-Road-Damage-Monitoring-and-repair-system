"""Hybrid pipeline combining YOLO detection + segmentation."""
import logging
import numpy as np

logger = logging.getLogger(__name__)

class HybridPipeline:
    def __init__(self):
        from .yolo_inference import YOLOInference
        from .swin_segmentation import SwinSegmentation
        self.detector = YOLOInference()
        self.segmentor = SwinSegmentation()

    def analyze(self, image) -> dict:
        detections = self.detector.infer(image)
        try:
            mask = self.segmentor.segment(image)
        except Exception:
            mask = np.zeros((224, 224), dtype=np.uint8)

        damage_types = [d["class_name"] for d in detections]
        confidences = [d["confidence"] for d in detections]

        if detections:
            damage_type = max(set(damage_types), key=damage_types.count)
            confidence = float(np.mean(confidences))
            severity = "High" if confidence > 0.8 else ("Medium" if confidence > 0.5 else "Low")
        else:
            damage_type = "unknown"
            confidence = 0.0
            severity = "Low"

        return {
            "detections": detections,
            "segmentation_mask": mask,
            "severity": severity,
            "damage_type": damage_type,
            "confidence": confidence,
        }
