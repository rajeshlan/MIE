# tools/inspect_shadow_outcomes.py

import sys
from pathlib import Path

# ✅ add project root to PYTHONPATH
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from execution.shadow_outcome_aggregator import ShadowOutcomeAggregator


agg = ShadowOutcomeAggregator()
stats = agg.aggregate()

print("\n🧠 SHADOW OUTCOME STATS\n")

if not stats:
    print("No shadow trade exits recorded yet.")
else:
    for (strategy, regime), s in stats.items():
        print(
            f"{strategy} | {regime} | "
            f"count={s['count']} | "
            f"W={s['wins']} L={s['losses']} T={s['timeouts']} | "
            f"avg_rr={s['avg_rr']} | "
            f"avg_bars={s['avg_duration']}"
        )
