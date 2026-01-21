# execution/trust_projection_engine.py

from collections import defaultdict
from dataclasses import dataclass
from typing import List
import math
from datetime import datetime, timedelta

from execution.trust_store import TrustStore


# -----------------------------
# SAFETY CONSTANTS (LEGACY)
# -----------------------------
MIN_TRUST = 0.15
MAX_TRUST = 0.95
MAX_DELTA_PER_RUN = 0.10   # hard cap per projection run


# -----------------------------
# PHASE-61 / 62 CONSTANTS
# -----------------------------
TRUST_MIN = 0.0
TRUST_MAX = 1.0
BASE_TRUST = 0.5

ALPHA = 0.10   # expectancy reward
BETA = 0.15    # expectancy penalty
EXPECTANCY_SCALE = 1000.0

# -----------------------------
# PHASE-62 — DECAY CONSTANTS
# -----------------------------
INACTIVITY_DAYS = 7              # grace period
TRUST_DECAY_PER_DAY = 0.01       # decay after inactivity
TRUST_FLOOR = 0.10               # absolute minimum trust


@dataclass
class TrustDelta:
    strategy: str
    regime: str
    current: float
    projected: float
    delta: float
    samples: int


class TrustProjectionEngine:
    """
    Trust projection engine.

    - Legacy path: READ-ONLY shadow outcome projections
    - Phase-61: expectancy-driven trust updates
    - Phase-62: inactivity-based trust decay
    - Phase-73: global aging before projection
    """

    def __init__(self, trust_store):
        self.trust_store = trust_store

    # --------------------------------------------------
    # LEGACY — SHADOW OUTCOME PROJECTION (READ-ONLY)
    # --------------------------------------------------
    def project_shadow(self, shadow_outcomes: List[dict]) -> List[TrustDelta]:
        buckets = defaultdict(list)

        for o in shadow_outcomes:
            key = (o["strategy"], o["regime"])
            buckets[key].append(o)

        projections: List[TrustDelta] = []

        for (strategy, regime), trades in buckets.items():
            current = self.trust_store.get_trust(strategy, regime)
            if current is None:
                continue

            win_rate = self._win_rate(trades)
            delta = self._delta_from_win_rate(win_rate, len(trades))
            projected = self._clamp(current + delta)

            projections.append(
                TrustDelta(
                    strategy=strategy,
                    regime=regime,
                    current=round(current, 3),
                    projected=round(projected, 3),
                    delta=round(projected - current, 3),
                    samples=len(trades),
                )
            )

        return projections

    # --------------------------------------------------
    # PHASE-62 — TRUST DECAY (LEGACY)
    # --------------------------------------------------
    @staticmethod
    def apply_decay(entry: dict) -> float:
        """
        Applies inactivity-based decay to a trust entry.
        """
        last_updated = datetime.fromisoformat(entry["updated_at"])
        now = datetime.utcnow()

        days_passed = (now - last_updated).days

        if days_passed <= INACTIVITY_DAYS:
            return entry["trust"]

        decay_days = days_passed - INACTIVITY_DAYS
        decayed = entry["trust"] - (decay_days * TRUST_DECAY_PER_DAY)

        return round(max(TRUST_FLOOR, decayed), 3)

    # --------------------------------------------------
    # PHASE-61/62/73 — EXPECTANCY-DRIVEN TRUST UPDATE
    # --------------------------------------------------
    @staticmethod
    def project(expectancy_data: dict, mode=None):
        """
        expectancy_data: output of expectancy engine
        key format: STRATEGY::REGIME
        """

        store = TrustStore.load(mode=mode)

        # --------------------------------------------------
        # PHASE-73 — AGE STRATEGIES BEFORE PROJECTION
        # --------------------------------------------------
        store.age_strategies(days=1)

        for key, stats in expectancy_data.items():
            strategy, regime = key.split("::")
            expectancy = stats.get("expectancy", 0.0)
            trades = stats.get("trades", 0)

            # -----------------------------
            # Load existing entry
            # -----------------------------
            entry = store.get_entry(strategy, regime)

            if entry:
                decayed_trust = TrustProjectionEngine.apply_decay(entry)
                current = decayed_trust
            else:
                decayed_trust = None
                current = BASE_TRUST

            # -----------------------------
            # Expectancy projection
            # -----------------------------
            norm = math.tanh(expectancy / EXPECTANCY_SCALE)

            if expectancy > 0:
                projected_trust = current + ALPHA * norm
            else:
                projected_trust = current - BETA * abs(norm)

            projected_trust = max(
                TRUST_MIN,
                min(TRUST_MAX, round(projected_trust, 3))
            )

            # -----------------------------
            # Apply decay floor protection
            # -----------------------------
            if decayed_trust is not None:
                new_trust = max(decayed_trust, projected_trust)
            else:
                new_trust = projected_trust

            # -----------------------------
            # Persist
            # -----------------------------
            store.update_trust(
                strategy=strategy,
                regime=regime,
                trust=new_trust,
                expectancy=expectancy,
                trades=trades,
            )

        store.save(mode=mode)

    # --------------------------------------------------
    # INTERNALS (LEGACY)
    # --------------------------------------------------
    def _win_rate(self, trades: List[dict]) -> float:
        wins = sum(1 for t in trades if t.get("state") == "EXIT_WIN")
        return wins / max(len(trades), 1)

    def _delta_from_win_rate(self, win_rate: float, samples: int) -> float:
        if samples < 3:
            return 0.0

        if win_rate >= 0.65:
            delta = +0.04
        elif win_rate >= 0.55:
            delta = +0.02
        elif win_rate >= 0.45:
            delta = 0.0
        elif win_rate >= 0.35:
            delta = -0.02
        else:
            delta = -0.05

        return max(min(delta, MAX_DELTA_PER_RUN), -MAX_DELTA_PER_RUN)

    def _clamp(self, value: float) -> float:
        return max(MIN_TRUST, min(MAX_TRUST, value))
