"""
Local inference edge agent.
Captures frames (simulated), runs inference, caches failures, and batch-syncs to backend.
IMPORTANT: Sends list of VehicleData dicts to /vehicle/offline/sync (NOT image_bytes).
"""
import json
import os
import time
import logging
import random
from datetime import datetime, timezone
import httpx

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BACKEND_URL = os.environ.get("BACKEND_URL", "http://backend:8000")
VEHICLE_ID = os.environ.get("VEHICLE_ID", "edge-vehicle-1")
CACHE_FILE = "edge_cache.json"

def simulate_frame_capture():
    return {"frame_id": random.randint(1, 10000)}

def run_local_inference(frame) -> dict:
    return {
        "damage_score": round(random.uniform(0.0, 1.0), 3),
        "damage_type": random.choice(["pothole", "crack", "rutting", "surface_deterioration"]),
        "confidence": round(random.uniform(0.6, 1.0), 3),
        "severity": random.choice(["Low", "Medium", "High"]),
        "lat": 12.9716 + random.uniform(-0.01, 0.01),
        "lon": 77.5946 + random.uniform(-0.01, 0.01),
    }

def load_cache() -> list:
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r") as f:
            return json.load(f)
    return []

def save_cache(items: list):
    with open(CACHE_FILE, "w") as f:
        json.dump(items, f)

def build_vehicle_data(inference: dict) -> dict:
    """Build VehicleData dict for /vehicle/offline/sync (list format, NOT image_bytes)."""
    return {
        "vehicle_id": VEHICLE_ID,
        "lat": inference["lat"],
        "lon": inference["lon"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "damage_score": inference["damage_score"],
        "severity": inference["severity"],
        "damage_type": inference["damage_type"],
        "confidence": inference["confidence"],
    }

def sync_to_backend(items: list) -> bool:
    """POST list of VehicleData dicts to /vehicle/offline/sync."""
    try:
        resp = httpx.post(
            f"{BACKEND_URL}/vehicle/offline/sync",
            json=items,
            timeout=10.0,
        )
        resp.raise_for_status()
        logger.info("Synced %d records: %s", len(items), resp.json())
        return True
    except Exception as e:
        logger.warning("Sync failed: %s", e)
        return False

def run_agent(cycles: int = 10, sync_interval: int = 5):
    cache = load_cache()
    for i in range(cycles):
        frame = simulate_frame_capture()
        inference = run_local_inference(frame)
        vehicle_data = build_vehicle_data(inference)
        cache.append(vehicle_data)
        logger.info("Captured frame %d: damage_score=%.3f type=%s", i + 1, inference["damage_score"], inference["damage_type"])

        if len(cache) >= sync_interval:
            if sync_to_backend(cache):
                cache = []
            save_cache(cache)
        time.sleep(0.5)

    if cache:
        if sync_to_backend(cache):
            cache = []
        save_cache(cache)

if __name__ == "__main__":
    run_agent()
