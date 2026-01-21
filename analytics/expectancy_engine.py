# analytics/expectancy_engine.py

import json
from pathlib import Path
from collections import defaultdict
from statistics import mean


DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

TRADE_FILE = DATA_DIR / "trade_outcomes.jsonl"
OUT_FILE = DATA_DIR / "expectancy.json"
SUMMARY_FILE = DATA_DIR / "expectancy_summary.json"


# --------------------------------------------------
# 📈 PHASE-60 — EXPECTANCY BUILDER
# --------------------------------------------------
def compute_expectancy():
    if not TRADE_FILE.exists():
        print("⚠️ No trade_outcomes.jsonl found")
        return {}

    trades = []
    with open(TRADE_FILE, "r", encoding="utf-8") as f:
        for line in f:
            trades.append(json.loads(line))

    buckets = defaultdict(list)

    for t in trades:
        key = (t["strategy"], t["regime"])
        buckets[key].append(t)

    expectancy = {}

    for (strategy, regime), rows in buckets.items():
        pnls = [r["pnl"] for r in rows]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]

        total = len(pnls)
        win_rate = len(wins) / total if total else 0.0
        avg_win = mean(wins) if wins else 0.0
        avg_loss = abs(mean(losses)) if losses else 0.0

        exp = (win_rate * avg_win) - ((1 - win_rate) * avg_loss)

        expectancy[f"{strategy}::{regime}"] = {
            "trades": total,
            "win_rate": round(win_rate, 4),
            "avg_win": round(avg_win, 4),
            "avg_loss": round(avg_loss, 4),
            "expectancy": round(exp, 4),
        }

    OUT_FILE.write_text(json.dumps(expectancy, indent=2))
    return expectancy


# --------------------------------------------------
# 📊 PHASE-60 — SUMMARY
# --------------------------------------------------
def compute_summary(expectancy: dict):
    if not expectancy:
        return

    exps = [v["expectancy"] for v in expectancy.values()]
    summary = {
        "total_strategies": len(expectancy),
        "positive": sum(1 for e in exps if e > 0),
        "negative": sum(1 for e in exps if e < 0),
        "global_expectancy": round(mean(exps), 4) if exps else 0.0,
    }

    SUMMARY_FILE.write_text(json.dumps(summary, indent=2))
    return summary


# --------------------------------------------------
# 🧠 PHASE-61 — EXPECTANCY LOADER (READ-ONLY)
# --------------------------------------------------
def load_expectancy():
    """
    Phase-61 helper.
    Loads expectancy results generated in Phase-60.
    """
    if not OUT_FILE.exists():
        return {}

    with open(OUT_FILE, "r", encoding="utf-8") as f:
        return json.load(f)
