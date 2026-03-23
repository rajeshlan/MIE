# main.py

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

# ================= LIVE LOOP =================
from runtime.live_loop import LiveExecutionLoop

# ================= EXECUTION =================
from execution.paper_executor import PaperExecutor
from execution.execution_router import ExecutionRouter
from execution.connector import BybitExecutor
from execution.live_executor import LiveExecutor
from execution.intent_builder import build_execution_intent
from execution.execution_freeze import ExecutionContext
from execution.policy import resolve_runtime_policy
from execution.trade_constructor import build_futures_trade_from_atr
from execution.trade_lifecycle_engine import TradeLifecycleEngine
from execution.trade_exit_engine import TradeExitEngine
from execution.state.paper_trade_store import PaperTradeStore  # ✅ Access state maintenance

# ================= RANKING =================
from ranking.symbol_universe import SymbolUniverse
from ranking.opportunity_ranker import OpportunityRanker

# ================= TELEMETRY =================
from telemetry.engine_heartbeat import write_heartbeat
from telemetry.telemetry_recorder import TelemetryRecorder
from telemetry.decision_journal import DecisionJournal

# ================= DATA =================
from data.provider import MarketDataProvider
from data.storage import MarketDataStorage
from analytics.equity_curve_engine import load_equity

# ================= SIGNAL / RISK =================
from signals.engine import SignalEngine
from risk.engine import RiskEngine
from risk.gate import evaluate_risk

# ================= CORE =================
from core.pipeline import IntelligencePipeline
from core.decision_normalizer import normalize_decision
from core.approval_gate import evaluate as approval_gate
from signals.scoring.flowpulse import FlowPulseEngine
from signals.ict.engine import evaluate_ict_context

# ================= BRAIN =================
from brains.brain_manager import BrainManager

GLOBAL_WS_FEED = None
PHASE = 194
FAST_INTERVAL = 60
SCAN_SNAPSHOT_FILE = Path("telemetry/scan_snapshot.json")

def _select_diverse_candidates(ranked_candidates: list[dict], max_total: int = 5) -> list[dict]:
    selected = []
    side_counts = {"LONG": 0, "SHORT": 0}
    max_per_side = 3
    used_symbols = set()

    for d in ranked_candidates:
        if len(selected) >= max_total:
            break
        symbol = d.get("symbol")
        if not symbol or symbol in used_symbols:
            continue
        raw_side = (d.get("side") or d.get("signal") or "").upper()
        side = "LONG" if raw_side in ("LONG", "BUY") else "SHORT"
        if side_counts[side] >= max_per_side:
            continue
        used_symbols.add(symbol)
        side_counts[side] += 1
        selected.append(d)
    return selected

