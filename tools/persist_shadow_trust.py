# tools/persist_shadow_trust.py

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from execution.shadow_trust_persister import ShadowTrustPersister


persister = ShadowTrustPersister()
path = persister.persist()

print("\n🧠 SHADOW TRUST PERSISTENCE\n")

if path is None:
    print("No trust deltas persisted (insufficient shadow exits).")
else:
    print(f"Trust deltas saved to:\n{path}")
