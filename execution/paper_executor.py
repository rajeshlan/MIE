import random
import time
from datetime import datetime, timezone

from telemetry.live_event_stream import emit_event
from core.engine_logger import setup_engine_logger

from execution.execution_freeze import ExecutionFreeze, ExecutionContext
from execution.state.paper_trade_store import PaperTradeStore

from alerts.router import AlertRouter
from alerts.throttle_store import AlertThrottleStore
from alerts.events import AlertEvent


engine_logger = setup_engine_logger()


class PaperExecutor:
    """
    PHASE-103 — MICRO LIVE PAPER EXECUTION
    """

    @staticmethod
    def execute(*, intent, execution_ctx: ExecutionContext):

        engine_logger.info("ENTERED PaperExecutor.execute")

        ExecutionFreeze.assert_safe(execution_ctx)

        if not getattr(intent, "is_valid", True):
            engine_logger.warning(
                f"INVALID INTENT | "
                f"symbol={intent.symbol} "
                f"reason={intent.validation_reason} "
                f"entry={intent.entry} "
                f"stop={intent.stop} "
                f"target={intent.target} "
                f"rr={intent.rr}"
            )
            return None

        if PaperTradeStore.has_active(intent.symbol, execution_ctx.mode):
            engine_logger.warning(
                f"ACTIVE TRADE EXISTS | {intent.symbol} | skipping"
            )

            emit_event(
                "PAPER_BLOCKED_ACTIVE_TRADE",
                {
                    "symbol": intent.symbol,
                    "mode": execution_ctx.mode,
                },
            )

            return None

        if not ExecutionFreeze.allow_execution(execution_ctx):
            engine_logger.warning("PAPER EXECUTION BLOCKED")
            return None

        side = intent.side

        if side in ("LONG", "BUY"):
            position = "LONG"
        elif side in ("SHORT", "SELL"):
            position = "SHORT"
        else:
            raise ValueError(f"Unknown intent.side: {side}")

        latency_ms = random.randint(50, 200)
        time.sleep(latency_ms / 1000)

        slip_pct = random.uniform(0.0, 0.0005)

        if position == "LONG":
            fill_price = intent.entry * (1 + slip_pct)
        else:
            fill_price = intent.entry * (1 - slip_pct)

        fill_price = round(fill_price, 2)

        now_iso = datetime.now(timezone.utc).isoformat()

        fill = {
            "execution_id": execution_ctx.execution_id,
            "symbol": intent.symbol,
            "timeframe": intent.timeframe,
            "strategy": intent.strategy,
            "side": intent.side,
            "position": position,
            "signal": "BUY" if position == "LONG" else "SELL",
            "requested_entry": intent.entry,
            "entry": fill_price,              # 🔥 ADDED LINE
            "filled_entry": fill_price,
            "stop": intent.stop,
            "target": intent.target,
            "rr": intent.rr,
            "confidence": intent.confidence,
            "regime": intent.regime,
            "latency_ms": latency_ms,
            "slippage_pct": round(slip_pct * 100, 4),
            "mode": intent.mode,
            "filled_at": now_iso,
            "heat": getattr(intent, "heat", 0.0),
            "position_scale": getattr(intent, "position_scale", 1.0),
            "opened_at": now_iso,
            "max_hold_minutes": 5,
            "status": "OPEN",
            "closed_at": None,
            "exit_price": None,
            "pnl": None,
            "exit_reason": None,
        }

        engine_logger.info(
            f"PAPER FILL | {fill['symbol']} | {fill['position']} | "
            f"entry={fill['filled_entry']} | rr={fill['rr']}"
        )

        PaperTradeStore.add_persistent(
            mode=execution_ctx.mode,
            trade=fill
        )

        emit_event(
            "PAPER_TRADE_OPENED",
            {
                "execution_id": fill["execution_id"],
                "symbol": fill["symbol"],
                "position": fill["position"],
                "entry": fill["filled_entry"],
                "stop": fill["stop"],
                "target": fill["target"],
                "mode": fill["mode"],
            },
        )

        try:
            throttle = AlertThrottleStore()
            alert_router = AlertRouter(throttle=throttle)

            fill["severity"] = "EXECUTION"

            event = AlertEvent(fill)
            alert_router.emit(event)

        except Exception as e:
            engine_logger.error(f"TELEGRAM ALERT FAILED: {e}")

        return fill