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

# --------------------------------------------------
# ❤️ ENGINE STATUS (SINGLE SOURCE OF TRUTH)
# --------------------------------------------------
from dashboard.loaders.engine_status import get_engine_status


def resolve_engine_status() -> dict:
    """
    Returns authoritative engine status for the dashboard.

    Delegates completely to get_engine_status().
    No recomputation. No thresholds. No duplication.
    """
    return get_engine_status()


def load_decisions():
    """
    Loads all stored decision snapshots.

    Dashboard expects:
    - iterable (list-like)
    - dict-safe access
    - safe empty handling
    """
    decisions = get_snapshots()

    if not decisions:
        return []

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
