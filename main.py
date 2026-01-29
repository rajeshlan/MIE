# main.py

import sys
import os
from pathlib import Path
from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv()

# ================= LIVE LOOP =================
from runtime.live_loop import LiveExecutionLoop

# ================= EXECUTION =================
from execution.execution_freeze import ExecutionFreeze
from execution.paper_executor import PaperExecutor
from execution.execution_gate import ExecutionGate
from execution.execution_router import ExecutionRouter
from execution.audit.execution_audit import ExecutionAudit

# ================= ANALYTICS =================
from analytics.equity_curve_engine import load_equity

# ================= STATE =================
from execution.state.paper_trade_store import PaperTradeStore

# ================= RANKING =================
from ranking.symbol_universe import SymbolUniverse
from ranking.opportunity_ranker import OpportunityRanker
from ranking.ranked_opportunities import save_ranked_opportunities

# ================= SETUP / COOLDOWN =================
from signals.state.setup_store import SetupStore
from signals.state.opportunity_cooldown import OpportunityCooldown
from signals.state.symbol_cooldown import SymbolCooldownStore

# ================= OBSERVABILITY =================
from observability.decision_snapshot import DecisionSnapshot
from observability.intent_snapshot import IntentSnapshot
from observability.live_state import LiveStateMirror

# ================= TELEMETRY =================
from telemetry.symbol_timer import SymbolTimer
from telemetry.scan_metrics import ScanMetricsCollector
from telemetry.learning_events import LearningEventRecorder
from telemetry.learning_readiness import LearningReadinessEvaluator
from telemetry.shadow_drift_aggregator import ShadowDriftAggregator
from telemetry.drift_stability import DriftStabilityScorer
from telemetry.shadow_learning_contract import ShadowLearningContract
from telemetry.shadow_learning_cooldown import ShadowLearningCooldown
from telemetry.promotion_eligibility import PromotionEligibility
from telemetry.promotion_warmup import PromotionWarmupCounter
from telemetry.promotion_safety import PromotionSafety
from telemetry.promotion_arming import PromotionArming
from telemetry.promotion_dryrun import PromotionDryRun
from telemetry.promotion_audit import PromotionAudit
from telemetry.promotion_review import PromotionReview
from telemetry.promotion_final_lock import PromotionFinalLock
from telemetry.promotion_freeze import PromotionFreezeWindow
from telemetry.promotion_stability import PromotionStabilityValidator
from telemetry.promotion_simulator import PromotionSimulator
from telemetry.confidence_engine import ConfidenceEngine
from telemetry.confidence_decay import ConfidenceDecay
from telemetry.confidence_by_regime import ConfidenceByRegime
from telemetry.confidence_weighted import ConfidenceWeighted
from telemetry.confidence_ema import ConfidenceEMA
from telemetry.confidence_stability import ConfidenceStability
from telemetry.confidence_trend import ConfidenceTrend
from telemetry.confidence_health import ConfidenceHealth
from telemetry.promotion_score import PromotionScore
from telemetry.scan_trace import ScanTrace
from telemetry.engine_heartbeat import write_heartbeat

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

# ================= INTENTS =================
from execution.intent_builder import build_execution_intent

# ================= TRUST =================
from attribution.trust_store import StrategyRegimeTrustStore


PHASE = 191
FAST_INTERVAL = 60
SLOW_INTERVAL = 180


