import io
import logging
from PIL import Image
from typing import List

logger = logging.getLogger(__name__)
_model = None


def get_model():
    global _model
    if _model is None:
        try:
            from ultralytics import YOLO
            from ..config import settings
            _model = YOLO(settings.YOLO_MODEL_PATH)
        except Exception as e:
            logger.warning("YOLO model failed to load (%s). Using mock detections for demo.", e)
            _model = None
    return _model


def infer_image(image_bytes: bytes) -> List[dict]:
    model = get_model()
    if model is None:
        # Fallback: return mock detection for prototype demo
        return [
            {
                "x1": 100,
                "y1": 100,
                "x2": 200,
                "y2": 200,
                "confidence": 0.85,
                "class": "pothole",
            }
        ]

    img = Image.open(io.BytesIO(image_bytes))
    results = model(img)
    detections = []
    for r in results:
        for box in r.boxes:
            xyxy = box.xyxy[0].tolist()
            detections.append(
                {
                    "x1": xyxy[0],
                    "y1": xyxy[1],
                    "x2": xyxy[2],
                    "y2": xyxy[3],
                    "confidence": float(box.conf[0]),
                    "class": model.names[int(box.cls[0])],
                }
            )
    return detections
