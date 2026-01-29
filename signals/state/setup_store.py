import json
import time
from pathlib import Path
from typing import Dict

SETUP_STORE_PATH = Path("storage/setup_store.json")
SETUP_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------
# CONFIG
# --------------------------------------------------
SETUP_TTL_SECONDS = 60 * 15  # 15 minutes memory


class SetupStore:
    """
    Phase-120 — Evolution-aware setup memory

    Prevents duplicate signal spam while allowing
    materially improved setups through.
    """

    def __init__(self):
        self.store: Dict[str, dict] = {}
        self._load()

    # --------------------------------------------------
    # INTERNALS
    # --------------------------------------------------
    def _load(self):
        if SETUP_STORE_PATH.exists():
            try:
                self.store = json.loads(SETUP_STORE_PATH.read_text())
            except Exception:
                self.store = {}
        else:
            self.store = {}

    def _save(self):
        SETUP_STORE_PATH.write_text(json.dumps(self.store, indent=2))

    def _key(self, decision: dict) -> str:
        """
        Unique identity of a setup (what market + strategy).
        """
        return (
            f"{decision['symbol']}|"
            f"{decision['timeframe']}|"
            f"{decision['strategy']}|"
            f"{decision['regime']}|"
            f"{decision['signal']}"
        )

    # --------------------------------------------------
    # ✅ FINAL, SAFE SIGNATURE (PHASE-120)
    # --------------------------------------------------
    def _signature(self, decision):
        entry = decision.get("entry")
        side = decision.get("side")

        return {
            "symbol": decision.get("symbol"),
            "side": side if side in ("LONG", "SHORT") else None,
            "entry": round(entry, 2) if isinstance(entry, (int, float)) else None,
        }

    # --------------------------------------------------
    # PUBLIC API
    # --------------------------------------------------
    def seen_recently(self, decision: dict) -> bool:
        key = self._key(decision)
        entry = self.store.get(key)

        if not entry:
            return False

        age = time.time() - entry["timestamp"]
        if age > SETUP_TTL_SECONDS:
            return False

        # ------------------------------------------
        # PHASE-120 — EVOLUTION CHECK
        # ------------------------------------------
        old_sig = entry.get("signature", {})
        new_sig = self._signature(decision)

        if old_sig != new_sig:
            print(
                f"🔁 SETUP EVOLVED — allowing again | "
                f"{decision.get('symbol')} {decision.get('signal')}"
            )
            return False

        return True

    def record(self, decision: dict):
        key = self._key(decision)

        self.store[key] = {
            "timestamp": time.time(),
            "symbol": decision["symbol"],
            "strategy": decision["strategy"],
            "regime": decision["regime"],
            "signal": decision["signal"],
            "signature": self._signature(decision),
        }

        self._save()

    def cleanup(self):
        now = time.time()
        self.store = {
            k: v for k, v in self.store.items()
            if now - v["timestamp"] < SETUP_TTL_SECONDS
        }
        self._save()
