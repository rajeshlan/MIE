from datetime import datetime
from performance.ledger_schema import PerformanceRecord


def build_performance_record(closed_trade: dict, *, decision: dict) -> PerformanceRecord:
    entry = closed_trade["entry"]
    exit_price = closed_trade["exit_price"]

    direction = "LONG" if closed_trade["target"] > entry else "SHORT"

    rr_planned = closed_trade.get("rr")
    pnl = closed_trade.get("pnl", 0.0)

    if pnl > 0:
        rr_realized = rr_planned
        outcome = "WIN"
    elif pnl < 0:
        rr_realized = -1
        outcome = "LOSS"
    else:
        rr_realized = 0
        outcome = "TIMEOUT"

    return PerformanceRecord(
        timestamp=datetime.utcnow().isoformat(),

        symbol=closed_trade["symbol"],
        timeframe=closed_trade["timeframe"],

        strategy=closed_trade["strategy"],
        regime=closed_trade["regime"],

        direction=direction,
        entry=entry,
        stop=closed_trade["stop"],
        target=closed_trade["target"],
        exit_price=exit_price,

        rr_planned=rr_planned,
        rr_realized=rr_realized,

        pnl=pnl,
        outcome=outcome,

        confidence=decision.get("confidence"),
        trust_score=decision.get("trust_score"),

        mode=decision.get("mode"),
    )
