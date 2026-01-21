# runtime/backtest_runner.py

from execution.shadow_executor import shadow_executor
from execution.shadow_trade_tracker import ShadowTradeTracker
from storage.strategy_ledger import record_trade
from core.decision_normalizer import normalize_decision

class BacktestRunner:
    def __init__(self, pipeline, symbols):
        self.pipeline = pipeline
        self.symbols = symbols
        self.shadow_tracker = ShadowTradeTracker()

    def run(self, bars=500):
        results = []

        for symbol, tf in self.symbols:
            raw_decisions = self.pipeline.run_symbol(
                symbol=symbol,
                timeframe=tf,
                limit=bars,
                mode="BACKTEST",
            )

            for raw in raw_decisions:
                # --------------------------------------------------
                # ✅ NORMALIZE (THIS WAS MISSING)
                # --------------------------------------------------
                d = normalize_decision(
                    raw,
                    symbol=symbol,
                    timeframe=tf,
                    mode="BACKTEST",
                )

                if not d.get("approved"):
                    continue

                shadow = shadow_executor(d, force=True)
                if not shadow:
                    continue

                d.update(shadow)
                self.shadow_tracker.register(d)

                update = self.shadow_tracker.update(
                    d["symbol"],
                    d["timeframe"],
                    d["price"],
                )

                if update:
                    record_trade(update, d)
                    results.append(update)

        return results
