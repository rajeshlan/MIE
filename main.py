# main.py

import sys
import os
from dotenv import load_dotenv

load_dotenv()

from runtime.live_loop import LiveExecutionLoop

# ================= ALERTS =================
from alerts.router import AlertRouter
from alerts.events import AlertEvent
from alerts.payloads import build_alert_payload
from alerts.throttle_store import AlertThrottleStore

from execution.intent_gate import is_execution_ready

# ================= EXECUTION =================
from execution.execution_freeze import ExecutionFreeze
from execution.paper_executor import PaperExecutor
from execution.paper_ledger import log_paper_fill
from execution.paper_exit_engine import PaperExitEngine
from execution.paper_exit_ledger import log_paper_exit
from analytics.equity_curve_engine import load_equity

# ================= DATA =================
from data.provider import MarketDataProvider
from data.storage import MarketDataStorage

# ================= SIGNAL / RISK =================
from signals.engine import SignalEngine
from risk.engine import RiskEngine

# ================= CORE =================
from core.pipeline import IntelligencePipeline
from core.decision_normalizer import normalize_decision
from core.approval_gate import evaluate as approval_gate
from risk.gate import evaluate_risk

# ================= BRAIN =================
from brains.brain_manager import BrainManager

# ================= SHADOW EXECUTION =================
from execution.shadow_executor import shadow_executor
from execution.shadow_trade_tracker import ShadowTradeTracker
from execution.shadow_outcome_logger import log_shadow_outcome

# ================= INTENTS =================
from execution.intent_builder import build_execution_intent

# ================= STORAGE =================
from storage.decision_logger import log_decision
from storage.snapshot_writer import write_snapshot

# ================= TRUST =================
from attribution.trust_store import StrategyRegimeTrustStore

# ================= RANKING =================
from ranking.synthetic_injector import inject_synthetic_decisions
from ranking.ranker import rank_decisions
from ranking.ranked_opportunities import rank_opportunities


