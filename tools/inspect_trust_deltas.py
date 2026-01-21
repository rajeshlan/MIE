# tools/inspect_trust_deltas.py

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from execution.shadow_trust_learner import ShadowTrustLearner


learner = ShadowTrustLearner()
deltas = learner.compute_deltas()

print("\n🧠 SHADOW TRUST DELTAS\n")

if not deltas:
    print("No trust deltas computed yet (insufficient shadow exits).")
else:
    for (strategy, regime), delta in deltas.items():
        print(f"{strategy} | {regime} | Δtrust = {delta:+.3f}")
