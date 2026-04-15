def train_yolo(data_yaml: str, epochs: int = 50, model_size: str = "yolov8n"):
    from ultralytics import YOLO

    model = YOLO(f"{model_size}.pt")
    results = model.train(data=data_yaml, epochs=epochs, imgsz=640)
    return results


def evaluate_yolo(model_path: str, data_yaml: str):
    from ultralytics import YOLO

    model = YOLO(model_path)
    return model.val(data=data_yaml)
