# brains/symbol_brain.py

from core.context import MarketContext

# ==================================================
# 🔒 PHASE-99 — WS ↔ REPLAY VALIDATION (SHADOW)
# ==================================================
from data.ws_candle_validator import Candle, WSCandleValidator
from data.ws_health_store import WSHealthStore

class SymbolBrain:
    def __init__(self, symbol, timeframe, data_provider, data_storage, pipeline):
        """
        The SymbolBrain orchestrates data fetching, validation, and 
        pipeline execution for a specific asset.
        
        TRACE CHECK: 
        main.py -> SymbolBrain -> IntelligencePipeline -> SignalEngine -> Scorer
        """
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
        """
        Main execution loop for a single symbol.
        """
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
        """
        Fetches the dataframe and performs Shadow Validation (WS vs REST).
        """
        if self.data_provider is None:
            print(f"[BRAIN ERROR] {self.symbol} | No DataProvider assigned!")
            return None

        df = self.data_provider.fetch(
            symbol=self.symbol,
            timeframe=self.timeframe,
            limit=limit,
        )

        # 🔒 REQUIRED HARD GUARD: Connection Drop
        if df is None:
            if getattr(self.data_provider, 'live', False):
                print(f"[BRAIN] {self.symbol} | fetch() returned None.")
            return None

        # 🔒 REQUIRED HARD GUARD: Insufficient History
        if df.empty or len(df) < 50:
            print(f"[BRAIN] {self.symbol} | insufficient bars (len={len(df)})")
            return None

        # ==================================================
        # PHASE-99 — WS ↔ REPLAY VALIDATION (SHADOW)
        # ==================================================
        if getattr(self.data_provider, 'live', False) and hasattr(self, "ws_buffer"):
            ws_candles = [
                Candle(
                    ts=int(c["timestamp"]),
                    open=c["open"], high=c["high"],
                    low=c["low"], close=c["close"],
                    volume=c["volume"],
                )
                for c in self.ws_buffer[-50:]
            ]

            replay_df = self.data_provider.fetch(
                self.symbol, self.timeframe, limit=50,
            )

            if replay_df is not None and not replay_df.empty:
                replay_candles = [
                    Candle(
                        ts=int(row["timestamp"].timestamp() * 1000),
                        open=row["open"], high=row["high"],
                        low=row["low"], close=row["close"],
                        volume=row["volume"],
                    )
                    for _, row in replay_df.iterrows()
                ]

                val_result = WSCandleValidator.validate(ws_candles, replay_candles)
                self.ws_health.update(self.symbol, val_result)

                if not val_result.trusted:
                    print(f"⚠️ WS DATA UNTRUSTED | {self.symbol} | drift={val_result.drift_score:.4f}")
                    return None

        # ==================================================
        # 🎯 FINAL CONTEXT ASSEMBLY
        # ==================================================
        # ✅ CLEAN FIX: Removed data_provider from MarketContext.
        # It is already wired into the Engine via __init__.
        return MarketContext(
            symbol=self.symbol,
            timeframe=self.timeframe,
            dataframe=df,
            storage=self.data_storage,
            mode=self.pipeline.mode
        )