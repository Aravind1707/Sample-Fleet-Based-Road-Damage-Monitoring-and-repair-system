"""YOLO training and evaluation wrappers."""
import logging

logger = logging.getLogger(__name__)

def train_yolo(data_yaml: str, model: str = "yolov8n.pt", epochs: int = 50, output_dir: str = "runs/train"):
    try:
        from ultralytics import YOLO
        m = YOLO(model)
        results = m.train(data=data_yaml, epochs=epochs, project=output_dir)
        return results
    except ImportError:
        logger.warning("ultralytics not installed; skipping training")
        return None
    except Exception as e:
        logger.error("Training failed: %s", e)
        return None

def evaluate_yolo(model_path: str, data_yaml: str):
    try:
        from ultralytics import YOLO
        m = YOLO(model_path)
        metrics = m.val(data=data_yaml)
        return metrics
    except ImportError:
        logger.warning("ultralytics not installed; skipping evaluation")
        return None
    except Exception as e:
        logger.error("Evaluation failed: %s", e)
        return None
