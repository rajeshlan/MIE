# execution/trust_store.py

import json
from pathlib import Path
from datetime import datetime

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


def _trust_path(mode: str):
    suffix = "live" if mode.startswith("LIVE") else "replay"
    return DATA_DIR / f"trust_store_{suffix}.json"


class TrustStore:
    def __init__(self):
        self.store = {}

        # --------------------------------------------------
        # PHASE-69 — RECOVERY / COOLDOWN STATE
        # --------------------------------------------------
        self.in_recovery = False
        self.in_cooldown = False
        self.cooldown_scans_left = 0

        # --------------------------------------------------
        # SHADOW RECOVERY STATS
        # --------------------------------------------------
        self.shadow_stats = {
            "consecutive_wins": 0
        }

        # --------------------------------------------------
        # PHASE-96 — BLACKLIST STATE (DECAYABLE)
        # --------------------------------------------------
        self.blacklist_levels = {}  # key -> level (int)

        # --------------------------------------------------
        # PHASE-91+ — RECOVERY CONFIDENCE STATE
        # --------------------------------------------------
        self.recovery_scans = 0
        self.recovery_score = 0.0

    # ==================================================
    # LOAD / SAVE
    # ==================================================
    @classmethod
    def load(cls, mode: str):
        inst = cls()
        path = _trust_path(mode)

        if path.exists():
            with open(path, "r") as f:
                raw = json.load(f)

            inst.store = raw.get("strategies", {})
            inst.in_recovery = raw.get("in_recovery", False)
            inst.in_cooldown = raw.get("in_cooldown", False)
            inst.cooldown_scans_left = raw.get("cooldown_scans_left", 0)
            inst.shadow_stats = raw.get(
                "shadow_stats", {"consecutive_wins": 0}
            )
            inst.blacklist_levels = raw.get("blacklist_levels", {})
            inst.recovery_scans = raw.get("recovery_scans", 0)
            inst.recovery_score = raw.get("recovery_score", 0.0)

        return inst

    def save(self, mode="REPLAY"):
        path = _trust_path(mode)
        with open(path, "w") as f:
            json.dump(
                {
                    "strategies": self.store,
                    "in_recovery": self.in_recovery,
                    "in_cooldown": self.in_cooldown,
                    "cooldown_scans_left": self.cooldown_scans_left,
                    "shadow_stats": self.shadow_stats,
                    "blacklist_levels": self.blacklist_levels,
                    "recovery_scans": self.recovery_scans,
                    "recovery_score": self.recovery_score,
                },
                f,
                indent=2,
            )

    # ==================================================
    # TRUST ACCESS
    # ==================================================
    def snapshot(self):
        return {
            "strategies": self.store,
            "in_recovery": self.in_recovery,
            "in_cooldown": self.in_cooldown,
            "cooldown_scans_left": self.cooldown_scans_left,
            "shadow_stats": self.shadow_stats,
            "blacklist_levels": self.blacklist_levels,
            "recovery_scans": self.recovery_scans,
            "recovery_score": self.recovery_score,
        }

    def get_trust(self, strategy, regime):
        return self.store.get(strategy, {}).get(regime, {}).get("trust")

    def update_trust(self, strategy, regime, trust, expectancy=None, trades=None):
        self.store.setdefault(strategy, {})
        self.store[strategy][regime] = {
            "trust": round(trust, 4),
            "expectancy": expectancy,
            "trades": trades,
            "updated_at": datetime.utcnow().isoformat(),
        }

    # ==================================================
    # RECOVERY CONFIDENCE
    # ==================================================
    def update_recovery_score(self, signal_quality: float):
        self.recovery_scans += 1
        self.recovery_score = (
            (self.recovery_score * (self.recovery_scans - 1))
            + signal_quality
        ) / self.recovery_scans

    def get_recovery_confidence(self):
        if self.recovery_scans < 5:
            return 0.0
        return round(self.recovery_score, 3)

    # ==================================================
    # LIVE READINESS GATE (REQUIRED)
    # ==================================================
    def is_live_ready(self):
        return (
            not self.in_recovery
            and not self.in_cooldown
            and self.get_recovery_confidence() >= 0.9
        )

    # ==================================================
    # RECOVERY / COOLDOWN API
    # ==================================================
    def enter_recovery(self):
        if not self.in_recovery:
            print("🟡 TRUST STORE ENTERED RECOVERY MODE")
            self.in_recovery = True
            self.in_cooldown = False
            self.cooldown_scans_left = 0
            self.shadow_stats = {"consecutive_wins": 0}
            self.recovery_scans = 0
            self.recovery_score = 0.0

    def exit_recovery_into_cooldown(self, scans=5):
        print("🟢 RECOVERY EXIT → COOLDOWN MODE")
        self.in_recovery = False
        self.in_cooldown = True
        self.cooldown_scans_left = scans

    def tick_cooldown(self):
        if self.in_cooldown:
            self.cooldown_scans_left -= 1
            if self.cooldown_scans_left <= 0:
                self.in_cooldown = False
                self.cooldown_scans_left = 0
                print("🟢 COOLDOWN COMPLETE — NORMAL MODE")

    def advance_cooldown(self):
        if self.in_cooldown:
            self.cooldown_scans_left -= 1
            if self.cooldown_scans_left <= 0:
                self.in_cooldown = False
                self.cooldown_scans_left = 0

    # ==================================================
    # BLACKLIST DECAY
    # ==================================================
    def decay_blacklists(self):
        for key in list(self.blacklist_levels.keys()):
            self.blacklist_levels[key] -= 1
            if self.blacklist_levels[key] <= 0:
                del self.blacklist_levels[key]

    # ==================================================
    # SHADOW TRACKING
    # ==================================================
    def record_shadow_win(self):
        if self.in_recovery:
            self.shadow_stats["consecutive_wins"] += 1
            print(
                f"🟢 RECOVERY SHADOW WIN "
                f"#{self.shadow_stats['consecutive_wins']}"
            )

    def get_shadow_stats(self):
        return self.shadow_stats
