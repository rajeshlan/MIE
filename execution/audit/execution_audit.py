# execution/audit/execution_audit.py

import json
from pathlib import Path
from datetime import datetime, timezone

# 🔌 PHASE-137 — Attribution Imports
from telemetry.confidence_pnl_attribution import ConfidencePnLAttribution
from telemetry.confidence_performance import ConfidencePerformanceTracker

class ExecutionAudit:
    """
    PHASE-128 — Canonical execution audit log (append-only)
    
    Fixed: Trust attribution and Decision Flow field completeness.
    """

    def __init__(self, base_dir="storage/audit"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

        # 🔌 PHASE-137 — Attribution Engines
        self.pnl_attribution = ConfidencePnLAttribution()

    def _file_path(self):
        date = datetime.now(timezone.utc).strftime("%Y%m%d")
        return self.base_dir / f"execution_audit_{date}.jsonl"

    def record(self, event: dict):
        """
        Appends a single execution-related event and updates trust attribution.
        """
        # --------------------------------------------------
        # 🧠 FIX 8 — DECISION FLOW FIELD NORMALIZATION
        # --------------------------------------------------
        # Ensure the log entry isn't missing keys the dashboard expects
        event.setdefault("ts", datetime.now(timezone.utc).isoformat())
        event.setdefault("setup_grade", "N/A")
        event.setdefault("block_reason", "NONE")
        event.setdefault("risk_allowed", False)
        event.setdefault("final_action", "EVALUATE")
        event.setdefault("symbol", "UNKNOWN")
        event.setdefault("confidence", 0.0)

        # Append to the daily audit file
        with open(self._file_path(), "a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

        # --------------------------------------------------
        # 📈 FIX 7 — TRUST & PNL ATTRIBUTION (FEEDBACK LOOP)
        # --------------------------------------------------
        # We only update trust scores when a trade is finalized (EXIT)
        if event.get("event") == "EXIT":
            pnl = float(event.get("pnl", 0.0))
            conf = float(event.get("confidence", 0.0))
            
            # 1. Update Strategy/Regime Attribution
            # This populates the "Trust" scores used for future signal filtering
            self.pnl_attribution.record(
                symbol=event.get("symbol"),
                strategy=event.get("strategy", "UNKNOWN"),
                regime=str(event.get("regime", "UNKNOWN")),
                confidence=conf,
                revived=bool(event.get("revived", False)),
                pnl=pnl,
                exit_reason=event.get("reason", "UNKNOWN"),
            )

            # 2. Update Confidence Performance Tracker
            # This proves whether "High Confidence" actually correlates with "High Profit"
            tracker = ConfidencePerformanceTracker()
            tracker.record_exit(
                confidence=conf,
                pnl=pnl,
            )
            
            print(f"✅ [AUDIT EXIT] Trust updated for {event.get('symbol')} | PnL: {pnl}")
