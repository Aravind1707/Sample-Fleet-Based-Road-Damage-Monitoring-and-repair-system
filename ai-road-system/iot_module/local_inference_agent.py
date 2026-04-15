#!/usr/bin/env python3
"""Local inference agent for edge device (Raspberry Pi / vehicle unit)"""
import time
import json
import os
import requests
from datetime import datetime, timezone
from pathlib import Path

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
VEHICLE_ID = os.getenv("VEHICLE_ID", "VH001")
API_TOKEN = os.getenv("API_TOKEN", "")
CACHE_DIR = Path(os.getenv("CACHE_DIR", "./cache_frames"))
CAPTURE_INTERVAL = float(os.getenv("CAPTURE_INTERVAL", "0.2"))

CACHE_DIR.mkdir(exist_ok=True)


def get_headers():
    return {"Authorization": f"Bearer {API_TOKEN}"}


_opencv_warned = False

def capture_frame():
    """Capture frame using OpenCV if available; returns None otherwise."""
    global _opencv_warned
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        ret, frame = cap.read()
        cap.release()
        if ret:
            _, buf = cv2.imencode('.jpg', frame)
            return buf.tobytes()
    except ImportError:
        if not _opencv_warned:
            print("[WARN] OpenCV (cv2) not installed – frame capture disabled. Running in GPS-only mode.")
            _opencv_warned = True
    return None


def get_gps():
    """Return GPS coordinates – mocked for prototype (replace with real GPS reader)."""
    import random
    lat = 13.0827 + random.uniform(-0.05, 0.05)
    lon = 80.2707 + random.uniform(-0.05, 0.05)
    return lat, lon


def get_vibration():
    """Return vibration reading – mocked for prototype (replace with real IMU)."""
    import random
    return random.uniform(0, 5)


def push_reading(lat: float, lon: float, severity: float, vibration: float):
    """Push a sensor reading to the backend."""
    import random
    payload = {
        "vehicle_id": VEHICLE_ID,
        "lat": lat,
        "lon": lon,
        "severity": severity,
        "vibration": vibration,
        "speed": random.uniform(20, 60),
        "road_type": "secondary",
        "traffic_density": random.uniform(0.2, 0.8),
    }
    resp = requests.post(
        f"{BACKEND_URL}/vehicle/upload",
        json=payload,
        headers=get_headers(),
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def cache_reading(lat: float, lon: float, severity: float, vibration: float):
    """Persist a reading to disk when offline."""
    fname = CACHE_DIR / f"{datetime.now(timezone.utc).isoformat()}.json"
    with open(fname, "w") as f:
        json.dump(
            {
                "vehicle_id": VEHICLE_ID,
                "lat": lat,
                "lon": lon,
                "severity": severity,
                "vibration": vibration,
            },
            f,
        )


def infer_frame(frame_bytes: bytes):
    """Send a captured frame for YOLO inference on the backend."""
    resp = requests.post(
        f"{BACKEND_URL}/vehicle/infer",
        files={"file": ("frame.jpg", frame_bytes, "image/jpeg")},
        headers=get_headers(),
        timeout=10,
    )
    return resp.json()


def main():
    import random
    print(f"Starting local inference agent for vehicle {VEHICLE_ID}")
    while True:
        try:
            lat, lon = get_gps()
            vibration = get_vibration()

            frame = capture_frame()
            if frame:
                try:
                    result = infer_frame(frame)
                    severity = min(1.0, result.get("count", 0) * 0.3)
                except Exception:
                    severity = random.uniform(0.1, 0.9)
            else:
                severity = random.uniform(0.1, 0.9)

            try:
                result = push_reading(lat, lon, severity, vibration)
                print(
                    f"[{datetime.now().strftime('%H:%M:%S')}] Uploaded: "
                    f"segment={result.get('segment_id')} "
                    f"severity={result.get('segment_severity')}"
                )
            except requests.exceptions.ConnectionError:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Offline – caching reading")
                cache_reading(lat, lon, severity, vibration)

        except KeyboardInterrupt:
            print("Agent stopped")
            break
        except Exception as e:
            print(f"Error: {e}")

        time.sleep(CAPTURE_INTERVAL)


if __name__ == "__main__":
    main()
