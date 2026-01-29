# dashboard/state.py

import sys
import os

# --------------------------------------------------
# 🛠️ Ensure project root is on PYTHONPATH
# --------------------------------------------------
PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# --------------------------------------------------
# 📊 Dashboard state loaders (ROOT-LEVEL IMPORTS)
# --------------------------------------------------
from core.snapshot_store import get_snapshots
from core.scan_store import load_latest_scan
from dashboard.loaders.telemetry_loader import compute_heartbeat_age

# --------------------------------------------------
# ❤️ ENGINE STATUS RESOLUTION
# --------------------------------------------------
ENGINE_OK_THRESHOLD = 90
ENGINE_STALE_THRESHOLD = 300


def resolve_engine_status(heartbeat: dict | None) -> dict:
    if not heartbeat:
        return {
            "state": "DEAD",
            "message": "No heartbeat detected",
            "age": None,
        }

    age = compute_heartbeat_age(heartbeat.get("timestamp"))

    if age is None:
        return {
            "state": "DEAD",
            "message": "Invalid heartbeat timestamp",
            "age": None,
        }

    if age <= ENGINE_OK_THRESHOLD:
        return {
            "state": "RUNNING",
            "message": "Engine running",
            "age": age,
        }

    if age <= ENGINE_STALE_THRESHOLD:
        return {
            "state": "STALE",
            "message": "Engine delayed / idle",
            "age": age,
        }

    return {
        "state": "DEAD",
        "message": "Engine not responding",
        "age": age,
    }


def load_decisions():
    """
    Loads all stored decision snapshots.

    Dashboard expects:
    - normalized decision shape
    - iterable (list-like)
    - safe empty handling
    """
    decisions = get_snapshots()

    # 🧯 SAFEGUARD — system idle
    if not decisions:
        return []

    # 🧼 SAFEGUARD — enforce iterable of dict-like objects
    safe = []
    for d in decisions:
        if d is None:
            continue
        if hasattr(d, "get"):  # dict-like
            safe.append(d)
        elif hasattr(d, "__dict__"):  # object-like
            safe.append(d.__dict__)
        else:
            continue

    return safe


def load_symbol_scan():
    """
    Loads latest multi-symbol scan results.
    """
    return load_latest_scan()
