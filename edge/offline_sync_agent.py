"""
Offline sync agent: persists unsent VehicleData to JSON, syncs when online.
"""
import json
import os
import logging
from datetime import datetime, timezone
import httpx

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BACKEND_URL = os.environ.get("BACKEND_URL", "http://backend:8000")
QUEUE_FILE = "offline_queue.json"

def load_queue() -> list:
    if os.path.exists(QUEUE_FILE):
        with open(QUEUE_FILE, "r") as f:
            return json.load(f)
    return []

def save_queue(items: list):
    with open(QUEUE_FILE, "w") as f:
        json.dump(items, f)

def enqueue(vehicle_data: dict):
    queue = load_queue()
    queue.append(vehicle_data)
    save_queue(queue)
    logger.info("Enqueued entry (queue size: %d)", len(queue))

def sync_queue() -> bool:
    queue = load_queue()
    if not queue:
        logger.info("Queue is empty, nothing to sync")
        return True
    try:
        resp = httpx.post(
            f"{BACKEND_URL}/vehicle/offline/sync",
            json=queue,
            timeout=15.0,
        )
        resp.raise_for_status()
        result = resp.json()
        logger.info("Sync successful: %s", result)
        save_queue([])
        return True
    except Exception as e:
        logger.warning("Sync failed, keeping queue: %s", e)
        return False

if __name__ == "__main__":
    sample = {
        "vehicle_id": "offline-test-vehicle",
        "lat": 12.9716,
        "lon": 77.5946,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "damage_score": 0.55,
        "severity": "Medium",
        "damage_type": "crack",
        "confidence": 0.9,
    }
    enqueue(sample)
    sync_queue()
