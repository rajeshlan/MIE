from execution.regime_blacklist import RegimeBlacklist

# --------------------------------------------------
# PHASE-94 — COOLDOWN PROMOTION STEPS
# --------------------------------------------------
PROMOTION_STEPS = [0.25, 0.5, 0.75, 1.0]

# --------------------------------------------------
# REGIME CAPITAL CAPS
# --------------------------------------------------
REGIME_CAPS = {
    "TRENDING": 1.0,
    "RANGING": 0.30,
    "DEAD": 0.0,
    "UNKNOWN": 0.15,
}

# --------------------------------------------------
# PHASE-101 — ABSOLUTE LIVE MICRO RISK (0.25%)
# --------------------------------------------------
MAX_LIVE_RISK_PCT = 0.0025


def regime_cap(regime: str) -> float:
    if not regime:
        return REGIME_CAPS["UNKNOWN"]
    return REGIME_CAPS.get(regime.upper(), REGIME_CAPS["UNKNOWN"])


# --------------------------------------------------
# TRUST → CAPITAL MULTIPLIER
# --------------------------------------------------
def trust_multiplier(value: float) -> float:
    if value < 0.3:
        return 0.0
    if value < 0.45:
        return 0.25
    if value < 0.6:
        return 0.5
    if value < 0.75:
        return 0.75
    return 1.0


# --------------------------------------------------
# PROBATION / BLACKLIST → CAPITAL MULTIPLIER
# --------------------------------------------------
def probation_multiplier(strategy: str, regime: str, trust_store) -> float:
    key = f"{strategy}::{regime}"
    level = trust_store.blacklist_levels.get(key, 0)

    if level >= 3:
        return 0.0
    if level == 2:
        return 0.25
    if key in trust_store.probation:
        return 0.5
    if level == 1:
        return 0.75

    return 1.0


# --------------------------------------------------
# GLOBAL ALLOCATION THROTTLE (RECOVERY / COOLDOWN)
# --------------------------------------------------
def allocation_multiplier(trust_store) -> float:
    if trust_store.in_recovery:
        return 0.0
    if trust_store.in_cooldown:
        return 0.5
    return 1.0


class CapitalAllocator:
    def __init__(self, trust_store):
        self.trust_store = trust_store
        self.blacklist = RegimeBlacklist()

    def allocate(self, decisions: list[dict]) -> list[dict]:
        allocations: list[dict] = []
        total_alloc = 0.0

        global_mult = allocation_multiplier(self.trust_store)

        for d in decisions:
            strategy = d.get("strategy")
            regime = d.get("regime")
            mode = d.get("mode", "REPLAY")

            # ==================================================
            # ABSOLUTE BLOCKS
            # ==================================================
            if self.trust_store.is_blacklisted(strategy, regime):
                continue

            if self.blacklist.is_blacklisted(strategy, regime):
                continue

            # ==================================================
            # TRUST (HISTORY-AWARE ONLY)
            # ==================================================
            trust = self.trust_store.get_trust(strategy, regime)
            if trust is None:
                trust = 0.3  # conservative default

            tm = trust_multiplier(trust)
            if tm == 0.0:
                continue

            # ==================================================
            # BASE ALLOCATION (PURE TRUST-BASED)
            # ==================================================
            base_capital = 0.02
            allocation = base_capital * trust
            allocation *= tm
            allocation *= global_mult

            # ==================================================
            # PROBATION / BLACKLIST SCALING
            # ==================================================
            allocation *= probation_multiplier(
                strategy, regime, self.trust_store
            )

            # ==================================================
            # COOLDOWN PROMOTION RAMP
            # ==================================================
            if self.trust_store.in_cooldown:
                step = self.trust_store.cooldown_scans_left
                idx = min(step, len(PROMOTION_STEPS) - 1)
                allocation *= PROMOTION_STEPS[idx]

            # ==================================================
            # REGIME CAP (SOFT)
            # ==================================================
            allocation = min(allocation, regime_cap(regime))

            # ==================================================
            # 🔒 PHASE-101 — LIVE MICRO CLAMP (FINAL)
            # ==================================================
            if mode == "LIVE":
                allocation = min(allocation, MAX_LIVE_RISK_PCT)

            allocation = round(allocation, 6)

            allocations.append({
                **d,
                "allocation": allocation,
            })

            total_alloc += allocation

        # --------------------------------------------------
        # NORMALIZE IF OVER-ALLOCATED (DEFENSIVE)
        # --------------------------------------------------
        if total_alloc > 1.0:
            scale = 1.0 / total_alloc
            for a in allocations:
                a["allocation"] = round(a["allocation"] * scale, 6)

        return allocations

    # --------------------------------------------------
    # ALLOCATION CHECK HELPER
    # --------------------------------------------------
    def can_allocate(self, decision: dict) -> bool:
        return decision.get("allocated_capital", 0) > 0
