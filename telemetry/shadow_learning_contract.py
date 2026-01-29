# telemetry/shadow_learning_contract.py

from dataclasses import dataclass
from datetime import datetime


# ==================================================
# CONTRACT RESULT STRUCT
# ==================================================
@dataclass
class ShadowLearningContractResult:
    allowed: bool
    reason: str
    scope: str
    max_delta: float
    timestamp: str


# ==================================================
# SHADOW LEARNING CONTRACT
# ==================================================
class ShadowLearningContract:
    """
    PHASE-150
    Final hard gate before ANY shadow learning is allowed.

    SAFETY GUARANTEES:
    - Does NOT receive trust_store
    - Does NOT mutate trust
    - Does NOT perform learning
    - Uses metadata + booleans only
    """

    MIN_TRADES = 30
    MIN_WIN_RATE = 0.52

    def evaluate(
        self,
        *,
        closed_trades: int,
        win_rate: float | None,
        starvation: bool,
        execution_mode: str,
        trust_store_loaded: bool,
        capital_allocator_ready: bool,
    ) -> ShadowLearningContractResult:

        # ===============================
        # HARD BLOCKS
        # ===============================
        if execution_mode == "REPLAY":
            return self._deny("Replay mode — learning forbidden")

        if starvation:
            return self._deny("Market starvation")

        if not trust_store_loaded:
            return self._deny("Trust store unavailable")

        if not capital_allocator_ready:
            return self._deny("Capital allocator inactive")

        if closed_trades < self.MIN_TRADES:
            return self._deny(
                f"Insufficient trade history ({closed_trades}/{self.MIN_TRADES})"
            )

        if win_rate is None or win_rate < self.MIN_WIN_RATE:
            return self._deny(
                f"Win-rate below threshold ({win_rate})"
            )

        # ===============================
        # CONTRACT GRANTED
        # ===============================
        return ShadowLearningContractResult(
            allowed=True,
            reason="Shadow learning contract granted",
            scope="STRATEGY_REGIME",
            max_delta=0.02,  # 🔒 2% max trust adjustment
            timestamp=datetime.utcnow().isoformat(),
        )

    # ==================================================
    # INTERNAL HELPERS
    # ==================================================
    def _deny(self, reason: str) -> ShadowLearningContractResult:
        return ShadowLearningContractResult(
            allowed=False,
            reason=reason,
            scope="NONE",
            max_delta=0.0,
            timestamp=datetime.utcnow().isoformat(),
        )
