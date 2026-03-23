from datetime import datetime
import os

from telemetry.live_event_stream import emit_event

from core.types import Verdict
from core.state.machine import TradeStateMachine

from indicators.engine import IndicatorEngine
from context.context_snapshot import ContextSnapshot
from core.snapshot_store import store_snapshot

from analytics.wait_store import WaitStore
from signals.thresholds import CONFIDENCE_THRESHOLDS

from execution.intent_builder import build_execution_intent
from alerts.console_alert import emit_console_alert

from context.builder import ContextBuilder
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

        if data_provider is None or data_storage is None:
            raise RuntimeError("ContextBuilder requires data_provider + data_storage")

        self.context_builder = ContextBuilder(
            data_provider=data_provider,
            data_storage=data_storage,
        )

        self.state_machine = TradeStateMachine()
        self.indicator_engine = IndicatorEngine()

        self.last_bar_ts: dict[str, datetime] = {}
        self.warmup_bars = 50

    def _enrich_decision_defaults(self, decision: dict) -> dict:
        decision.setdefault("confidence", None)
        decision.setdefault("setup_grade", None)
        decision.setdefault("htf_aligned", None)
        decision.setdefault("structure_ok", None)
        decision.setdefault("impulse_ok", None)
        decision.setdefault("notes", [])
        return decision

    def run(self, market_context):

        symbol = market_context.symbol
        df = market_context.df

        if df is None:
            print(f"[PIPELINE] {symbol} | df=None")
            return []

        print(f"[PIPELINE] {symbol} | df_len={len(df)}")

        if market_context.mode == "LIVE":
            try:
                current_ts = df.index[-1]
            except Exception:
                print(f"[PIPELINE] {symbol} | invalid dataframe index")

                decision = self._enrich_decision_defaults({
                    "approved": False,
                    "verdict": Verdict.SKIP,
                    "notes": ["Invalid or missing dataframe index"],
                })

                store_snapshot(decision)
                return [decision]

            if self.last_bar_ts.get(symbol) == current_ts:
                decision = self._enrich_decision_defaults({
                    "approved": False,
                    "verdict": Verdict.SKIP,
                    "notes": [f"Duplicate bar for {symbol} — decision already made"],
                })

                store_snapshot(decision)
                return [decision]

            self.last_bar_ts[symbol] = current_ts

        if len(df) < self.warmup_bars:
            decision = self._enrich_decision_defaults({
                "approved": False,
                "verdict": Verdict.SKIP,
                "notes": ["Cold start — insufficient warmup bars"],
            })

            store_snapshot(decision)
            return [decision]

        market_context.df = self.indicator_engine.enrich(df)
        market_context.detect_regime()

        print(f"[PIPELINE] {symbol} | regime={market_context.regime}")

        context = ContextSnapshot()
        context.htf_bias = getattr(market_context, "htf_bias", None)
        market_context.context = context

        signals = self.signal_engine.generate(market_context)

        print(f"[PIPELINE] {symbol} | signals={len(signals) if signals else 0}")

        if not signals:
            decision = self._enrich_decision_defaults({
                "symbol": symbol,
                "timeframe": market_context.timeframe,
                "mode": market_context.mode,
                "approved": False,
                "verdict": Verdict.IDLE,
                "notes": ["No actionable signal"],
                "regime": getattr(market_context, "regime", None),
            })

            store_snapshot(decision)

            emit_event(
                "DECISION_GENERATED",
                {
                    "symbol": symbol,
                    "timeframe": market_context.timeframe,
                    "signal": None,
                    "confidence": None,
                    "regime": str(decision.get("regime")) if decision.get("regime") else None,
                    "verdict": "IDLE",
                    "mode": market_context.mode,
                },
            )

            # Keep non-actionable decision in the stream for observability.
            return [decision]

        if not isinstance(signals, list):
            signals = [signals]

        decisions = []

        for raw in signals:
            decision = normalize_decision(
                raw,
                symbol=symbol,
                timeframe=market_context.timeframe,
                mode=market_context.mode,
            )

            print(
                f"📈 {symbol} verdict={decision.get('verdict')} "
                f"conf={decision.get('confidence')}"
            )

            decisions.append(decision)

        for d in decisions:
            emit_event(
                "DECISION_GENERATED",
                {
                    "symbol": d.get("symbol"),
                    "timeframe": d.get("timeframe"),
                    "signal": d.get("signal"),
                    "confidence": d.get("confidence"),
                    "regime": str(d.get("regime")) if d.get("regime") else None,
                    "verdict": str(d.get("verdict")) if d.get("verdict") else None,
                    "mode": d.get("mode"),
                },
            )

            # ---------------------------------
            # Persist decision for dashboard
            # ---------------------------------
            import json
            from pathlib import Path

            log_file = (
                "logs/decisions.replay.jsonl"
                if d.get("mode") == "REPLAY"
                else "logs/decisions.live.jsonl"
            )

            Path("logs").mkdir(exist_ok=True)

            with open(log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(d, default=str) + "\n")

        return decisions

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
        print(f"[PIPELINE] {symbol} | run_symbol invoked")

        history = limit or bars
        if history is None:
            raise ValueError("run_symbol requires limit or bars")

        context = self.context_builder.build(
            symbol=symbol,
            timeframe=timeframe,
            bars=history,
        )

        if context is None:
            print(f"[PIPELINE] {symbol} | df=None")
            return []

        print(f"[PIPELINE] {symbol} | df_len={len(context.df)}")
        context.df = self.indicator_engine.enrich(context.df)

        self.mode = mode
        self.signal_engine.mode = mode

        raw_decisions = self.signal_engine.generate(context) or []

        print(f"[PIPELINE] {symbol} | signals={len(raw_decisions)}")

        decisions = []

        for raw in raw_decisions:
            decision = normalize_decision(
                raw,
                symbol=symbol,
                timeframe=timeframe,
                mode=mode,
            )

            print(
                f"📈 {symbol} verdict={decision.get('verdict')} "
                f"conf={decision.get('confidence')}"
            )

            decisions.append(decision)

        return decisions
