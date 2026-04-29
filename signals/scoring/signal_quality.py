# signals/scoring/signal_quality.py

from dataclasses import dataclass
import logging

# 🔌 PHASE-116 — MULTI-TF CONFLUENCE
from analytics.multi_tf_confluence import MultiTFConfluenceEngine

logger = logging.getLogger("MIE")

@dataclass
class SignalQualityBreakdown:
    """
    Standardized return object for the Scoring Pipeline.
    Initializes to 0.0 to ensure safety during data gaps.
    """
    structure: float = 0.0
    momentum: float = 0.0
    volatility: float = 0.0
    regime: float = 0.0
    multi_tf: float = 0.0
    metadata: dict | None = None

    def total(self) -> float:
        """
        Calculates final score. 
        Normalization: Converts the internal additive scores into a 0–1 decimal.
        Note: The score is capped at 1.0 per instructions.
        """
        raw = (
            self.structure +
            self.momentum +
            self.volatility +
            self.regime +
            self.multi_tf
        )
        return min(round(raw, 4), 1.0)

class SignalQualityScorer:
    """
    PHASE-116 — SIGNAL QUALITY SCORING (STRICT GATEWAY)
    
    Architecture:
    - 🛡️ DATA SAFETY: Uses getattr() to prevent crashes.
    - ✅ FIX 3: Implements robust scoring logic to prevent 0.0 returns.
    """

    def __init__(self, provider):
        self.multi_tf_engine = MultiTFConfluenceEngine(provider)

    def score(self, intent, market_ctx) -> SignalQualityBreakdown:
        """
        Main entry point. Uses additive logic to build the signal score.
        """
        # ✅ FIX 3 — MINIMUM WORKING LOGIC (PREVENTS 0.0 RETURNS)
        structure_score = 0.0
        momentum_score = 0.0
        volatility_score = 0.0
        regime_score = 0.0

        # 1. Flow Score Contribution
        if getattr(intent, "flow_score", 0) > 20:
            momentum_score += 0.2

        # 2. Setup Grade Presence
        if getattr(intent, "setup_grade", None) in ["A", "B"]:
            structure_score += 0.3

        # 3. ICT Market Structure Shift (MSS)
        if getattr(intent, "ict_mss", None):
            regime_score += 0.2

        # 4. ICT Liquidity Targets
        if getattr(intent, "ict_liquidity_pool", None):
            volatility_score += 0.2

        # 🔗 5. MULTI-TF CONFLUENCE (Additive Bonus)
        symbol = getattr(intent, "symbol", None)
        side = getattr(intent, "side", None)
        
        tf_bonus = 0.0
        tf_result = {}

        if symbol and side:
            tf_result = self.multi_tf_engine.evaluate(symbol=symbol, direction=side)
            # Normalize internal multi_tf_engine score to small additive bonus if applicable
            raw_tf = tf_result.get("confluence_score", 0.0)
            if raw_tf > 10:
                tf_bonus = 0.1

        breakdown = SignalQualityBreakdown(
            structure=structure_score,
            momentum=momentum_score,
            volatility=volatility_score,
            regime=regime_score,
            multi_tf=tf_bonus,
            metadata={
                "multi_tf": tf_result,
                "flow_score": getattr(intent, "flow_score", 0),
                "setup_grade": getattr(intent, "setup_grade", None)
            },
        )

        # Final logging for visibility
        final_score = breakdown.total()
        if final_score < 0.4:
            logger.warning(f"⚠️ LOW QUALITY | {getattr(intent, 'symbol', 'N/A')} | Score: {final_score}")
        
        return breakdown

    @staticmethod
    def compute_signal_quality(intent) -> float:
        score = 0.0

        if getattr(intent, "flow_score", 0) > 20:
            score += 0.2

        if getattr(intent, "setup_grade", None) in ["A", "B"]:
            score += 0.3

        if getattr(intent, "ict_mss", None):
            score += 0.2

        if getattr(intent, "ict_liquidity_pool", None):
            score += 0.2

        return min(score, 1.0)