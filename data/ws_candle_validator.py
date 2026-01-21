from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict
import math


@dataclass
class Candle:
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass
class ValidationResult:
    trusted: bool
    drift_score: float
    gap_count: int
    reason: str | None = None


class WSCandleValidator:
    """
    Compares WS candles vs replay (REST) candles.
    SHADOW-ONLY. NEVER mutates state.
    """

    MAX_PRICE_DRIFT = 0.002      # 0.2%
    MAX_GAPS = 1

    @staticmethod
    def validate(
        ws: List[Candle],
        replay: List[Candle],
    ) -> ValidationResult:

        if not ws or not replay:
            return ValidationResult(
                trusted=False,
                drift_score=1.0,
                gap_count=999,
                reason="empty_candle_buffer",
            )

        n = min(len(ws), len(replay))
        ws = ws[-n:]
        replay = replay[-n:]

        drift_acc = 0.0
        gaps = 0

        for i in range(n):
            w = ws[i]
            r = replay[i]

            if w.ts != r.ts:
                gaps += 1
                continue

            if r.close == 0:
                continue

            drift = abs(w.close - r.close) / r.close
            drift_acc += drift

        drift_score = drift_acc / max(n, 1)

        if gaps > WSCandleValidator.MAX_GAPS:
            return ValidationResult(
                trusted=False,
                drift_score=drift_score,
                gap_count=gaps,
                reason="timestamp_gaps",
            )

        if drift_score > WSCandleValidator.MAX_PRICE_DRIFT:
            return ValidationResult(
                trusted=False,
                drift_score=drift_score,
                gap_count=gaps,
                reason="price_drift",
            )

        return ValidationResult(
            trusted=True,
            drift_score=drift_score,
            gap_count=gaps,
        )
