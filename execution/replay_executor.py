import json
from pathlib import Path


class ReplayExecutor:
    """
    Synthetic execution engine for REPLAY mode.
    Generates deterministic trade outcomes for analytics only.
    """

    def __init__(self, hold_bars: int = 5):
        self.hold_bars = hold_bars
        self.log_file = Path("logs/signal_outcomes.jsonl")
        self.log_file.parent.mkdir(exist_ok=True)

    def execute(self, decision: dict, market_context):
        df = market_context.df

        # -----------------------------
        # 🛑 SAFETY GUARDS
        # -----------------------------
        if decision.get("approved") is not True:
            return

        if len(df) <= self.hold_bars:
            return

        signal = decision.get("signal")
        if signal not in ("BUY", "SELL"):
            return

        # -----------------------------
        # 📍 ENTRY / EXIT
        # -----------------------------
        entry_price = df["close"].iloc[-1]
        exit_price = df["close"].iloc[-1 - self.hold_bars]

        direction = 1 if signal == "BUY" else -1
        pnl = (exit_price - entry_price) * direction
        result = "WIN" if pnl > 0 else "LOSS"

        # -----------------------------
        # 🧠 CANONICAL STRATEGY × REGIME
        # -----------------------------
        strategy = decision.get("strategy") or "SMA_MACD"
        regime = decision.get("regime") or market_context.regime

        canonical_key = f"{strategy}|{regime}"

        # -----------------------------
        # 📦 OUTCOME PAYLOAD
        # -----------------------------
        outcome = {
            "symbol": market_context.symbol,
            "timeframe": market_context.timeframe,
            "signal": signal,

            # ✅ CANONICAL TRUST KEY
            "strategy": canonical_key,

            "confidence": decision.get("confidence"),
            "setup_grade": decision.get("setup_grade"),
            "regime": str(regime),
            "pnl": round(pnl, 5),
            "result": result,
            "bars_held": self.hold_bars,
            "mode": "REPLAY",
        }

        # -----------------------------
        # 📝 WRITE OUTCOME
        # -----------------------------
        with self.log_file.open("a") as f:
            f.write(json.dumps(outcome) + "\n")
