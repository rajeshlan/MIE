# main.py

import sys
import os
import json
import uuid
from pathlib import Path
from datetime import datetime, timezone

# ✅ FIX 6 — CRITICAL ENV LOADING
from dotenv import load_dotenv
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

if os.getenv("MIE_DEBUG_FORCE") in ("1", "true", "yes", "on"):
    print("🚀 [ENV] MIE_DEBUG_FORCE is ACTIVE")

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
from execution.state.paper_trade_store import PaperTradeStore
from execution.execution_gate import ExecutionGate

# ================= ALERTS =================
from alerts.router import AlertRouter
from alerts.throttle import AlertThrottle

# ================= RANKING =================
from ranking.symbol_universe import SymbolUniverse
from ranking.opportunity_ranker import OpportunityRanker

# ================= TELEMETRY =================
from telemetry.engine_heartbeat import write_heartbeat
from telemetry.telemetry_recorder import TelemetryRecorder
from telemetry.decision_journal import DecisionJournal, log_decision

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

# ================= TEMP MOCK CLASSES =================
class MockCooldown:
    def is_blocked(self, symbol): return False

class MockAllocator:
    def can_allocate(self, intent): return True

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
        mode=execution_mode
    )

    engine_logger.info(f"MIE Phase {PHASE} | Mode: {execution_mode}")

    signal_engine = SignalEngine(data_provider)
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

    raw_results = brain_manager.scan(limit=200)
    engine_logger.info(f"LIVE RAW RESULTS COUNT: {len(raw_results)}")

    alert_router = AlertRouter(throttle=AlertThrottle())
    
    # SNIPER SELECTION
    valid_results = [r for r in raw_results if (r.get("confidence") is not None)]
    valid_results = sorted(valid_results, key=lambda x: x.get("confidence") or 0, reverse=True)[:10]

    confidence_stats = [r.get("confidence", 0) for r in valid_results]

    if not valid_results:
        engine_logger.info("⚠️ NO VALID SIGNALS TO EXECUTE")
    else:
        # ⚙️ EXECUTION INFRASTRUCTURE SETUP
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
            active_trade_store=PaperTradeStore  # ✅ FIX: Properly Wired
        )

        full_decisions_list = []
        signal_df_cache = {}
        
        for raw in valid_results:
            decision = normalize_decision(
                raw,
                symbol=raw["symbol"],
                timeframe=raw["timeframe"],
                mode=execution_mode,
            )

            key = (decision["symbol"], decision["timeframe"], 50)
            signal_df = signal_df_cache.get(key)
            if signal_df is None:
                signal_df = data_provider.fetch(decision["symbol"], decision["timeframe"], limit=50)
                signal_df_cache[key] = signal_df
            
            flow = flowpulse.evaluate(signal_df, decision.get("signal"))
            decision.update(flow) 
            
            ict_ctx = evaluate_ict_context(signal_df)
            decision.update({
                "ict_mss": ict_ctx.get("mss"),
                "ict_liquidity_sweep": ict_ctx.get("liquidity_sweep"),
            })

            # ✅ ROOT CAUSE 3 FIX: EXPLICITLY SET THE APPROVED FLAG
            approval = approval_gate(decision, mode=execution_mode)
            if not approval.get("approved"):
                continue

            decision["approved"] = True
            decision["approval_reason"] = approval.get("reason")

            if not evaluate_risk(risk_engine, decision).allowed:
                continue

            # ✅ FIX: Construct trade geometry using explicit entry field
            trade = build_futures_trade_from_atr(
                symbol=decision["symbol"],
                side="LONG" if decision.get("signal") in ["BUY", "LONG"] else "SHORT",
                entry_price=decision.get("entry") or decision.get("price"),
                atr=decision.get("atr"),
                regime=decision.get("regime", "RANGE"),
                rr=decision.get("rr") or 1.5,
                strategy=decision.get("strategy")
            )

            if trade:
                decision.update(trade)
                full_decisions_list.append(decision)

        # 🏆 RANKING
        ranked_candidates = OpportunityRanker.rank(full_decisions_list, top_n=12)
        final_candidates = _select_diverse_candidates(ranked_candidates, max_total=5)
        
        # Filter for high quality
        final_candidates = [d for d in final_candidates if (d.get("confidence") or 0) >= 0.55]

        execution_gate = ExecutionGate(
            active_trades=PaperTradeStore,
            symbol_cooldown=MockCooldown(), 
            capital_allocator=MockAllocator()
        )

        current_equity = load_equity()
        active_trades = PaperTradeStore.get_active(execution_mode)
        active_symbols = set([t.get("symbol") for t in active_trades])

        for ranked in final_candidates:
            try:
                full_decision = next(
                    d for d in full_decisions_list 
                    if d["symbol"] == ranked["symbol"]
                )
            except StopIteration:
                continue

            # ----------------------------------------
            # ✅ FIX: Ensure full trade geometry exists BEFORE intent_builder
            # ----------------------------------------
            if not full_decision.get("entry"):
                full_decision["entry"] = full_decision.get("price")

            entry = full_decision.get("entry")
            stop = full_decision.get("stop")
            target = full_decision.get("target")

            if entry and stop and target:
                try:
                    risk = abs(entry - stop)
                    reward = abs(target - entry)
                    if risk > 0:
                        rr = reward / risk
                        full_decision["rr"] = rr
                except Exception as e:
                    engine_logger.error(f"❌ FINAL RR ERROR: {e}")

            full_decision.setdefault("mode", execution_mode)

            if full_decision["symbol"] in active_symbols:
                engine_logger.info(f"⛔ SKIPPED: Active trade exists for {full_decision['symbol']}")
                continue

            # Build Intent
            intent = build_execution_intent(full_decision, mode=execution_mode)
            if not intent:
                continue

            execution_ctx = ExecutionContext(
                execution_id=str(uuid.uuid4()),
                timestamp=datetime.now(timezone.utc),
                mode=execution_mode,
                dry_run=(execution_mode != "LIVE"),
                trust_snapshot=full_decision.get("confidence", 0.5),
                equity_snapshot=current_equity
            )

            # Gate Check
            allowed, reason = execution_gate.allow(intent, execution_ctx, runtime_policy)
            if not allowed:
                engine_logger.info(f"❌ BLOCKED: {reason} | {full_decision['symbol']}")
                full_decision["block_reason"] = reason
                full_decision["approved"] = False
                log_decision(full_decision)
                continue

            # Route to execution
            execution_result = execution_router.route(intent=intent, execution_ctx=execution_ctx)
            
            # Record final result
            final_record = {**full_decision, **(execution_result if isinstance(execution_result, dict) else {})}
            log_decision(final_record)

    # 🛠️ MAINTENANCE
    price_lookup = {}
    unique_symbols = list(set([s[0] for s in symbols_list]))
    for symbol in unique_symbols:
        df = data_provider.fetch(symbol, "5m", limit=1)
        if df is not None and not df.empty:
            price_lookup[symbol] = float(df.iloc[-1]["close"])

    TradeExitEngine.evaluate(data_provider=data_provider, mode=execution_mode)
    TradeLifecycleEngine.process_open_trades(price_lookup=price_lookup, mode=execution_mode)

    # ✅ TELEMETRY
    telemetry_payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": execution_mode,
        "engine_phase": PHASE,
        "symbol_count": len(symbols_list),
        "valid_signals": len(valid_results),
        "avg_confidence": sum(confidence_stats) / len(confidence_stats) if confidence_stats else 0,
    }

    try:
        TelemetryRecorder.record(telemetry_payload)
    except Exception as e:
        engine_logger.error(f"❌ TELEMETRY ERROR: {e}")

if __name__ == "__main__":
    is_live = "--live" in sys.argv
    runtime_policy = resolve_runtime_policy(is_live_cli=is_live)
    execution_mode = runtime_policy.mode
    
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