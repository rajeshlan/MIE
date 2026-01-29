from collections import Counter
from dataclasses import dataclass, asdict
from pathlib import Path
from datetime import datetime
import json


@dataclass
class RegimeHealth:
    total: int
    trending: int
    ranging: int
    dead: int
    starvation: bool

    # ✅ PHASE-132
    healthy_streak: int = 0
    recovered: bool = False

    # ✅ Helper for explicit starvation checks
    def is_starved(self) -> bool:
        return self.starvation


class RegimeHealthAnalyzer:
    def __init__(
        self,
        min_active_symbols: int = 3,
        dead_ratio_threshold: float = 0.7,
    ):
        self.min_active = min_active_symbols
        self.dead_ratio_threshold = dead_ratio_threshold

    def analyze(self, regimes: list[str]) -> RegimeHealth:
        counts = Counter(regimes)
        total = len(regimes)

        trending = counts.get("TRENDING", 0)
        ranging = counts.get("RANGING", 0)
        dead = counts.get("DEAD", 0)

        active = trending + ranging
        dead_ratio = dead / total if total else 1.0

        starvation = (
            active < self.min_active
            or dead_ratio >= self.dead_ratio_threshold
        )

        return RegimeHealth(
            total=total,
            trending=trending,
            ranging=ranging,
            dead=dead,
            starvation=starvation,
        )


class RegimeHealthWriter:
    def __init__(self, path: Path = Path("telemetry/regime_health.json")):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, health: RegimeHealth):
        payload = {
            "timestamp": datetime.utcnow().isoformat(),
            **asdict(health),
        }

        if self.path.exists():
            data = json.loads(self.path.read_text())
        else:
            data = []

        data.append(payload)
        self.path.write_text(json.dumps(data, indent=2))
