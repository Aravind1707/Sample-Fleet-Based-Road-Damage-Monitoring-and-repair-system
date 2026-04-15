import os
import shutil
import random


def split_dataset(
    image_dir: str,
    label_dir: str,
    output_dir: str,
    val_ratio: float = 0.2,
):
    images = [f for f in os.listdir(image_dir) if f.endswith((".jpg", ".png"))]
    random.shuffle(images)
    split = int(len(images) * (1 - val_ratio))
    splits = {"train": images[:split], "val": images[split:]}
    for split_name, files in splits.items():
        for sub in ["images", "labels"]:
            os.makedirs(os.path.join(output_dir, split_name, sub), exist_ok=True)
        for fname in files:
            shutil.copy(
                os.path.join(image_dir, fname),
                os.path.join(output_dir, split_name, "images", fname),
            )
            label = fname.rsplit(".", 1)[0] + ".txt"
            if os.path.exists(os.path.join(label_dir, label)):
                shutil.copy(
                    os.path.join(label_dir, label),
                    os.path.join(output_dir, split_name, "labels", label),
                )
