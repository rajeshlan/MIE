class SignalMemory:
    """
    Phase-13/14 Signal Memory (Cooldown + Improvement Based)

    Tracks:
    - last approved confidence
    - age (bars since last approval)
    - flat retry count
    """

    # 🔥 PHASE-13 STEP-2 — controls flat retries before forcing improvement
    MAX_FLAT_RETRIES = 2
    IMPROVEMENT_DELTA = 0.03

    def __init__(self, cooldown_bars: int = 3):
        self.cooldown_bars = cooldown_bars
        self.memory = {}

    # --------------------------------------------------
    # ⏳ REGIME-AWARE MEMORY DECAY (PHASE-14)
    # --------------------------------------------------
    def decay(self, regime=None):
        """
        Age memory entries.
        Regime-aware:
        - TRENDING  → faster decay (age += 2)
        - RANGING   → slower decay (age += 0.5)
        - UNKNOWN   → normal decay (age += 1)
        """
        for key in list(self.memory.keys()):
            if regime == "TRENDING":
                self.memory[key]["age"] += 2
            elif regime == "RANGING":
                self.memory[key]["age"] += 0.5
            else:
                self.memory[key]["age"] += 1

    # --------------------------------------------------
    # 🔒 REGIME-AWARE COOLDOWN CHECK (PHASE-14 STEP-2)
    # --------------------------------------------------
    def is_cooldown_active(self, key, regime=None):
        data = self.memory.get(key)
        if not data:
            return False

        if regime == "TRENDING":
            effective_cooldown = max(1, self.cooldown_bars - 1)
        elif regime == "RANGING":
            effective_cooldown = self.cooldown_bars + 2
        else:
            effective_cooldown = self.cooldown_bars

        return data["age"] < effective_cooldown

    # --------------------------------------------------
    # 📈 CONFIDENCE IMPROVEMENT CHECK
    # --------------------------------------------------
    def is_improving(self, key, confidence):
        data = self.memory.get(key)
        if not data:
            return True

        return confidence > (data["confidence"] + self.IMPROVEMENT_DELTA)

    # --------------------------------------------------
    # 🚫 BLOCK LOGIC (FLAT-RETRY AWARE)
    # --------------------------------------------------
    def is_blocked(self, key, confidence):
        data = self.memory.get(key)

        if not data:
            return False

        # allow limited flat retries
        if data["count"] <= self.MAX_FLAT_RETRIES:
            return False

        # after retries → require improvement
        return not self.is_improving(key, confidence)

    # --------------------------------------------------
    # ✅ UPDATE MEMORY (POST-APPROVAL ONLY)
    # --------------------------------------------------
    def update(self, key, confidence):
        if key in self.memory:
            self.memory[key]["count"] += 1
            self.memory[key]["confidence"] = confidence
            self.memory[key]["age"] = 0
        else:
            self.memory[key] = {
                "age": 0,
                "confidence": confidence,
                "count": 1
            }
