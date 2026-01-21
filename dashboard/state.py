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
