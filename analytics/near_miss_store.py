# analytics/near_miss_store.py

import json
from pathlib import Path
from datetime import datetime

# --------------------------------------------------
# 📂 STORAGE
# --------------------------------------------------
BASE_DIR = Path("analytics")
BASE_DIR.mkdir(exist_ok=True)

FILE_PATH = BASE_DIR / "near_misses.jsonl"


def log_near_miss(payload: dict):
    """
    Persist near-miss signals that almost qualified.
    Used for learning, bias updates, and Phase-43 WAIT logic.
    """

    if not isinstance(payload, dict):
        return

    record = {
        **payload,
        "_logged_at": datetime.utcnow().isoformat(),
    }

    try:
        with FILE_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, default=str) + "\n")
    except Exception:
        # absolutely never break the engine due to logging
        pass
