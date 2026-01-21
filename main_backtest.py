# main_backtest.py

from signals.engine import SignalEngine
from risk.engine import RiskEngine
from core.pipeline import IntelligencePipeline
from runtime.backtest_runner import BacktestRunner
from attribution.trust_store import StrategyRegimeTrustStore

from data.provider import MarketDataProvider
from data.storage import MarketDataStorage


# --------------------------------------------------
# ✅ STEP 55.1 — LOCK SYMBOLS (ONE ONLY)
# --------------------------------------------------
SYMBOLS = [
    ("BTCUSDT", "5m"),
]


def run_backtest():
    # --------------------------------------------------
    # 🧠 DATA LAYER (REQUIRED)
    # --------------------------------------------------
    provider = MarketDataProvider()
    storage = MarketDataStorage()

    signal_engine = SignalEngine()
    risk_engine = RiskEngine(is_replay=True)

    # --------------------------------------------------
    # 🔥 PIPELINE (BACKTEST)
    # --------------------------------------------------
    pipeline = IntelligencePipeline(
        signal_engine=signal_engine,
        risk_engine=risk_engine,
        execution_engine=None,
        data_provider=provider,
        data_storage=storage,
        is_replay=True,
    )

    pipeline.mode = "BACKTEST"

    trust_store = StrategyRegimeTrustStore.load(mode="REPLAY")
    signal_engine.trust_store = trust_store
    signal_engine.mode = "BACKTEST"

    runner = BacktestRunner(
        pipeline=pipeline,
        symbols=SYMBOLS,
    )

    # --------------------------------------------------
    # ✅ STEP 55.2 — INCREASE HISTORY WINDOW
    # --------------------------------------------------
    results = runner.run(bars=3000)
    print(f"Backtest completed. Trades: {len(results)}")


if __name__ == "__main__":
    run_backtest()
