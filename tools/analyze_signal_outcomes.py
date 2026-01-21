from attribution.trust_store import StrategyRegimeTrustStore
import json
from pathlib import Path

# --------------------------------------------------
# 📂 SOURCE FILE (REPLAY ONLY)
# --------------------------------------------------
FILE = Path("logs/signal_outcomes.jsonl")

trust_store = StrategyRegimeTrustStore()

# --------------------------------------------------
# 📊 INGEST OUTCOMES
# --------------------------------------------------
with FILE.open("r") as f:
    for line in f:
        r = json.loads(line)

        strategy = r.get("strategy", "UNKNOWN")
        regime = r.get("regime", "UNKNOWN")

        # ✅ MATCH EXECUTOR OUTPUT
        pnl = r.get("pnl_pct", 0.0)

        trust_store.update(strategy, regime, pnl)

# --------------------------------------------------
# 🧠 TRUST MATRIX OUTPUT
# --------------------------------------------------
print("\n🧠 STRATEGY × REGIME TRUST MATRIX\n")

for key, stats in trust_store.snapshot().items():

    # --------------------------------------------------
    # 🛡️ BULLETPROOF KEY PARSING
    # --------------------------------------------------
    if isinstance(key, tuple) and len(key) == 2:
        strategy, regime = key

    elif isinstance(key, str) and "|" in key:
        strategy, regime = key.split("|", 1)

    else:
        print(f"⚠️ Skipping malformed trust key: {key}")
        continue

    print(
        f"{strategy} | {regime} | "
        f"count={stats['count']} | "
        f"wins={stats['wins']} | "
        f"trust={stats['trust']:.3f}"
    )
