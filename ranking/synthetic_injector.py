# ranking/synthetic_injector.py

def inject_synthetic_decisions(decisions, mode: str):
    """
    Injects controlled synthetic decisions for ranking validation.
    REPLAY only. LIVE mode untouched.
    """

    if mode != "REPLAY":
        return decisions

    synthetic = [
        {
            "symbol": "BTCUSDT",
            "timeframe": "5m",
            "approved": True,
            "confidence": 0.85,
            "trust_score": 0.72,
            "strategy": "SMA_MACD",
            "regime": "TRENDING",
            "verdict": "APPROVE",
            "synthetic": True,
        },
        {
            "symbol": "ETHUSDT",
            "timeframe": "5m",
            "approved": True,
            "confidence": 0.65,
            "trust_score": 0.35,
            "strategy": "SMA_MACD",
            "regime": "TRENDING",
            "verdict": "APPROVE",
            "synthetic": True,
        },
        {
            "symbol": "SOLUSDT",
            "timeframe": "5m",
            "approved": True,
            "confidence": 0.75,
            "trust_score": 0.15,
            "strategy": "SMA_MACD",
            "regime": "RANGING",
            "verdict": "APPROVE",
            "synthetic": True,
        },
    ]

    print("🧪 Injected synthetic decisions for ranking validation")

    return decisions + synthetic
