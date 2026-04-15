"""Dataset catalog and download utilities."""
import os
import logging

logger = logging.getLogger(__name__)

DATASETS = {
    # Placeholder URLs — replace with actual dataset download links before use
    "rdd2022": "https://example.com/rdd2022.zip",
    "cracktree200": "https://example.com/cracktree200.zip",
}

class DatasetCatalog:
    def list_datasets(self) -> list:
        return list(DATASETS.keys())

    def describe(self, name: str) -> dict:
        if name not in DATASETS:
            return {}
        return {"name": name, "url": DATASETS[name]}

def download_dataset(name: str, output_dir: str) -> bool:
    if name not in DATASETS:
        logger.warning("Unknown dataset: %s", name)
        return False
    url = DATASETS[name]
    try:
        import httpx
        os.makedirs(output_dir, exist_ok=True)
        dest = os.path.join(output_dir, f"{name}.zip")
        with httpx.stream("GET", url, timeout=30) as r:
            with open(dest, "wb") as f:
                for chunk in r.iter_bytes():
                    f.write(chunk)
        logger.info("Downloaded %s to %s", name, dest)
        return True
    except Exception as e:
        logger.warning("Download failed for %s: %s", name, e)
        return False
