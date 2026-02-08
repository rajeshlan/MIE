# telemetry/schema.py

REQUIRED_TELEMETRY_KEYS = {
    "schema_version": str,
    "engine_phase": int,
    "timestamp": str,
    "strategies": dict,
    "regimes": dict,
    "confidence": list,
    "shadow": dict,
}

SCHEMA_VERSION = "1.0"
