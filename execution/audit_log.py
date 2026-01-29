# execution/audit_log.py

from datetime import datetime
from pathlib import Path
import json

AUDIT_PATH = Path("storage/audit")

AUDIT_PATH.mkdir(parents=True, exist_ok=True)


class ExecutionAuditLog:
    @staticmethod
    def record(event: dict):
        ts = datetime.utcnow().strftime("%Y%m%d")
        file = AUDIT_PATH / f"execution_audit_{ts}.jsonl"

        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            **event,
        }

        with open(file, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload) + "\n")
