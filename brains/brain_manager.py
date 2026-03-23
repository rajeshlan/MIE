# brains/brain_manager.py

from brains.symbol_brain import SymbolBrain


class BrainManager:
    def __init__(self, data_provider, data_storage, pipeline):
        self.data_provider = data_provider
        self.data_storage = data_storage
        self.pipeline = pipeline
        self.brains = []

    def add_symbol(self, symbol, timeframe):
        self.brains.append(
            SymbolBrain(
                symbol=symbol,
                timeframe=timeframe,
                data_provider=self.data_provider,
                data_storage=self.data_storage,
                pipeline=self.pipeline,
            )
        )

    # ==================================================
    # 🧠 SCAN ALL SYMBOLS (ALWAYS FLAT OUTPUT)
    # ==================================================
    def scan(self, limit=200):
        all_results = []

        for brain in self.brains:

            # 🔥 STEP 3 — Brain-level evaluation log
            print(f"[BRAIN] Evaluating {brain.symbol} {brain.timeframe}")

            results = brain.run_once(limit)

            # 🔥 STEP 3 — Context built confirmation
            if results:
                print(f"[BRAIN] {brain.symbol} | context built")

            if not results:
                continue

            if isinstance(results, list):
                all_results.extend(results)
            else:
                all_results.append(results)

        return all_results
