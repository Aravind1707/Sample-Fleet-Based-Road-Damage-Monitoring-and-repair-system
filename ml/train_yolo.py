"""CLI script to train YOLO model."""
import argparse
from yolo_training import train_yolo

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train YOLO road damage model")
    parser.add_argument("--data", required=True, help="Path to data.yaml")
    parser.add_argument("--model", default="yolov8n.pt", help="Base model")
    parser.add_argument("--epochs", type=int, default=50, help="Training epochs")
    parser.add_argument("--output", default="runs/train", help="Output directory")
    args = parser.parse_args()
    train_yolo(args.data, args.model, args.epochs, args.output)