def run_once() -> None:
    now = datetime.now(timezone.utc)

    # --------------------------------------------------
    # HEARTBEAT — SCAN START (TZ-AWARE)
    # --------------------------------------------------
    write_heartbeat(
        phase=PHASE,
        status="RUNNING",
        timestamp=datetime.now(timezone.utc).isoformat(),
    )

    scan_collector = ScanMetricsCollector()
    learning_events = LearningEventRecorder()
    learning_readiness = LearningReadinessEvaluator()
    shadow_drift = ShadowDriftAggregator()
    shadow_contract = ShadowLearningContract()

    promotion_audit = PromotionAudit()
    promotion_safety = PromotionSafety()
    promotion_arming = PromotionArming()
    promotion_dryrun = PromotionDryRun()
    promotion_freeze = PromotionFreezeWindow()
    promotion_stability = PromotionStabilityValidator()
    promotion_simulator = PromotionSimulator()

    is_live = "--live" in sys.argv
    DRY_RUN = is_live and os.getenv("REAL_TRADING") != "1"
    execution_mode = "LIVE_DRY_RUN" if DRY_RUN else ("LIVE" if is_live else "REPLAY")
    mode = execution_mode

    print(f"\n=== MARKET INTELLIGENCE ENGINE :: PHASE {PHASE} ===\n")

    # ==================================================
    # SCAN TRACE — INIT
    # ==================================================
    scan_trace = {
        "scan_id": now.isoformat(),
        "mode": mode,
        "symbols_scanned": [],
        "regimes_detected": {},
        "strategies": {},
        "gates": {},
        "counterfactuals": {},
    }

    symbol_timer = SymbolTimer(warn_ms=800)
    signal_engine = SignalEngine()
    risk_engine = RiskEngine(is_replay=not is_live)

    data_provider = MarketDataProvider(exchange_name="bybit")
    data_storage = MarketDataStorage()

    universe = SymbolUniverse(
        provider=data_provider,
        top_n=20,
        min_volume_usdt=5_000_000,
        timeframe="5m",
        refresh_minutes=30,
    )

    symbols = universe.get_symbols()
    scan_collector.record_scanned(len(symbols))

    pipeline = IntelligencePipeline(
        signal_engine=signal_engine,
        risk_engine=risk_engine,
        data_provider=data_provider,
        data_storage=data_storage,
        is_replay=not is_live,
    )

    trust_store = StrategyRegimeTrustStore.load(mode=execution_mode)

    setup_store = SetupStore()
    cooldown = OpportunityCooldown(Path("storage/state/opportunity_cooldown.json"))
    symbol_cooldown = SymbolCooldownStore()

    paper_executor = PaperExecutor()
    execution_router = ExecutionRouter(
        paper_executor=paper_executor,
        shadow_executor=None,
        live_executor=None,
    )

    brain_manager = BrainManager(
        data_provider=data_provider,
        data_storage=data_storage,
        pipeline=pipeline,
    )

    for symbol, timeframe in symbols:
        brain_manager.add_symbol(symbol, timeframe)
        scan_trace["symbols_scanned"].append(symbol)
        scan_trace["regimes_detected"][symbol] = "UNKNOWN"

    raw_results = brain_manager.scan(limit=200)

    results = []
    for raw in raw_results:
        if not raw:
            continue

        decision = normalize_decision(
            raw,
            symbol=raw["symbol"],
            timeframe=raw["timeframe"],
            mode=execution_mode,
        )

        if (
            setup_store.seen_recently(decision)
            or cooldown.is_blocked(decision)
            or not approval_gate(decision, mode=execution_mode).get("approved")
            or not evaluate_risk(risk_engine, decision).allowed
        ):
            continue

        setup_store.record(decision)
        cooldown.record(decision)
        results.append(decision)

    from execution.capital_allocator import CapitalAllocator
    from execution.risk_aggregator import RiskAggregator

    capital_allocator = CapitalAllocator(trust_store)
    ranked_decisions = OpportunityRanker.rank(
        RiskAggregator.evaluate(capital_allocator.allocate(results))
    )

    execution_ctx = ExecutionFreeze.build_context(
        mode=execution_mode,
        dry_run=DRY_RUN,
        trust_store=trust_store,
        equity_curve=load_equity(),
    )

    for decision in ranked_decisions:
        allowed, _ = ExecutionGate(
            active_trades=PaperTradeStore,
            symbol_cooldown=symbol_cooldown,
            capital_allocator=capital_allocator,
        ).allow(decision)

        if allowed:
            intent = build_execution_intent(decision, mode=execution_mode)
            if intent:
                execution_router.route(intent, execution_ctx)

    # ==================================================
    # CONFIDENCE → PROMOTION SCORE (READ-ONLY)
    # ==================================================
    shadow_deltas = promotion_dryrun.deltas if hasattr(promotion_dryrun, "deltas") else []

    confidence_final = ConfidenceDecay.apply(
        current=ConfidenceEngine.compute(shadow_deltas=shadow_deltas),
        previous=ConfidenceDecay.load_previous(
            Path("telemetry/confidence_scores.json")
        ),
    )
    ConfidenceEngine.persist(confidence_final)

    regime_confidence = ConfidenceByRegime.compute(shadow_deltas=shadow_deltas)
    ConfidenceByRegime.persist(regime_confidence)

    weighted_confidence = ConfidenceWeighted.compute(
        by_regime_payload=regime_confidence
    )
    ConfidenceWeighted.persist(weighted_confidence)

    ema_payload = ConfidenceEMA.compute(
        current_weighted=weighted_confidence,
        previous_ema=ConfidenceEMA.load_previous(),
    )
    ConfidenceEMA.persist(ema_payload)

    stability_payload = ConfidenceStability.compute(
        ema_value=ema_payload["confidence_ema"]
    )
    ConfidenceStability.persist(stability_payload)

    trend_payload = ConfidenceTrend.compute(
        ema_value=ema_payload["confidence_ema"]
    )
    ConfidenceTrend.persist(trend_payload)

    health_payload = ConfidenceHealth.compute(
        ema_payload=ema_payload,
        stability_payload=stability_payload,
        trend_payload=trend_payload,
    )
    ConfidenceHealth.persist(health_payload)

    promotion_score_payload = PromotionScore.compute(
        confidence_health_payload=health_payload
    )
    PromotionScore.persist(promotion_score_payload)

    # ==================================================
    # SCAN TRACE — FINAL WRITE
    # ==================================================
    ScanTrace.write(payload=scan_trace)

    shadow_drift.flush()
    DriftStabilityScorer(
        source=Path("telemetry/shadow_drift_summary.json")
    ).run()


if __name__ == "__main__":
    if "--live" in sys.argv:
        LiveExecutionLoop(
            run_once_fn=run_once,
            interval_seconds=FAST_INTERVAL,
            name="MARKET_INTELLIGENCE_LIVE",
        ).start()
    else:
        run_once()
