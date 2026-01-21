# execution/shadow_trust_simulator.py

from pathlib import Path
import json


class ShadowTrustSimulator:
    """
    Simulates trust impact without applying it.
    READ-ONLY, DRY-RUN ONLY.
    """

    def __init__(self, trust_dir="logs/shadow_trust"):
        self.trust_dir = Path(trust_dir)

    def _load_latest_trust(self):
        files = sorted(self.trust_dir.glob("trust_deltas_*.json"))
        if not files:
            return None

        with files[-1].open("r", encoding="utf-8") as f:
            return json.load(f)

    def simulate(self, decisions: list[dict]) -> dict:
        trust_payload = self._load_latest_trust()

        if trust_payload is None:
            return {
                "status": "NO_TRUST_DATA",
                "changed": 0,
                "total": len(decisions),
            }

        trust_map = {
            (d["strategy"], d["regime"]): d["delta"]
            for d in trust_payload["deltas"]
        }

        changed = 0
        simulated = []

        for d in decisions:
            key = (d.get("strategy"), str(d.get("regime")))

            delta = trust_map.get(key)
            if delta is None:
                simulated.append(d)
                continue

            new_conf = round(min(max(d.get("confidence", 0) + delta, 0), 1), 2)

            if new_conf != d.get("confidence"):
                changed += 1

            simulated.append(
                {
                    **d,
                    "_simulated_confidence": new_conf,
                }
            )

        return {
            "status": "OK",
            "changed": changed,
            "total": len(decisions),
            "simulated": simulated,
        }
