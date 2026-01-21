# tools/simulate_shadow_trust.py

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

# ✅ CORRECT IMPORT PATH
from dashboard.loaders.decision_loader import load_latest_decisions
from execution.shadow_trust_simulator import ShadowTrustSimulator


print("\n🧠 SHADOW TRUST DRY-RUN SIMULATION\n")

decisions = load_latest_decisions(limit=100)

simulator = ShadowTrustSimulator()
result = simulator.simulate(decisions)

if result["status"] == "NO_TRUST_DATA":
    print("No trust deltas available yet. Nothing to simulate.")
    sys.exit(0)

print(f"Decisions scanned : {result['total']}")
print(f"Would change conf : {result['changed']}\n")

for d in result["simulated"]:
    if "_simulated_confidence" in d:
        print(
            f"{d['symbol']} | "
            f"{d.get('strategy')} | "
            f"{d.get('regime')} | "
            f"{d.get('confidence')} → {d['_simulated_confidence']}"
        )
