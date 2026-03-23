# attribution/trust_store.py

import json
from pathlib import Path

# ==================================================
# PHASE-73 — TRUST AGING CONSTANTS (TIME-BASED)
# ==================================================
TRUST_DECAY_PER_DAY = 0.01
MAX_DECAY = 0.30

# ==================================================
# PHASE-76 — ADAPTIVE TRUST DECAY (SCAN-BASED)
# ==================================================
TRUST_DECAY_PER_SCAN = 0.002
TRUST_MIN_FLOOR = 0.15
TRUST_RECOVERY_FREEZE = True

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


def _trust_path(mode: str):
    suffix = "live" if mode.startswith("LIVE") else "replay"
    return DATA_DIR / f"trust_store_{suffix}.json"


class StrategyRegimeTrustStore:
    def __init__(self):
        # --------------------------------------------------
        # TRUST DATA
        # --------------------------------------------------
        self.store: dict = {}

        # --------------------------------------------------
        # PHASE-69 — RECOVERY / COOLDOWN STATE
        # --------------------------------------------------
        self.in_recovery = False
        self.in_cooldown = False
        self.cooldown_scans_left = 0
        self.shadow_stats = {"consecutive_wins": 0}

        # --------------------------------------------------
        # PHASE-91 — RECOVERY CONFIDENCE STATE
        # --------------------------------------------------
        self.recovery_scans = 0
        self.recovery_score = 0.0

        # --------------------------------------------------
        # PHASE-78 — BLACKLIST / PROBATION
        # --------------------------------------------------
        self.blacklisted = set()
        self.blacklist_levels = {}
        self.probation = {}

        # --------------------------------------------------
        # PHASE-87 — STRATEGY COOLOFF
        # --------------------------------------------------
        self.cooloffs = {}

    # ==================================================
    # LOAD / SAVE
    # ==================================================
    @classmethod
    def load(cls, mode: str):
        path = _trust_path(mode)
        inst = cls()

        if path.exists():
            with open(path, "r") as f:
                data = json.load(f)

            inst.store = data.get("store", {})
            inst.shadow_stats = data.get("shadow_stats", {"consecutive_wins": 0})
            inst.in_recovery = data.get("in_recovery", False)
            inst.in_cooldown = data.get("in_cooldown", False)
            inst.cooldown_scans_left = data.get("cooldown_scans_left", 0)

            inst.recovery_scans = data.get("recovery_scans", 0)
            inst.recovery_score = data.get("recovery_score", 0.0)

            inst.blacklist_levels = data.get("blacklist_levels", {})
            inst.probation = data.get("probation", {})
            inst.cooloffs = data.get("cooloffs", {})

        return inst

    def save(self, mode: str | None = None):
        if mode is None:
            mode = "REPLAY"

        path = _trust_path(mode)

        payload = {
            "store": self.store,
            "shadow_stats": self.shadow_stats,
            "in_recovery": self.in_recovery,
            "in_cooldown": self.in_cooldown,
            "cooldown_scans_left": self.cooldown_scans_left,
            "recovery_scans": self.recovery_scans,
            "recovery_score": self.recovery_score,
            "blacklist_levels": self.blacklist_levels,
            "probation": self.probation,
            "cooloffs": self.cooloffs,
        }

        with open(path, "w") as f:
            json.dump(payload, f, indent=2)

    # ==================================================
    # INTERNALS
    # ==================================================
    def _key(self, strategy, regime):
        return f"{strategy}::{regime}"

    def ensure_recovery_fields(self):
        if not hasattr(self, "in_recovery"):
            self.in_recovery = False
        if not hasattr(self, "in_cooldown"):
            self.in_cooldown = False
        if not hasattr(self, "cooldown_scans_left"):
            self.cooldown_scans_left = 0
        if not hasattr(self, "shadow_stats") or self.shadow_stats is None:
            self.shadow_stats = {"consecutive_wins": 0}
        if not hasattr(self, "recovery_scans"):
            self.recovery_scans = 0
        if not hasattr(self, "recovery_score"):
            self.recovery_score = 0.0
        if not hasattr(self, "blacklist_levels"):
            self.blacklist_levels = {}
        if not hasattr(self, "probation"):
            self.probation = {}
        if not hasattr(self, "cooloffs"):
            self.cooloffs = {}

    # ==================================================
    # PHASE-91 — RECOVERY CONFIDENCE TRACKING
    # ==================================================
    def update_recovery_score(self, signal_quality: float):
        self.ensure_recovery_fields()
        self.recovery_scans += 1
        self.recovery_score = (
            (self.recovery_score * (self.recovery_scans - 1)) + signal_quality
        ) / self.recovery_scans

    def get_recovery_confidence(self):
        self.ensure_recovery_fields()
        if self.recovery_scans < 5:
            return 0.0
        return round(self.recovery_score, 3)

    # ==================================================
    # PHASE-69 — RECOVERY / COOLDOWN
    # ==================================================
    def enter_recovery(self):
        self.ensure_recovery_fields()
        if not self.in_recovery:
            self.in_recovery = True
            self.in_cooldown = False
            self.recovery_scans = 0
            self.recovery_score = 0.0
            self.shadow_stats = {"consecutive_wins": 0}
            print("🟡 TRUST STORE ENTERED RECOVERY MODE")

    def exit_recovery_into_cooldown(self, scans=5):
        self.ensure_recovery_fields()
        self.in_recovery = False
        self.in_cooldown = True
        self.cooldown_scans_left = scans
        print("🟢 RECOVERY EXIT → COOLDOWN MODE")

    def tick_cooldown(self):
        self.ensure_recovery_fields()
        if self.in_cooldown:
            self.cooldown_scans_left -= 1
            if self.cooldown_scans_left <= 0:
                self.in_cooldown = False
                self.cooldown_scans_left = 0
                print("🟢 COOLDOWN COMPLETE — NORMAL MODE")

    # ==================================================
    # PHASE-79/84 — PROBATION DECAY
    # ==================================================
    def decay_probation(self):
        for key in list(self.probation.keys()):
            self.probation[key] -= 1
            if self.probation[key] <= 0:
                del self.probation[key]
                print(f"🟢 PROBATION CLEARED → {key}")

    # ==================================================
    # PHASE-78/84 — BLACKLIST ESCALATION
    # ==================================================
    def escalate_blacklist(self, strategy, regime):
        key = self._key(strategy, regime)
        lvl = self.blacklist_levels.get(key, 0) + 1
        self.blacklist_levels[key] = lvl

        if lvl == 1:
            self.probation[key] = 5
            print(f"🟡 PROBATION → {key}")
        elif lvl == 2:
            print(f"🟠 SOFT BLACKLIST → {key}")
        else:
            print(f"🔴 HARD BLACKLIST → {key}")

    def get_blacklist_level(self, strategy, regime):
        return self.blacklist_levels.get(self._key(strategy, regime), 0)

    def is_blacklisted(self, strategy, regime):
        return self.get_blacklist_level(strategy, regime) >= 3

    # ==================================================
    # PHASE-69.5 — REVIVAL
    # ==================================================
    def can_revive(self, *, min_shadow_wins: int = 3):
        self.ensure_recovery_fields()
        if self.in_recovery or self.in_cooldown:
            return False
        return self.shadow_stats.get("consecutive_wins", 0) >= min_shadow_wins

    def revive(self):
        self.ensure_recovery_fields()
        self.shadow_stats = {"consecutive_wins": 0}
        print("🟢 STRATEGY REVIVED — TRUST STORE RESET")

    # ==================================================
    # PHASE-87 — STRATEGY COOLOFF
    # ==================================================
    def enter_cooloff(self, key, scans=5):
        self.cooloffs[key] = scans
        print(f"⏳ COOLOFF → {key}")

    def tick_cooloffs(self):
        expired = []

        for k in list(self.cooloffs.keys()):
            self.cooloffs[k] -= 1
            if self.cooloffs[k] <= 0:
                expired.append(k)

        for k in expired:
            del self.cooloffs[k]
            print(f"🟢 COOLOFF CLEARED → {k}")

    # ==================================================
    # PHASE-76 — ADAPTIVE TRUST DECAY
    # ==================================================
    def apply_trust_decay(self):
        self.ensure_recovery_fields()

        if self.in_recovery and TRUST_RECOVERY_FREEZE:
            return

        for _, regimes in self.store.items():
            for _, data in regimes.items():
                trust = data.get("trust")
                if trust is None:
                    continue

                new_trust = max(TRUST_MIN_FLOOR, trust - TRUST_DECAY_PER_SCAN)
                if new_trust != trust:
                    data["trust"] = round(new_trust, 4)

    # ==================================================
    # PHASE-97 — LIVE READINESS CHECK
    # ==================================================
    def is_live_ready(self) -> bool:
        if self.in_recovery:
            return False
        if self.in_cooldown:
            return False
        confidence = self.get_recovery_confidence()
        if confidence < 0.90:
            return False
        return True

    # ==================================================
    # TRUST MUTATION (REQUIRED BY TRUST_UPDATER)
    # ==================================================
    def update_trust(
        self,
        strategy: str,
        regime: str,
        trust: float,
        expectancy=None,
        trades=None,
        *,
        mode: str | None = None,
    ):
        """Update trust for strategy+regime. Creates entry if missing."""
        self.store.setdefault(strategy, {})
        entry = self.store[strategy].get(regime, {"samples": 0, "wins": 0, "trust": 0.5})
        entry["trust"] = round(trust, 4)
        if trades is not None:
            entry["samples"] = trades
        if expectancy is not None:
            entry["expectancy"] = expectancy
        self.store[strategy][regime] = entry
        if mode:
            self.save(mode)

    def record_outcome(self, strategy: str, regime: str, pnl: float, *, mode: str = "REPLAY"):
        """Record a closed trade outcome and update trust (for paper/live)."""
        self.store.setdefault(strategy, {})
        entry = self.store[strategy].get(
            regime, {"samples": 0, "wins": 0, "trust": 0.5}
        )
        entry["samples"] = entry.get("samples", 0) + 1
        if pnl > 0:
            entry["wins"] = entry.get("wins", 0) + 1
        # Simple trust: win rate with smoothing
        w, s = entry.get("wins", 0), entry.get("samples", 0)
        entry["trust"] = round(0.5 + 0.5 * (w / s) if s else 0.5, 4)
        self.store[strategy][regime] = entry
        self.save(mode)

    # ==================================================
    # TRUST ACCESSOR (REQUIRED BY EXECUTION)
    # ==================================================
    def get_trust(self, strategy: str, regime: str) -> float | None:
        """
        Returns trust score for strategy + regime.
        Used by CapitalAllocator, SignalEngine, RiskEngine.
        """
        entry = self.store.get(strategy, {}).get(regime)
        if not entry:
            return None
        return entry.get("trust")

    # ==================================================
    # PHASE-155 — READ-ONLY SNAPSHOT FOR SHADOW LEARNING
    # ==================================================
    def snapshot(self) -> dict:
        """
        Returns a deep, read-only snapshot of trust data.
        Used by shadow learning ONLY.
        """
        import copy
        return copy.deepcopy(self.store)
