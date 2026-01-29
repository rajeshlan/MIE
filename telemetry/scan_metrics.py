#telemetry/scan_metrics

from dataclasses import dataclass, asdict
from time import time
import json
from pathlib import Path
from datetime import datetime


# ==================================================
# STRUCTURED SCAN METRICS (IN-MEMORY)
# ==================================================
@dataclass
class ScanMetrics:
    scanned: int = 0
    detected: int = 0
    approved: int = 0
    allocated: int = 0
    duration_ms: float = 0.0


class ScanMetricsCollector:
    """
    In-memory scan metrics collector.
    Used during a single run.
    """

    def __init__(self):
        self.start_ts = time()
        self.metrics = ScanMetrics()

    def record_scanned(self, count: int):
        self.metrics.scanned = count

    def record_detected(self, count: int):
        self.metrics.detected = count

    def record_approved(self, count: int):
        self.metrics.approved = count

    def record_allocated(self, count: int):
        self.metrics.allocated = count

    def finalize(self) -> ScanMetrics:
        self.metrics.duration_ms = round((time() - self.start_ts) * 1000, 2)
        return self.metrics

    def persist(self, path: Path):
        """
        Persist a SINGLE scan snapshot (overwrite-style).
        """
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            json.dump(asdict(self.metrics), f, indent=2)


# ==================================================
# APPEND-ONLY SCAN METRICS LOG (HISTORY)
# ==================================================
class ScanMetricsWriter:
    """
    Append-only scan metrics writer.
    """

    def __init__(self, path: Path = Path("telemetry/scan_metrics.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, metrics: dict):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            **metrics,
        }

        if self.path.exists():
            try:
                data = json.loads(self.path.read_text())
            except Exception:
                data = []
        else:
            data = []

        data.append(payload)
        self.path.write_text(json.dumps(data, indent=2))
