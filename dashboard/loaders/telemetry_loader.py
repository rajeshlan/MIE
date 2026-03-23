# dashboard/loaders/telemetry_loader.py

import json
from pathlib import Path
from datetime import datetime, timezone

TELEMETRY_FILE = Path("telemetry/engine_telemetry.json")

REQUIRED_SCHEMA_VERSION = "1.0"
MIN_ENGINE_PHASE = 193
MAX_STALE_SECONDS = 300  # 5 minutes (batch mode friendly)


def _parse_timestamp(ts: str):
    try:
        return datetime.fromisoformat(ts)
    except Exception:
        return None


def load_telemetry():
    """
    Strict telemetry loader.
    Returns:
        {
            ok: bool,
            status: GREEN | RED,
            reason: str,
            telemetry: dict | None
        }
    """

    if not TELEMETRY_FILE.exists():
        return {
            "ok": False,
            "status": "RED",
            "reason": "engine_telemetry.json missing",
            "telemetry": None,
        }

    try:
        data = json.loads(TELEMETRY_FILE.read_text())
    except Exception:
        return {
            "ok": False,
            "status": "RED",
            "reason": "telemetry unreadable",
            "telemetry": None,
        }

    # -------------------------
    # SCHEMA ASSERTIONS
    # -------------------------
    if data.get("schema_version") != REQUIRED_SCHEMA_VERSION:
        return {
            "ok": False,
            "status": "RED",
            "reason": "schema version mismatch",
            "telemetry": data,
        }

    if data.get("engine_phase", 0) < MIN_ENGINE_PHASE:
        return {
            "ok": False,
            "status": "RED",
            "reason": "engine phase too old",
            "telemetry": data,
        }

    ts = _parse_timestamp(data.get("timestamp", ""))
    if not ts:
        return {
            "ok": False,
            "status": "RED",
            "reason": "invalid timestamp",
            "telemetry": data,
        }

    age = (datetime.now(timezone.utc) - ts).total_seconds()
    if age > MAX_STALE_SECONDS:
        return {
            "ok": False,
            "status": "RED",
            "reason": f"telemetry stale ({int(age)}s)",
            "telemetry": data,
        }

    # -------------------------
    # REQUIRED FIELDS
    # -------------------------
    for field in ["strategies", "regimes", "confidence", "shadow"]:
        if field not in data:
            return {
                "ok": False,
                "status": "RED",
                "reason": f"missing field: {field}",
                "telemetry": data,
            }

    return {
        "ok": True,
        "status": "GREEN",
        "reason": "telemetry healthy",
        "telemetry": data,
    }
