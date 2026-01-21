# core/pipeline.py

from datetime import datetime
import os

from core.types import Verdict
from core.state.machine import TradeStateMachine

from indicators.engine import IndicatorEngine
from context.context_snapshot import ContextSnapshot
from core.snapshot_store import store_snapshot

from explainability.verdict_explainer import explain_verdict
from explainability.signal_explainer import explain_signal
from explainability.confidence_explainer import explain_confidence
from explainability.risk_explainer import explain_risk
from explainability.state_explainer import explain_state

from analytics.wait_store import WaitStore
from signals.thresholds import CONFIDENCE_THRESHOLDS

from execution.intent_builder import build_execution_intent
from alerts.console_alert import emit_console_alert

# ✅ CORRECT IMPORT
from context.builder import ContextBuilder

# 🔑 REQUIRED FOR BACKTEST NORMALIZATION
from core.decision_normalizer import normalize_decision


class IntelligencePipeline:
    def __init__(
        self,
        *,
        signal_engine,
        risk_engine=None,
        execution_engine=None,
        data_provider=None,
        data_storage=None,
        is_replay: bool = False,
    ):
        self.signal_engine = signal_engine
        self.risk_engine = risk_engine
        self.execution_engine = execution_engine
        self.is_replay = is_replay

        self.mode = "REPLAY" if is_replay else "LIVE"

        # --------------------------------------------------
        # ✅ CONTEXT BUILDER (MANDATORY)
        # --------------------------------------------------
        if data_provider is None or data_storage is None:
            raise RuntimeError("ContextBuilder requires data_provider + data_storage")

        self.context_builder = ContextBuilder(
            data_provider=data_provider,
            data_storage=data_storage,
        )

        self.state_machine = TradeStateMachine()
        self.indicator_engine = IndicatorEngine()

        self.last_bar_ts = None
        self.warmup_bars = 50

    # --------------------------------------------------
    # 🧠 DECISION NORMALIZATION
    # --------------------------------------------------
    def _enrich_decision_defaults(self, decision: dict):
        decision.setdefault("confidence", None)
        decision.setdefault("setup_grade", None)
        decision.setdefault("htf_aligned", None)
        decision.setdefault("structure_ok", None)
        decision.setdefault("impulse_ok", None)
        decision.setdefault("notes", [])
        return decision

    # --------------------------------------------------
    # 🧠 MAIN PIPELINE (LIVE / REPLAY)
    # --------------------------------------------------
    def run(self, market_context):
        """
        Full intelligence flow (PHASE-43 WAIT-aware)
        """

        if market_context.mode == "LIVE":
            try:
                current_ts = market_context.df.index[-1]
            except Exception:
                decision = self._enrich_decision_defaults({
                    "approved": False,
                    "verdict": Verdict.SKIP,
                    "notes": ["Invalid or missing dataframe index"],
                })
                store_snapshot(decision)
                return decision

            if self.last_bar_ts == current_ts:
                decision = self._enrich_decision_defaults({
                    "approved": False,
                    "verdict": Verdict.SKIP,
                    "notes": ["Duplicate bar — decision already made"],
                })
                store_snapshot(decision)
                return decision

            self.last_bar_ts = current_ts

        if len(market_context.df) < self.warmup_bars:
            decision = self._enrich_decision_defaults({
                "approved": False,
                "verdict": Verdict.SKIP,
                "notes": ["Cold start — insufficient warmup bars"],
            })
            store_snapshot(decision)
            return decision

        market_context.df = self.indicator_engine.enrich(market_context.df)
        market_context.detect_regime()

        context = ContextSnapshot()
        context.htf_bias = getattr(market_context, "htf_bias", None)
        market_context.context = context

        signals = self.signal_engine.generate(market_context)
        if not signals:
            return []

        if not isinstance(signals, list):
            signals = [signals]

        decisions = []
        for raw in signals:
            d = normalize_decision(
                raw,
                symbol=market_context.symbol,
                timeframe=market_context.timeframe,
                mode=market_context.mode,
            )
            decisions.append(d)

        return decisions

    # --------------------------------------------------
    # 🧪 BACKTEST / REPLAY / LIVE ADAPTER (UNIFIED)
    # --------------------------------------------------
    def run_symbol(
        self,
        *,
        symbol: str,
        timeframe: str,
        limit: int | None = None,
        bars: int | None = None,
        mode: str = "BACKTEST",
        **kwargs,
    ):
        """
        Unified symbol runner for LIVE / REPLAY / BACKTEST
        """

        history = limit or bars
        if history is None:
            raise ValueError("run_symbol requires limit or bars")

        context = self.context_builder.build(
            symbol=symbol,
            timeframe=timeframe,
            bars=history,
        )

        if context is None:
            return []

        # --------------------------------------------------
        # 🔥 BACKTEST MODE PROPAGATION (REQUIRED)
        # --------------------------------------------------
        self.mode = mode
        self.signal_engine.mode = mode

        # --------------------------------------------------
        # 🔑 CRITICAL: NORMALIZATION PATH
        # --------------------------------------------------
        raw_decisions = self.signal_engine.generate(context) or []

        decisions = []
        for raw in raw_decisions:
            d = normalize_decision(
                raw,
                symbol=symbol,
                timeframe=timeframe,
                mode=mode,
            )
            decisions.append(d)

        return decisions
