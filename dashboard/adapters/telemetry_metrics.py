# dashboard/adapters/telemetry_metrics.py

def extract_strategy_metrics(telemetry: dict):
    strategies = telemetry.get("strategies", {})
    return [
        {
            "strategy": name,
            "attempts": stats.get("attempts", 0),
            "approved": stats.get("approved", 0),
        }
        for name, stats in strategies.items()
    ]


def extract_regime_metrics(telemetry: dict):
    regimes = telemetry.get("regimes", {})
    return [
        {"regime": name, "count": count}
        for name, count in regimes.items()
    ]


def extract_confidence_metrics(telemetry: dict):
    samples = telemetry.get("confidence", [])
    if not samples:
        return None

    return {
        "samples": len(samples),
        "latest": samples[-1],
        "min": min(samples),
        "max": max(samples),
    }


def extract_shadow_metrics(telemetry: dict):
    shadow = telemetry.get("shadow", {})
    return {
        "entries": len(shadow),
        "active": bool(shadow),
    }
