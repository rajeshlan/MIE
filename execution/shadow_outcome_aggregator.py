# execution/shadow_outcome_aggregator.py

import json
from collections import defaultdict
from pathlib import Path


class ShadowOutcomeAggregator:
    """
    Aggregates shadow trade outcomes into strategy × regime intelligence.
    READ-ONLY. No trading logic.
    """

    def __init__(self, path="logs/shadow_outcomes.jsonl"):
        self.path = Path(path)

    def load(self):
        if not self.path.exists():
            return []

        with self.path.open("r", encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def aggregate(self):
        rows = self.load()

        stats = defaultdict(lambda: {
            "count": 0,
            "wins": 0,
            "losses": 0,
            "timeouts": 0,
            "avg_rr": 0.0,
            "avg_duration": 0.0,
        })

        for r in rows:
            key = (r["strategy"], r["regime"])

            stats[key]["count"] += 1

            if r["outcome"] == "WIN":
                stats[key]["wins"] += 1
            elif r["outcome"] == "LOSS":
                stats[key]["losses"] += 1
            else:
                stats[key]["timeouts"] += 1

            stats[key]["avg_rr"] += r.get("rr", 0.0)
            stats[key]["avg_duration"] += r.get("bars_held", 0)

        # finalize averages
        for k, v in stats.items():
            if v["count"] > 0:
                v["avg_rr"] = round(v["avg_rr"] / v["count"], 2)
                v["avg_duration"] = round(v["avg_duration"] / v["count"], 1)

        return stats
