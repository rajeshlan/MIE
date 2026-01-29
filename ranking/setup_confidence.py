# ranking/setup_confidence.py

from datetime import datetime

class SetupConfidence:
    """
    Lightweight decay-based confidence tracker for setups.
    Used ONLY for ranking.
    """

    DEFAULT_CONFIDENCE = 1.0
    DECAY_PER_SCAN = 0.05          # 5% decay per scan
    MIN_CONFIDENCE = 0.2           # below this, setup is basically dead
    NEAR_MISS_BOOST = 0.10          # small reward for almost-valid setups

    @staticmethod
    def init() -> dict:
        return {
            "confidence": SetupConfidence.DEFAULT_CONFIDENCE,
            "last_seen": datetime.utcnow().isoformat(),
        }

    @staticmethod
    def decay(state: dict) -> dict:
        conf = state.get("confidence", SetupConfidence.DEFAULT_CONFIDENCE)
        conf = max(
            SetupConfidence.MIN_CONFIDENCE,
            conf - SetupConfidence.DECAY_PER_SCAN
        )
        state["confidence"] = conf
        state["last_seen"] = datetime.utcnow().isoformat()
        return state

    @staticmethod
    def boost(state: dict) -> dict:
        conf = state.get("confidence", SetupConfidence.DEFAULT_CONFIDENCE)
        conf = min(1.0, conf + SetupConfidence.NEAR_MISS_BOOST)
        state["confidence"] = conf
        state["last_seen"] = datetime.utcnow().isoformat()
        return state
