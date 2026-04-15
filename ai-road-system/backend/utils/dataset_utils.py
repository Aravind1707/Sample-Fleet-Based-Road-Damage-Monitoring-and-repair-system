import os


def count_dataset(dataset_dir: str) -> dict:
    stats = {}
    for split in ["train", "val", "test"]:
        img_dir = os.path.join(dataset_dir, split, "images")
        if os.path.exists(img_dir):
            stats[split] = len(os.listdir(img_dir))
    return stats


def write_data_yaml(output_path: str, train_path: str, val_path: str, class_names: list):
    with open(output_path, "w") as f:
        f.write(
            f"train: {train_path}\n"
            f"val: {val_path}\n"
            f"nc: {len(class_names)}\n"
            f"names: {class_names}\n"
        )
