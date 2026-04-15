"""YOLO inference wrapper with graceful fallback."""
import logging

logger = logging.getLogger(__name__)

class YOLOInference:
    def __init__(self):
        self.model = None

    def load_model(self, path: str):
        try:
            from ultralytics import YOLO
            self.model = YOLO(path)
            logger.info("Loaded YOLO model from %s", path)
        except ImportError:
            logger.warning("ultralytics not installed; using mock inference")
            self.model = None

    def infer(self, image) -> list:
        if self.model is None:
            return self._mock_infer(image)
        try:
            results = self.model(image)
            detections = []
            for r in results:
                for box in r.boxes:
                    detections.append({
                        "class_name": r.names[int(box.cls[0])],
                        "confidence": float(box.conf[0]),
                        "bbox": box.xyxy[0].tolist(),
                    })
            return detections
        except Exception as e:
            logger.error("Inference error: %s", e)
            return []

    def _mock_infer(self, image) -> list:
        import random
        if random.random() < 0.4:
            return [{"class_name": "pothole", "confidence": round(random.uniform(0.6, 0.95), 3), "bbox": [10, 10, 100, 100]}]
        return []
