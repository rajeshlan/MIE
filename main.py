import sys
import os
import json
import uuid
from pathlib import Path
from datetime import datetime, timezone

from dotenv import load_dotenv
load_dotenv()

# ================= CORE LOGGER =================
from core.engine_logger import setup_engine_logger
engine_logger = setup_engine_logger()

engine_logger.warning("ABSOLUTE FILE WRITE TEST")

# ================= LIVE LOOP =================
from runtime.live_loop import LiveExecutionLoop

# ================= EXECUTION =================
from execution.paper_executor import PaperExecutor
from execution.execution_router import ExecutionRouter
from execution.connector import BybitExecutor
from execution.live_executor import LiveExecutor
from execution.intent_builder import build_execution_intent
from execution.execution_freeze import ExecutionContext
from execution.trade_constructor import build_futures_trade_from_atr
from execution.trade_lifecycle_engine import TradeLifecycleEngine  # ✅ ADDED

# ================= RANKING =================
from ranking.symbol_universe import SymbolUniverse

# ================= TELEMETRY =================
from telemetry.engine_heartbeat import write_heartbeat
from telemetry.telemetry_recorder import TelemetryRecorder
from telemetry.decision_journal import DecisionJournal

# ================= DATA =================
from data.provider import MarketDataProvider
from data.storage import MarketDataStorage

# ================= SIGNAL / RISK =================
from signals.engine import SignalEngine
from risk.engine import RiskEngine
from risk.gate import evaluate_risk

# ================= CORE =================
from core.pipeline import IntelligencePipeline
from core.decision_normalizer import normalize_decision
from core.approval_gate import evaluate as approval_gate

# ================= BRAIN =================
from brains.brain_manager import BrainManager


GLOBAL_WS_FEED = None

PHASE = 194
FAST_INTERVAL = 60
SCAN_SNAPSHOT_FILE = Path("telemetry/scan_snapshot.json")


def run_cycle(data_provider, execution_mode):

    now = datetime.now(timezone.utc)

    write_heartbeat(
        phase=PHASE,
        status="RUNNING",
        timestamp=now.isoformat(),
    )

    engine_logger.info(f"MIE Phase {PHASE} | Mode: {execution_mode}")

    signal_engine = SignalEngine()
    risk_engine = RiskEngine(is_replay=(execution_mode == "REPLAY"))
    data_storage = MarketDataStorage()

    universe = SymbolUniverse(
        provider=data_provider,
        top_n=20,
        min_volume_usdt=5_000_000,
        timeframe="5m",
        refresh_minutes=30,
    )

    symbols = universe.get_symbols()

    pipeline = IntelligencePipeline(
        signal_engine=signal_engine,
        risk_engine=risk_engine,
        data_provider=data_provider,
        data_storage=data_storage,
        is_replay=(execution_mode == "REPLAY"),
    )

    brain_manager = BrainManager(
        data_provider=data_provider,
        data_storage=data_storage,
        pipeline=pipeline,
    )

    for symbol, timeframe in symbols:
        brain_manager.add_symbol(symbol, timeframe)

    raw_results = brain_manager.scan(limit=200)

    engine_logger.info(f"LIVE RAW RESULTS COUNT: {len(raw_results)}")

    paper_executor = PaperExecutor()
    bybit_connector = BybitExecutor()
    live_executor = LiveExecutor(connector=bybit_connector)

    execution_router = ExecutionRouter(
        paper_executor=paper_executor,
        live_executor=live_executor,
    )

    for raw in raw_results:

        decision = normalize_decision(
            raw,
            symbol=raw["symbol"],
            timeframe=raw["timeframe"],
            mode=execution_mode,
        )

        TelemetryRecorder.record(decision)
        DecisionJournal.record(decision)

        approval = approval_gate(decision, mode=execution_mode)
        if not approval.get("approved"):
            continue

        risk_check = evaluate_risk(risk_engine, decision)
        if not risk_check.allowed:
            continue

        trade = build_futures_trade_from_atr(
            symbol=decision["symbol"],
            timeframe=decision["timeframe"],
            side="LONG" if decision.get("signal") == "BUY" else "SHORT",
            entry_price=decision.get("price"),
            data_provider=data_provider,
            account_balance=risk_engine.risk_profile.account_balance,
            risk_per_trade=risk_engine.risk_profile.risk_per_trade,
            leverage=3,
            atr_multiplier=1.0,
            rr=1.5,
        )

        if not trade:
            continue

        decision.update({
            "entry": trade["entry_price"],
            "stop": trade["stop_loss"],
            "target": trade["take_profit"],
            "rr": trade["rr"],
            "side": trade["side"],
            "position_size": trade["position_size"],
        })

        intent = build_execution_intent(decision, mode=execution_mode)

        if intent:
            execution_ctx = ExecutionContext(
                execution_id=str(uuid.uuid4()),
                trust_snapshot={},
                equity_snapshot={},
                timestamp=datetime.now(timezone.utc),
                mode=execution_mode,
                dry_run=(execution_mode != "LIVE"),
            )

            execution_router.route(
                intent=intent,
                execution_ctx=execution_ctx,
            )

    # ---------------------------------------
    # ✅ Process lifecycle (TP / SL / TTL)
    # ---------------------------------------

    price_lookup = {}

    for symbol in ["BTCUSDT", "ETHUSDT", "XRPUSDT", "SOLUSDT", "BNBUSDT"]:
        df = data_provider.fetch(symbol, "5m", limit=1)
        if df is not None and not df.empty:
            price_lookup[symbol] = float(df.iloc[-1]["close"])

    TradeLifecycleEngine.process_open_trades(
        price_lookup=price_lookup,
        mode=execution_mode,
    )

    SCAN_SNAPSHOT_FILE.parent.mkdir(parents=True, exist_ok=True)
    SCAN_SNAPSHOT_FILE.write_text(json.dumps({}, indent=2))


if __name__ == "__main__":

    is_live = "--live" in sys.argv

    execution_mode = (
        "LIVE_DRY_RUN"
        if is_live and os.getenv("REAL_TRADING") != "1"
        else ("LIVE" if is_live else "REPLAY")
    )

    data_provider = MarketDataProvider(
        exchange_name="bybit",
        live=is_live
    )

    if is_live:

        from data.ws.bybit_candle_feed import BybitCandleFeed
        from data.ws.candle_router import CandleRouter

        universe = SymbolUniverse(
            provider=data_provider,
            top_n=20,
            min_volume_usdt=5_000_000,
            timeframe="5m",
            refresh_minutes=30,
        )

        symbols = universe.get_symbols()

        print("WS SUBSCRIPTION SYMBOLS:", symbols)

        if GLOBAL_WS_FEED is None:
            GLOBAL_WS_FEED = BybitCandleFeed(symbols=symbols)
            GLOBAL_WS_FEED.start()

        ws_feed = GLOBAL_WS_FEED

        data_provider.ws_feed = ws_feed
        data_provider.router = CandleRouter()
        data_provider.live_mode = True

        LiveExecutionLoop(
            run_once_fn=lambda: run_cycle(data_provider, execution_mode),
            interval_seconds=FAST_INTERVAL,
            name="MARKET_INTELLIGENCE_LIVE",
            data_provider=data_provider,
            symbols=symbols,
            is_live=True,
        ).start()

    else:
        run_cycle(data_provider, execution_mode)