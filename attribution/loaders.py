# attribution/loaders.py

import json
from pathlib import Path
from collections import defaultdict


def load_trust_from_signal_outcomes(
    file_path: str | Path,
    min_samples: int = 3,
):
    """
    Builds (strategy, regime) -> trust_score from replay outcomes.
    """

    file_path = Path(file_path)
    if not file_path.exists():
        return {}, {"error": "file_not_found"}

    buckets = defaultdict(lambda: {"wins": 0, "count": 0})

    with file_path.open("r") as f:
        for line in f:
            r = json.loads(line)

            strategy = r.get("strategy", "UNKNOWN")
            regime = r.get("regime", "UNKNOWN")
            result = r.get("result")

            key = (strategy, regime)
            buckets[key]["count"] += 1
            if result == "WIN":
                buckets[key]["wins"] += 1

    trust = {}
    for key, stats in buckets.items():
        if stats["count"] >= min_samples:
            trust[key] = stats["wins"] / stats["count"]

    meta = {
        "pairs_seen": len(buckets),
        "pairs_used": len(trust),
        "min_samples": min_samples,
    }

    return trust, meta
