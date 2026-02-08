# telemetry/telemetry_recorder.py

import json
from pathlib import Path
from threading import Lock
from datetime import datetime, timezone

# 🔐 ATOMIC WRITE SUPPORT
import tempfile
import os

# --------------------------------------------------
# 📐 TELEMETRY SCHEMA (STRICT)
# --------------------------------------------------
from telemetry.schema import REQUIRED_TELEMETRY_KEYS, SCHEMA_VERSION

TELEMETRY_FILE = Path("telemetry/engine_telemetry.json")
_LOCK = Lock()


def atomic_write_json(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        delete=False,
    ) as tmp:
        json.dump(data, tmp, indent=2)
        tmp.flush()
        os.fsync(tmp.fileno())
        temp_name = tmp.name

    os.replace(temp_name, path)


def _validate(payload: dict):
    """
    Enforces telemetry schema strictly.
    Engine must fail loudly if telemetry is malformed.
    """
    for key, expected_type in REQUIRED_TELEMETRY_KEYS.items():
        if key not in payload:
            raise RuntimeError(f"[TELEMETRY] Missing required key: {key}")

        if not isinstance(payload[key], expected_type):
            raise RuntimeError(
                f"[TELEMETRY] Invalid type for '{key}': "
                f"expected {expected_type}, got {type(payload[key])}"
            )


class TelemetryRecorder:
    @staticmethod
    def _load_existing() -> dict:
        """
        Load existing telemetry aggregates.
        Corruption or absence yields clean aggregates.
        """
        if not TELEMETRY_FILE.exists():
            return {
                "strategies": {},
                "regimes": {},
                "confidence": [],
                "shadow": {},
            }

        try:
            raw = json.loads(TELEMETRY_FILE.read_text())
            return {
                "strategies": raw.get("strategies", {}),
                "regimes": raw.get("regimes", {}),
                "confidence": raw.get("confidence", []),
                "shadow": raw.get("shadow", {}),
            }
        except Exception:
            return {
                "strategies": {},
                "regimes": {},
                "confidence": [],
                "shadow": {},
            }

    @classmethod
    def record(cls, decision: dict):
        """
        Record telemetry for a single decision.
        Must be dict-safe (Phase 193+).
        """
        with _LOCK:
            data = cls._load_existing()

            # --------------------------------------------------
            # NORMALIZE DECISION (DICT-SAFE)
            # --------------------------------------------------
            strategy = decision.get("strategy")
            verdict = decision.get("verdict")
            regime = decision.get("regime")
            confidence = decision.get("confidence")
            shadow_state = decision.get("shadow_state")

            # --------------------------------------------------
            # AGGREGATION (EXISTING LOGIC — INTACT)
            # --------------------------------------------------

            # --- strategies ---
            if strategy:
                strat = data["strategies"].setdefault(
                    strategy, {"attempts": 0, "approved": 0}
                )
                strat["attempts"] += 1
                if str(verdict).upper().endswith("APPROVE"):
                    strat["approved"] += 1

            # --- regimes ---
            if regime:
                data["regimes"][str(regime)] = data["regimes"].get(str(regime), 0) + 1

            # --- confidence ---
            if isinstance(confidence, (int, float)):
                data["confidence"].append(round(confidence, 4))
                data["confidence"] = data["confidence"][-200:]

            # --- shadow outcomes ---
            if shadow_state:
                data["shadow"][str(shadow_state)] = (
                    data["shadow"].get(str(shadow_state), 0) + 1
                )

            # --------------------------------------------------
            # FINAL PAYLOAD (AUTHORITATIVE)
            # --------------------------------------------------
            payload = {
                "schema_version": SCHEMA_VERSION,
                "engine_phase": decision.get("phase", 193),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "strategies": data["strategies"],
                "regimes": data["regimes"],
                "confidence": data["confidence"],
                "shadow": data["shadow"],
            }

            # --------------------------------------------------
            # STRICT VALIDATION + ATOMIC WRITE
            # --------------------------------------------------
            _validate(payload)
            atomic_write_json(TELEMETRY_FILE, payload)
