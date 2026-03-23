# brains/symbol_brain.py

from core.context import MarketContext

# ==================================================
# 🔒 PHASE-99 — WS ↔ REPLAY VALIDATION (SHADOW)
# ==================================================
from data.ws_candle_validator import Candle, WSCandleValidator
from data.ws_health_store import WSHealthStore


class SymbolBrain:
    def __init__(self, symbol, timeframe, data_provider, data_storage, pipeline):
        self.symbol = symbol
        self.timeframe = timeframe
        self.data_provider = data_provider
        self.data_storage = data_storage
        self.pipeline = pipeline

        # 🔒 WS HEALTH TRACKING (SHADOW)
        self.ws_health = WSHealthStore()

    # ==================================================
    # 🧠 RUN ONE SYMBOL (MULTI-DECISION SAFE)
    # ==================================================
    def run_once(self, limit=200):
        context = self.build_context(limit)

        if context is None:
            return []

        results = self.pipeline.run(context)

        if not results:
            return []

        if not isinstance(results, list):
            results = [results]

        decisions = []

        for decision in results:
            if not isinstance(decision, dict):
                continue

            decision["symbol"] = self.symbol
            decision["timeframe"] = self.timeframe
            decisions.append(decision)

        return decisions

    # ==================================================
    # 🧱 CONTEXT BUILDER (FAIL-SAFE, GRACEFUL SKIP)
    # ==================================================
    def build_context(self, limit):
        df = self.data_provider.fetch(
            symbol=self.symbol,
            timeframe=self.timeframe,
            limit=limit,
        )

        # 🧪 DEBUG PROBE
        #print(f"DEBUG {self.symbol} → df={None if df is None else len(df)}")

        # 🔒 REQUIRED HARD GUARD
        if df is None:
            if self.data_provider.live:
                print(
                    f"[BRAIN] {self.symbol} | fetch() returned None — "
                    "check ws_feed + CandleRouter (data/provider.py)"
                )
            return None

        if df.empty or len(df) < 50:
            print(
                f"[BRAIN] {self.symbol} | insufficient bars "
                f"(len={len(df)}, need >=50)"
            )
            return None

        # ==================================================
        # PHASE-99 — WS ↔ REPLAY VALIDATION (SHADOW)
        # ==================================================
        if self.data_provider.live and hasattr(self, "ws_buffer"):
            ws_candles = [
                Candle(
                    ts=int(c["timestamp"]),
                    open=c["open"],
                    high=c["high"],
                    low=c["low"],
                    close=c["close"],
                    volume=c["volume"],
                )
                for c in self.ws_buffer[-50:]
            ]

            replay_df = self.data_provider.fetch(
                self.symbol,
                self.timeframe,
                limit=50,
            )

            if replay_df is None or replay_df.empty:
                return None

            replay_candles = [
                Candle(
                    ts=int(row["timestamp"].timestamp() * 1000),
                    open=row["open"],
                    high=row["high"],
                    low=row["low"],
                    close=row["close"],
                    volume=row["volume"],
                )
                for _, row in replay_df.iterrows()
            ]

            result = WSCandleValidator.validate(
                ws_candles,
                replay_candles,
            )

            self.ws_health.update(self.symbol, result)

            if not result.trusted:
                print(
                    f"⚠️ WS DATA UNTRUSTED | {self.symbol} | "
                    f"drift={result.drift_score:.4f} "
                    f"gaps={result.gap_count} "
                    f"reason={result.reason}"
                )
                return None

        return MarketContext(
            symbol=self.symbol,
            timeframe=self.timeframe,
            dataframe=df,
            storage=self.data_storage,
            mode=self.pipeline.mode,
        )
