import json
from pathlib import Path
from datetime import datetime

# 🔌 PHASE-137 — Attribution Imports
from telemetry.confidence_pnl_attribution import ConfidencePnLAttribution
from telemetry.confidence_performance import ConfidencePerformanceTracker


class ExecutionAudit:
    """
    PHASE-128 — Canonical execution audit log (append-only)
    """

    def __init__(self, base_dir="storage/audit"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

        # 🔌 PHASE-137 — Attribution Engines
        self.pnl_attribution = ConfidencePnLAttribution()

    def _file_path(self):
        date = datetime.utcnow().strftime("%Y%m%d")
        return self.base_dir / f"execution_audit_{date}.jsonl"

    def record(self, event: dict):
        """
        Appends a single execution-related event.
        """
        event["ts"] = datetime.utcnow().isoformat()

        with open(self._file_path(), "a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

        # ------------------------------------------
        # PHASE-137 — CONFIDENCE → PNL ATTRIBUTION
        # ------------------------------------------
        if event.get("event") == "EXIT":
            self.pnl_attribution.record(
                symbol=event.get("symbol"),
                strategy=event.get("strategy", "UNKNOWN"),
                regime=str(event.get("regime")),
                confidence=event.get("confidence", 0.0),
                revived=bool(event.get("revived", False)),
                pnl=event.get("pnl", 0.0),
                exit_reason=event.get("reason", "UNKNOWN"),
            )

            # ------------------------------------------
            # PHASE-137 — CONFIDENCE PERFORMANCE TRACKING
            # ------------------------------------------
            tracker = ConfidencePerformanceTracker()
            tracker.record_exit(
                confidence=event.get("confidence", 0.0),
                pnl=event.get("pnl", 0.0),
            )
