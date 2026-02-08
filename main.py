import sys
import os
import json
import logging
from pathlib import Path
from datetime import datetime, timezone

from dotenv import load_dotenv
load_dotenv()

# --------------------------------------------------
# 🔊 LOGGING (READ-ONLY)
# --------------------------------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("MIE")

# ================= LIVE LOOP =================
from runtime.live_loop import LiveExecutionLoop

# ================= EXECUTION =================
from execution.paper_executor import PaperExecutor
from execution.execution_router import ExecutionRouter
from execution.state.paper_trade_store import PaperTradeStore

# ================= RANKING =================
from ranking.symbol_universe import SymbolUniverse

# ================= SETUP / COOLDOWN =================
from signals.state.setup_store import SetupStore
from signals.state.opportunity_cooldown import OpportunityCooldown
from signals.state.symbol_cooldown import SymbolCooldownStore

# ================= TELEMETRY =================
from telemetry.scan_metrics import ScanMetricsCollector
from telemetry.shadow_drift_aggregator import ShadowDriftAggregator
from telemetry.drift_stability import DriftStabilityScorer
from telemetry.promotion_dryrun import PromotionDryRun
from telemetry.scan_trace import ScanTrace
from telemetry.engine_heartbeat import write_heartbeat
from telemetry.telemetry_recorder import TelemetryRecorder
from telemetry.promotion_freeze import PromotionFreezeWindow
from telemetry.shadow_learning_cooldown import ShadowLearningCooldown

# ================= CONFIDENCE PIPELINE =================
from telemetry.confidence_engine import ConfidenceEngine
from telemetry.confidence_decay import ConfidenceDecay
from telemetry.confidence_by_regime import ConfidenceByRegime
from telemetry.confidence_weighted import ConfidenceWeighted
from telemetry.confidence_ema import ConfidenceEMA
from telemetry.confidence_stability import ConfidenceStability
from telemetry.confidence_trend import ConfidenceTrend
from telemetry.confidence_health import ConfidenceHealth
from telemetry.promotion_score import PromotionScore

# ================= PROMOTION GOVERNANCE =================
from telemetry.promotion_eligibility import PromotionEligibility
from telemetry.promotion_simulator import PromotionSimulator
from telemetry.promotion_safety_matrix import (
    PromotionSafetyDecision,
    PromotionSafetyMatrix,
)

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

# ================= TRUST =================
from attribution.trust_store import StrategyRegimeTrustStore

# ================= LEARNING =================
from learning.learning_gate import is_learning_enabled


PHASE = 193
FAST_INTERVAL = 60
SCAN_SNAPSHOT_FILE = Path("telemetry/scan_snapshot.json")


