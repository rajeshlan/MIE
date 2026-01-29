from datetime import datetime
from pathlib import Path
import json


class LearningEventRecorder:
    """
    PHASE-143
    Passive learning event capture.
    NO learning, NO mutation.
    """

    def __init__(self, path: Path = Path("telemetry/learning_events.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, *, event: dict):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            **event,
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
