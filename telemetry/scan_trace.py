# telemetry/scan_trace.py

from datetime import datetime, timezone
from pathlib import Path
import json


class ScanTrace:
    """
    PHASE-181 — SCAN TRACE (TRUTH MODE)

    One immutable truth document per scan.
    Read-only for dashboard.
    """

    BASE_DIR = Path("telemetry/scan_traces")

    @staticmethod
    def write(*, payload: dict) -> None:
        ScanTrace.BASE_DIR.mkdir(parents=True, exist_ok=True)

        ts = payload.get("scan_id")
        if not ts:
            ts = datetime.now(timezone.utc).isoformat()

        # Windows-safe filename
        safe_ts = ts.replace(":", "-").replace("+", "_")

        file = ScanTrace.BASE_DIR / f"scan_{safe_ts}.json"

        with open(file, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
