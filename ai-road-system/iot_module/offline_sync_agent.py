#!/usr/bin/env python3
"""Offline sync agent – uploads cached readings when connectivity is restored."""
import json
import os
import time
import requests
from pathlib import Path

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
API_TOKEN = os.getenv("API_TOKEN", "")
CACHE_DIR = Path(os.getenv("CACHE_DIR", "./cache_frames"))
SYNC_INTERVAL = int(os.getenv("SYNC_INTERVAL", "30"))


def get_headers():
    return {"Authorization": f"Bearer {API_TOKEN}"}


def sync_cached() -> int:
    """Read all cached JSON files, POST them as a batch, then delete on success."""
    files = list(CACHE_DIR.glob("*.json"))
    if not files:
        return 0

    readings = []
    bad_files = []
    for f in files:
        try:
            readings.append(json.loads(f.read_text()))
        except Exception:
            bad_files.append(f)

    # Remove corrupt cache files
    for f in bad_files:
        try:
            f.unlink()
        except Exception:
            pass

    if not readings:
        return 0

    resp = requests.post(
        f"{BACKEND_URL}/vehicle/offline/sync",
        json=readings,
        headers=get_headers(),
        timeout=30,
    )
    resp.raise_for_status()

    for f in files:
        try:
            f.unlink()
        except Exception:
            pass

    return len(readings)


def main():
    print(f"Starting offline sync agent (interval: {SYNC_INTERVAL}s, cache: {CACHE_DIR})")
    while True:
        try:
            synced = sync_cached()
            if synced > 0:
                print(f"[sync] Uploaded {synced} cached readings to {BACKEND_URL}")
        except requests.exceptions.ConnectionError:
            print("[sync] Backend unreachable – will retry…")
        except requests.exceptions.HTTPError as e:
            print(f"[sync] HTTP error: {e}")
        except Exception as e:
            print(f"[sync] Unexpected error: {e}")
        time.sleep(SYNC_INTERVAL)


if __name__ == "__main__":
    main()