def run_once() -> None:
    now = datetime.now(timezone.utc)

    # --------------------------------------------------
    # HEARTBEAT
    # --------------------------------------------------
    write_heartbeat(
        phase=PHASE,
        status="RUNNING",
        timestamp=now.isoformat(),
    )

    scan_collector = ScanMetricsCollector()
    shadow_drift = ShadowDriftAggregator()
    promotion_dryrun = PromotionDryRun()

    is_live = "--live" in sys.argv
    DRY_RUN = is_live and os.getenv("REAL_TRADING") != "1"
    execution_mode = "LIVE_DRY_RUN" if DRY_RUN else ("LIVE" if is_live else "REPLAY")

    logger.info(f"🚀 MIE Phase {PHASE} | Mode: {execution_mode}")

    scan_snapshot = {
        "timestamp": now.isoformat(),
        "mode": execution_mode,
        "symbols": [],
    }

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

    StrategyRegimeTrustStore.load(mode=execution_mode)

    setup_store = SetupStore()
    cooldown = OpportunityCooldown(Path("storage/state/opportunity_cooldown.json"))
    symbol_cooldown = SymbolCooldownStore()

    paper_executor = PaperExecutor()
    execution_router = ExecutionRouter(paper_executor=paper_executor)

    brain_manager = BrainManager(
        data_provider=data_provider,
        data_storage=data_storage,
        pipeline=pipeline,
    )

    for symbol, timeframe in symbols:
        brain_manager.add_symbol(symbol, timeframe)

    raw_results = brain_manager.scan(limit=200)

    for raw in raw_results:
        if not raw:
            continue

        decision = normalize_decision(
            raw,
            symbol=raw["symbol"],
            timeframe=raw["timeframe"],
            mode=execution_mode,
        )

        TelemetryRecorder.record(decision)

        scan_snapshot["symbols"].append(
            {
                "symbol": decision.get("symbol"),
                "timeframe": decision.get("timeframe"),
                "regime": decision.get("regime"),
                "verdict": decision.get("verdict"),
                "confidence": decision.get("confidence"),
                "approved": decision.get("approved"),
                "reason": decision.get("reason"),
            }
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

    SCAN_SNAPSHOT_FILE.parent.mkdir(parents=True, exist_ok=True)
    SCAN_SNAPSHOT_FILE.write_text(json.dumps(scan_snapshot, indent=2))

    # --------------------------------------------------
    # LEARNING LOG (READ-ONLY)
    # --------------------------------------------------
    learning_enabled = is_learning_enabled({}, {})
    logger.info(
        "🔓 Learning enabled — engine may adapt"
        if learning_enabled
        else "🔒 Learning locked — engine in observation mode"
    )

    # --------------------------------------------------
    # CONFIDENCE → PROMOTION SCORE
    # --------------------------------------------------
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

    # --------------------------------------------------
    # PHASE 194 — SAFE READINESS INPUTS
    # --------------------------------------------------
    try:
        closed_trades = len(PaperTradeStore.load_closed_trades())
    except Exception:
        closed_trades = 0

    shadow_samples = len(shadow_deltas)

    in_recovery = (
        PromotionFreezeWindow().active
        if hasattr(PromotionFreezeWindow(), "active")
        else False
    )

    in_cooldown = (
        ShadowLearningCooldown().active
        if hasattr(ShadowLearningCooldown(), "active")
        else False
    )

    starvation = PromotionEligibility.detect_starvation()

    # --------------------------------------------------
    # PHASE 194.2 — PROMOTION ELIGIBILITY
    # --------------------------------------------------
    eligibility_payload = PromotionEligibility().evaluate(
        closed_trades=closed_trades,
        shadow_samples=shadow_samples,
        in_recovery=in_recovery,
        in_cooldown=in_cooldown,
        starvation=starvation,
    )
    PromotionEligibility.persist(eligibility_payload)

    # ==================================================
    # PHASE 194.4 — PROMOTION SIMULATION (DRY-RUN)
    # ==================================================
    eligibility = json.loads(
        Path("telemetry/promotion_eligibility.json").read_text()
    )

    trust_snapshot = StrategyRegimeTrustStore.load(
        mode=execution_mode
    ).snapshot()

    simulator = PromotionSimulator()
    simulator.simulate(
        trust_snapshot=trust_snapshot,
        deltas=shadow_deltas,
        scope="GLOBAL",
        allowed=eligibility["eligible"],
        reason=eligibility["reason"],
    )

    # ==================================================
    # PHASE 194.5 — PROMOTION REVIEW (DISABLED FOR NOW)
    # ==================================================
    # promotion_review = PromotionReview()
    #
    # review_payload = promotion_review.evaluate(
    #     eligibility=eligibility_payload,
    #     safety_decision=PromotionSafetyDecision.load_latest(),
    #     simulation=PromotionSimulator.load_latest(),
    # )
    #
    # PromotionReview.persist(review_payload)

    # --------------------------------------------------
    # FINALIZATION
    # --------------------------------------------------
    ScanTrace.write(payload={"phase": PHASE, "timestamp": now.isoformat()})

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