def run_cycle(data_provider, execution_mode, runtime_policy):
    now = datetime.now(timezone.utc)

    write_heartbeat(
        phase=PHASE,
        status="RUNNING",
        timestamp=now.isoformat(),
    )

    engine_logger.info(f"MIE Phase {PHASE} | Mode: {execution_mode}")

    signal_engine = SignalEngine()
    risk_engine = RiskEngine(is_replay=(execution_mode == "REPLAY"))
    flowpulse = FlowPulseEngine(lookback=30)
    data_storage = MarketDataStorage()

    universe = SymbolUniverse(
        provider=data_provider,
        top_n=20,
        min_volume_usdt=5_000_000,
        timeframe="5m",
        refresh_minutes=30,
    )

    symbols_list = universe.get_symbols()
    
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

    for symbol, timeframe in symbols_list:
        brain_manager.add_symbol(symbol, timeframe)

    # --------------------------------------------------
    # 🧠 BRAIN SCAN
    # --------------------------------------------------
    raw_results = brain_manager.scan(limit=200)
    engine_logger.info(f"LIVE RAW RESULTS COUNT: {len(raw_results)}")

    # --------------------------------------------------
    # ⚙️ EXECUTION ROUTER SETUP
    # --------------------------------------------------
    paper_executor = PaperExecutor()
    bybit_connector = (
        BybitExecutor(allow_connectivity=True)
        if runtime_policy.allow_exchange_connectivity
        else None
    )
    live_executor = LiveExecutor(connector=bybit_connector) if bybit_connector else None

    execution_router = ExecutionRouter(
        paper_executor=paper_executor,
        live_executor=live_executor,
        allow_live_orders=runtime_policy.allow_live_orders,
    )

    approved_candidates = []
    signal_df_cache = {}
    
    # --------------------------------------------------
    # 🛡️ FILTRATION & ANALYSIS STAGE
    # --------------------------------------------------
    for raw in raw_results:
        decision = normalize_decision(
            raw,
            symbol=raw["symbol"],
            timeframe=raw["timeframe"],
            mode=execution_mode,
        )

        # Signal Enrichment
        key = (decision["symbol"], decision["timeframe"], 50)
        signal_df = signal_df_cache.get(key)
        if signal_df is None:
            signal_df = data_provider.fetch(decision["symbol"], decision["timeframe"], limit=50)
            signal_df_cache[key] = signal_df
        
        flow = flowpulse.evaluate(signal_df, decision.get("signal"))
        decision.update({
            "flow_score": flow.get("flow_score"),
            "flow_direction": flow.get("direction"),
            "flow_confidence": flow.get("confidence"),
        })
        
        ict_ctx = evaluate_ict_context(signal_df)
        decision.update({
            "ict_mss": ict_ctx.get("mss"),
            "ict_liquidity_sweep": ict_ctx.get("liquidity_sweep"),
        })

        # Gate 1: Technical Validation
        approval = approval_gate(decision, mode=execution_mode)
        if not approval.get("approved"):
            continue

        # Gate 2: Risk Check
        risk_check = evaluate_risk(risk_engine, decision)
        if not risk_check.allowed:
            continue

        # --------------------------------------------------
        # 🛡️ TRADE CONSTRUCTION
        # --------------------------------------------------
        trade = build_futures_trade_from_atr(
            symbol=decision["symbol"],
            side="LONG" if decision.get("signal") in ["BUY", "LONG"] else "SHORT",
            entry_price=decision.get("price"),
            atr=decision.get("atr"),
            regime=decision.get("regime", "RANGE"),
            # ✅ SAFE RR: Catch explicit None values
            rr=decision.get("rr") or 1.5,
            strategy=decision.get("strategy")
        )

        if not trade:
            continue

        decision.update(trade)
        approved_candidates.append(decision)

    # --------------------------------------------------
    # 🏆 RANKING & DIVERSITY STAGE
    # --------------------------------------------------
    ranked_candidates = OpportunityRanker.rank(approved_candidates, top_n=12)
    final_candidates = _select_diverse_candidates(ranked_candidates, max_total=5)

    # --------------------------------------------------
    # 🚀 EXECUTION & TELEMETRY STAGE
    # --------------------------------------------------
    # ✅ Fetch equity before starting the execution loop for the context snapshot
    current_equity = load_equity()

    for decision in final_candidates:
        intent = build_execution_intent(decision, mode=execution_mode)
        if not intent:
            continue

        # ✅ FIXED: Added trust_snapshot and equity_snapshot to resolve TypeError
        execution_ctx = ExecutionContext(
            execution_id=str(uuid.uuid4()),
            timestamp=datetime.now(timezone.utc),
            mode=execution_mode,
            dry_run=(execution_mode != "LIVE"),
            trust_snapshot=decision.get("confidence", 0.5),
            equity_snapshot=current_equity
        )

        execution_result = execution_router.route(
            intent=intent,
            execution_ctx=execution_ctx,
        )

        telemetry_payload = {
            **decision,
            **(execution_result if isinstance(execution_result, dict) else {})
        }

        TelemetryRecorder.record(telemetry_payload)
        DecisionJournal.record(telemetry_payload)

    # --------------------------------------------------
    # 🛠️ MAINTENANCE (TP/SL/EXIT)
    # --------------------------------------------------
    price_lookup = {}
    unique_symbols = list(set([s[0] for s in symbols_list]))
    for symbol in unique_symbols:
        df = data_provider.fetch(symbol, "5m", limit=1)
        if df is not None and not df.empty:
            price_lookup[symbol] = float(df.iloc[-1]["close"])

    TradeExitEngine.evaluate(data_provider=data_provider, mode=execution_mode)
    TradeLifecycleEngine.process_open_trades(price_lookup=price_lookup, mode=execution_mode)

if __name__ == "__main__":
    is_live = "--live" in sys.argv
    runtime_policy = resolve_runtime_policy(is_live_cli=is_live)
    execution_mode = runtime_policy.mode
    
    # ✅ SMART RESET: Purge trades older than 15m
    print(f"🧹 PURGING STALE {execution_mode} TRADES (15m Threshold)...")
    PaperTradeStore.clear_stale(mode=execution_mode, max_age_minutes=15)

    data_provider = MarketDataProvider(exchange_name="bybit", live=is_live)

    if is_live:
        from data.ws.bybit_candle_feed import BybitCandleFeed
        from data.ws.candle_router import CandleRouter

        universe = SymbolUniverse(provider=data_provider, top_n=20)
        symbols = universe.get_symbols()
        
        if GLOBAL_WS_FEED is None:
            GLOBAL_WS_FEED = BybitCandleFeed(symbols=symbols)
            GLOBAL_WS_FEED.start()

        data_provider.ws_feed = GLOBAL_WS_FEED
        data_provider.router = CandleRouter()
        data_provider.live_mode = True

        LiveExecutionLoop(
            run_once_fn=lambda: run_cycle(data_provider, execution_mode, runtime_policy),
            interval_seconds=FAST_INTERVAL,
            data_provider=data_provider,
            symbols=symbols,
            is_live=True,
        ).start()
    else:
        run_cycle(data_provider, execution_mode, runtime_policy)