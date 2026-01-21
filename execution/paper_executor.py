# execution/paper_executor.py

import random
import time
from datetime import datetime
from execution.execution_freeze import ExecutionFreeze, ExecutionContext


class PaperExecutor:
    """
    PHASE-103 — MICRO LIVE PAPER EXECUTION

    ✔ Uses LIVE signals
    ✔ Applies latency + slippage
    ✔ Records fills
    ✘ NO exchange calls
    ✘ NO real money
    """

    @staticmethod
    def execute(*, intent, execution_ctx: ExecutionContext):
        # --------------------------------------------------
        # 🔒 FINAL SAFETY CHECK
        # --------------------------------------------------
        ExecutionFreeze.assert_safe(execution_ctx)

        if not ExecutionFreeze.allow_execution(execution_ctx):
            print("⛔ PAPER EXECUTION BLOCKED")
            return None

        # --------------------------------------------------
        # ⏱️ SIMULATED LATENCY (50–200ms)
        # --------------------------------------------------
        latency_ms = random.randint(50, 200)
        time.sleep(latency_ms / 1000)

        # --------------------------------------------------
        # 📉 SIMULATED SLIPPAGE (0–0.05%)
        # --------------------------------------------------
        slip_pct = random.uniform(0.0, 0.0005)

        if intent.position == "LONG":
            fill_price = intent.entry * (1 + slip_pct)
        else:
            fill_price = intent.entry * (1 - slip_pct)

        fill_price = round(fill_price, 2)

        # --------------------------------------------------
        # 🧾 PAPER FILL RECORD
        # --------------------------------------------------
        fill = {
            "execution_id": execution_ctx.execution_id,
            "symbol": intent.symbol,
            "timeframe": intent.timeframe,
            "strategy": intent.strategy,
            "signal": intent.signal,
            "position": intent.position,
            "requested_entry": intent.entry,
            "filled_entry": fill_price,
            "stop": intent.stop,
            "target": intent.target,
            "rr": intent.rr,
            "confidence": intent.confidence,
            "regime": intent.regime,
            "latency_ms": latency_ms,
            "slippage_pct": round(slip_pct * 100, 4),
            "mode": intent.mode,
            "filled_at": datetime.utcnow().isoformat(),
        }

        print(
            "🧪 PAPER FILL\n"
            f"symbol      : {fill['symbol']}\n"
            f"position    : {fill['position']}\n"
            f"entry_req   : {fill['requested_entry']}\n"
            f"entry_fill  : {fill['filled_entry']}\n"
            f"slippage %  : {fill['slippage_pct']}\n"
            f"latency ms  : {fill['latency_ms']}\n"
        )

        return fill
