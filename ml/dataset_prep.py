"""Dataset preparation utilities."""
import os
import shutil

def normalize_labels(label_file: str) -> list:
    normalized = []
    with open(label_file, "r") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) == 5:
                cls, x, y, w, h = parts
                normalized.append({
                    "class": int(cls),
                    "x": float(x),
                    "y": float(y),
                    "w": float(w),
                    "h": float(h),
                })
    return normalized

def prepare_yolo_dataset(source_dir: str, output_dir: str):
    for split in ("train", "val", "test"):
        os.makedirs(os.path.join(output_dir, "images", split), exist_ok=True)
        os.makedirs(os.path.join(output_dir, "labels", split), exist_ok=True)
    src_images = os.path.join(source_dir, "images")
    src_labels = os.path.join(source_dir, "labels")
    if os.path.exists(src_images):
        for fname in os.listdir(src_images):
            shutil.copy(os.path.join(src_images, fname), os.path.join(output_dir, "images", "train", fname))
    if os.path.exists(src_labels):
        for fname in os.listdir(src_labels):
            shutil.copy(os.path.join(src_labels, fname), os.path.join(output_dir, "labels", "train", fname))

def prepare_segmentation_dataset(source_dir: str, output_dir: str):
    os.makedirs(os.path.join(output_dir, "images"), exist_ok=True)
    os.makedirs(os.path.join(output_dir, "masks"), exist_ok=True)
    for subdir, dest in [("images", "images"), ("masks", "masks")]:
        src = os.path.join(source_dir, subdir)
        if os.path.exists(src):
            for fname in os.listdir(src):
                shutil.copy(os.path.join(src, fname), os.path.join(output_dir, dest, fname))
