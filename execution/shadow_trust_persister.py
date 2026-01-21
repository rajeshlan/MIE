# execution/shadow_trust_persister.py

import json
from datetime import datetime
from pathlib import Path

from execution.shadow_trust_learner import ShadowTrustLearner


class ShadowTrustPersister:
    """
    Persists shadow trust deltas to disk.
    READ-ONLY relative to live system.
    """

    def __init__(self, base_dir="logs/shadow_trust"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

        self.learner = ShadowTrustLearner()

    def persist(self):
        deltas = self.learner.compute_deltas()

        if not deltas:
            return None

        timestamp = datetime.utcnow().strftime("%Y-%m-%d_%H-%M-%S")

        payload = {
            "timestamp": timestamp,
            "count": len(deltas),
            "deltas": [
                {
                    "strategy": k[0],
                    "regime": k[1],
                    "delta": v,
                }
                for k, v in deltas.items()
            ],
        }

        path = self.base_dir / f"trust_deltas_{timestamp}.json"

        with path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

        return path