def run_once():
    # ==================================================
    # 🔒 PHASE-89 — LIVE TRADING KILL-SWITCH (ENV)
    # ==================================================
    is_live = "--live" in sys.argv
    if is_live and not os.getenv("CONFIRM_LIVE_TRADING"):
        print("⛔ LIVE TRADING NOT CONFIRMED (ENV)")
        return

    print("\n=== MARKET INTELLIGENCE ENGINE :: PHASE 104 ===\n")

    DRY_RUN = is_live and os.getenv("REAL_TRADING") != "1"
    mode = "LIVE_DRY_RUN" if DRY_RUN else ("LIVE" if is_live else "REPLAY")

    throttle_store = AlertThrottleStore()
    alert_router = AlertRouter(throttle=throttle_store)

    SCAN_SYMBOLS = [
        ("BTCUSDT", "5m"),
        ("ETHUSDT", "5m"),
        ("SOLUSDT", "5m"),
    ]

    signal_engine = SignalEngine()
    risk_engine = RiskEngine(is_replay=not is_live)

    data_provider = MarketDataProvider(exchange_name="bybit")
    data_storage = MarketDataStorage()

    # ==================================================
    # 🔥 LIVE WS SETUP
    # ==================================================
    from data.ws.bybit_candle_feed import BybitCandleFeed
    from data.ws.candle_router import CandleRouter

    if is_live:
        ws_feed = BybitCandleFeed(SCAN_SYMBOLS)
        ws_feed.start()

        data_provider.ws_feed = ws_feed
        data_provider.live = True

        # ✅ FIXED — correct router instantiation
        data_provider.router = CandleRouter()

    pipeline = IntelligencePipeline(
        signal_engine=signal_engine,
        risk_engine=risk_engine,
        data_provider=data_provider,
        data_storage=data_storage,
        is_replay=not is_live,
    )
    pipeline.mode = mode

    trust_store = StrategyRegimeTrustStore.load(mode=mode)
    trust_store.tick_cooloffs()
    trust_store.decay_probation()
    trust_store.apply_trust_decay()
    trust_store.tick_cooldown()
    trust_store.save(mode)

    print("🧠 TRUST STORE LOADED:", trust_store.snapshot())

    # ==================================================
    # 🔒 PHASE-97 — LIVE CONFIDENCE + MANUAL CONFIRMATION
    # ==================================================
    if is_live and not trust_store.is_live_ready():
        if os.getenv("FORCE_PAPER") == "1":
            print("🧪 PAPER MODE OVERRIDE — Trust gate bypassed")
        else:
            print("⛔ LIVE TRADING NOT CONFIRMED (TRUST)")
            return

    signal_engine.trust_store = trust_store
    signal_engine.mode = mode

    shadow_tracker = ShadowTradeTracker()

    brain_manager = BrainManager(
        data_provider=data_provider,
        data_storage=data_storage,
        pipeline=pipeline,
    )

    for symbol, tf in SCAN_SYMBOLS:
        brain_manager.add_symbol(symbol, tf)

    raw_results = brain_manager.scan(limit=200)
    results: list[dict] = []

    # ==================================================
    # PAPER FILLS (LIVE SHADOW STATE)
    # ==================================================
    open_paper_fills: list[dict] = []

    # ==================================================
    # DECISION PIPELINE
    # ==================================================
    for raw in raw_results:
        if not raw:
            continue

        decision = normalize_decision(
            raw,
            symbol=raw.get("symbol"),
            timeframe=raw.get("timeframe"),
            mode=mode,
        )

        gate = approval_gate(decision, mode=mode)
        decision["approved"] = gate.get("approved")

        key = f"{decision['strategy']}::{decision['regime']}"
        if key in trust_store.cooloffs:
            decision["approved"] = False

        risk = evaluate_risk(risk_engine, decision)
        if decision["approved"] and not risk.allowed:
            decision["approved"] = False

        shadow = shadow_executor(decision)
        if shadow:
            decision.update(shadow)
            shadow_tracker.register(decision)

        update = shadow_tracker.update(
            decision.get("symbol"),
            decision.get("timeframe"),
            decision.get("price"),
        )

        if update:
            update["mode"] = mode
            log_shadow_outcome(update, trust_store)

            from analytics.equity_curve_engine import update_equity
            update_equity(update.get("pnl", 0.0))

        # --------------------------------------------------
        # PHASE-104 — PAPER EXIT CHECK
        # --------------------------------------------------
        if mode == "LIVE":
            price = decision.get("price")

            for fill in list(open_paper_fills):
                closed = PaperExitEngine.evaluate(
                    fill=fill,
                    price=price,
                )
                if closed:
                    log_paper_exit(closed)
                    open_paper_fills.remove(fill)

                    print(
                        f"📤 PAPER EXIT | {closed['symbol']} | "
                        f"{closed['outcome']} | pnl={closed['pnl']}"
                    )

        log_decision(decision, mode=mode)
        write_snapshot(decision)
        results.append(decision)

    # ==================================================
    # CAPITAL ALLOCATION
    # ==================================================
    from execution.capital_allocator import CapitalAllocator

    allocator = CapitalAllocator(trust_store)
    allocated = allocator.allocate(results)

    from execution.risk_aggregator import RiskAggregator
    final_decisions = RiskAggregator.evaluate(allocated)

    from analytics.expectancy_engine import compute_expectancy, compute_summary
    expectancy = compute_expectancy()
    expectancy_summary = compute_summary(expectancy)

    from execution.trading_guard import TradingGuard
    equity_curve = load_equity()

    guard_state = TradingGuard.allow_trading(
        equity_curve=equity_curve,
        expectancy_summary=expectancy_summary,
        trust_store=trust_store,
    )

    print(f"🛡️ GUARD STATE = {guard_state}")

    # ==================================================
    # 🧪 DEV OVERRIDE — PAPER DURING RECOVERY (TEMP)
    # ==================================================
    if guard_state == "RECOVERY" and os.getenv("FORCE_PAPER") == "1":
        print("🧪 DEV OVERRIDE: Allowing PAPER execution during recovery")
        guard_state = True

    if guard_state is False:
        print("🚨 SYSTEM HALTED")
        return

    execution_ctx = ExecutionFreeze.build_context(
        mode=mode,
        dry_run=DRY_RUN,
        trust_store=trust_store,
        equity_curve=equity_curve,
    )

    # ==================================================
    # PAPER EXECUTION (LIVE)
    # ==================================================
    for d in final_decisions:
        intent = build_execution_intent(d, mode=mode)
        if not intent:
            continue

        if not is_execution_ready(intent):
            continue

        if mode == "LIVE":
            fill = PaperExecutor.execute(
                intent=intent,
                execution_ctx=execution_ctx,
            )
            log_paper_fill(fill)
            open_paper_fills.append(fill)


# ==================================================
# LIVE LOOP
# ==================================================
if __name__ == "__main__":
    if "--live" in sys.argv:
        loop = LiveExecutionLoop(
            run_once_fn=run_once,
            interval_seconds=60,
            name="MARKET_INTELLIGENCE_LIVE",
        )
        loop.start()
    else:
        run_once()
