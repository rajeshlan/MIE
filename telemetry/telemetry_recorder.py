# telemetry/telemetry_recorder.py

import json
import tempfile
import os
from pathlib import Path
from threading import Lock
from datetime import datetime, timezone

# --------------------------------------------------
# 📐 TELEMETRY SCHEMA (STRICT)
# --------------------------------------------------
from telemetry.schema import REQUIRED_TELEMETRY_KEYS, SCHEMA_VERSION

TELEMETRY_FILE = Path("telemetry/engine_telemetry.json")
_LOCK = Lock()

def atomic_write_json(path: Path, data: dict):
    """
    Prevents file corruption during crashes by writing to a 
    temp file first, then swapping it into place.
    """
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
        except (json.JSONDecodeError, Exception):
            return {
                "strategies": {},
                "regimes": {},
                "confidence": [],
                "shadow": {},
            }

    @classmethod
    def record(cls, decision: dict):
        """
        Main entry point for recording engine decisions.
        🚀 INTEGRATED: PaperExecutor Plan Generation + High-Confidence Alerting
        """
        if not decision:
            return

        with _LOCK:
            data = cls._load_existing()

            # --------------------------------------------------
            # 🔍 NORMALIZE DECISION DATA
            # --------------------------------------------------
            strategy = decision.get("strategy")
            verdict = str(decision.get("verdict", "REJECT")).upper()
            regime = decision.get("regime")
            confidence = decision.get("confidence") or 0.0
            shadow_state = decision.get("shadow_state")

            # --------------------------------------------------
            # 📈 AGGREGATION LOGIC
            # --------------------------------------------------
            if strategy:
                strat_stats = data["strategies"].setdefault(
                    strategy, {"attempts": 0, "approved": 0}
                )
                strat_stats["attempts"] += 1
                if "APPROVE" in verdict:
                    strat_stats["approved"] += 1

            if regime:
                reg_name = regime.get("name") if isinstance(regime, dict) else str(regime)
                data["regimes"][reg_name] = data["regimes"].get(reg_name, 0) + 1

            if isinstance(confidence, (int, float)):
                data["confidence"].append(round(float(confidence), 4))
                data["confidence"] = data["confidence"][-200:]

            if shadow_state:
                data["shadow"][str(shadow_state)] = data["shadow"].get(str(shadow_state), 0) + 1

            # --------------------------------------------------
            # 🚀 CONSTRUCT FINAL PAYLOAD
            # --------------------------------------------------
            payload = {
                "schema_version": SCHEMA_VERSION,
                "engine_phase": int(decision.get("phase", 193)),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "strategies": data["strategies"],
                "regimes": data["regimes"],
                "confidence": data["confidence"],
                "shadow": data["shadow"],
            }

            # --------------------------------------------------
            # 💾 PERSISTENCE & 🔔 SMART EXECUTION ALERT
            # --------------------------------------------------
            try:
                _validate(payload)
                atomic_write_json(TELEMETRY_FILE, payload)
                print(f"[TELEMETRY] Recorded decision for {decision.get('symbol', 'Global')}")
                # Safety rule: telemetry is record-only and never triggers execution.

            except Exception as e:
                print(f"[TELEMETRY ERROR] Persistence failed: {e}")