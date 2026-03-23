# replay/runner.py

from replay.analyzer import ReplayAnalyzer
from core.context import MarketContext

# 🔌 Attribution (REPLAY ONLY)
from analytics.signal_outcomes import log_signal_outcome

# 🧠 TRUST UPDATE (REPLAY ONLY)
from attribution.trust_updater import StrategyTrustUpdater
from attribution.trust_store import StrategyRegimeTrustStore


class IntelligenceReplayRunner:
    def __init__(self, pipeline):
        self.pipeline = pipeline
        self.analyzer = ReplayAnalyzer()

    # --------------------------------------------------
    # 🧠 PHASE-16 — HTF BIAS DETECTOR (REPLAY-SAFE)
    # --------------------------------------------------
    def _detect_htf_bias(self, df):
        if df is None or len(df) < 100:
            return None

        ema_fast = df["close"].ewm(span=50).mean()
        ema_slow = df["close"].ewm(span=200).mean()

        if ema_fast.iloc[-1] > ema_slow.iloc[-1]:
            return "BULL"
        elif ema_fast.iloc[-1] < ema_slow.iloc[-1]:
            return "BEAR"

        return None

    def run(self, full_df, symbol, timeframe):
        WARMUP = 50

        for i in range(WARMUP, len(full_df)):
            slice_df = full_df.iloc[:i].copy()

            # -------------------------------
            # 🧠 CONTEXT CREATION (REPLAY)
            # -------------------------------
            context = MarketContext(
                dataframe=slice_df,
                symbol=symbol,
                timeframe=timeframe,
                mode="REPLAY",
            )

            # -------------------------------
            # 🧠 PHASE-16 — HTF BIAS (REPLAY)
            # -------------------------------
            context.htf_bias = self._detect_htf_bias(slice_df)

            raw = self.pipeline.run(context)
            decisions = raw if isinstance(raw, list) else ([raw] if raw else [])

            for decision in decisions:
                self.analyzer.record(decision)

                # --------------------------------------------------
                # 📊 ATTRIBUTION LOGGING (REPLAY ONLY)
                # --------------------------------------------------
                if decision.get("approved") is True:
                    try:
                        df = context.dataframe
                        entry_price = df["close"].iloc[-1]

                        HORIZON = 5  # bars ahead
                        if len(df) > HORIZON:
                            future_price = df["close"].iloc[-HORIZON]

                            log_signal_outcome(
                                symbol=context.symbol,
                                strategy=decision.get("strategy", "UNKNOWN"),
                                regime=decision.get("regime"),
                                direction=decision.get("signal"),
                                confidence=decision.get("confidence"),
                                entry_price=float(entry_price),
                                future_price=float(future_price),
                                horizon=HORIZON,
                            )
                    except Exception as e:
                        print(f"[OutcomeLogError] {e}")

        # -----------------------------
        # 🧠 FEED APPROVAL PRESSURE (PHASE-9)
        # -----------------------------
        summary = self.analyzer.summary()

        approved = summary.get("approved", 0)
        total_steps = summary.get("total_steps", 0)

        if total_steps > 0:
            self.pipeline.risk_engine.context_stats["approval_pressure"] = (
                approved / total_steps
            )

        # ==================================================
        # 🧠 PHASE-30 — TRUST UPDATE (REPLAY ONLY)
        # ==================================================
        trust_store = StrategyRegimeTrustStore.load(mode="REPLAY")
        updater = StrategyTrustUpdater(trust_store)
        updater.update_from_outcomes("logs/signal_outcomes.jsonl")

        print("🧠 Trust updated from signal_outcomes.jsonl")

        return summary
