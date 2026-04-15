#!/usr/bin/env python3
"""Standalone YOLO training script"""
import argparse
from backend.utils.dataset_prep import split_dataset
from backend.utils.dataset_utils import write_data_yaml
from backend.utils.yolo_training import train_yolo

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train YOLOv8 model for road damage detection")
    parser.add_argument("--data", required=True, help="Path to data.yaml")
    parser.add_argument("--epochs", type=int, default=50, help="Number of training epochs")
    parser.add_argument("--model", default="yolov8n", help="YOLOv8 model variant (yolov8n/s/m/l/x)")
    args = parser.parse_args()
    print(f"Training YOLOv8 on {args.data} for {args.epochs} epochs...")
    results = train_yolo(args.data, args.epochs, args.model)
    print(f"Training complete: {results}")
