import json
from collections import defaultdict
from statistics import mean

FILE = "logs/signal_distribution.jsonl"

regime_stats = defaultdict(list)
strategy_stats = defaultdict(list)
rsi_near_miss = []
macd_near_miss = []

with open(FILE, "r") as f:
    for line in f:
        row = json.loads(line)

        regime = row.get("regime")
        strategy = row.get("strategy")
        outcome = row.get("outcome")
        confidence = row.get("confidence")

        if regime:
            regime_stats[regime].append(row)

        if strategy:
            strategy_stats[strategy].append(row)

        # ---- RSI near-miss detection ----
        if strategy == "RSI_RANGE":
            rsi = row.get("rsi")
            if rsi and outcome == "no_signal":
                if 55 <= rsi <= 65 or 35 <= rsi <= 45:
                    rsi_near_miss.append(rsi)

        # ---- MACD near-miss detection ----
        if strategy == "SMA_MACD":
            hist = row.get("macd_hist")
            if hist and outcome == "no_signal":
                if abs(hist) < 0.05:
                    macd_near_miss.append(hist)

print("\n📊 REGIME DISTRIBUTION")
for r, rows in regime_stats.items():
    print(f"{r}: {len(rows)}")

print("\n📊 STRATEGY DISTRIBUTION")
for s, rows in strategy_stats.items():
    print(f"{s}: {len(rows)}")

print("\n📉 RSI NEAR-MISSES")
if rsi_near_miss:
    print(f"count={len(rsi_near_miss)} avg={mean(rsi_near_miss):.2f}")
else:
    print("None")

print("\n📉 MACD NEAR-MISSES")
if macd_near_miss:
    print(f"count={len(macd_near_miss)} avg={mean(macd_near_miss):.4f}")
else:
    print("None")
