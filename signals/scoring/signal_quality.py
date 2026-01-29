from dataclasses import dataclass

# 🔌 PHASE-116 — MULTI-TF CONFLUENCE
from analytics.multi_tf_confluence import MultiTFConfluenceEngine


@dataclass
class SignalQualityBreakdown:
    structure: float
    momentum: float
    volatility: float
    regime: float
    multi_tf: float = 0.0
    metadata: dict | None = None

    @property
    def total(self) -> float:
        return round(
            self.structure
            + self.momentum
            + self.volatility
            + self.regime
            + self.multi_tf,
            2
        )


class SignalQualityScorer:
    """
    PHASE-116 — SIGNAL QUALITY SCORING (EXTENDED)

    Produces a 0–100 quality score.
    NO gating.
    NO rejection.
    """

    # -------------------------------
    # BASE WEIGHTS (sum = 100)
    # -------------------------------
    STRUCTURE_WEIGHT = 35.0
    MOMENTUM_WEIGHT = 25.0
    VOLATILITY_WEIGHT = 20.0
    REGIME_WEIGHT = 20.0

    # -------------------------------
    # MULTI-TF CONTRIBUTION
    # -------------------------------
    MULTI_TF_MAX = 15.0  # soft additive bonus

    def __init__(self, provider):
        # Initialized ONCE per engine lifecycle
        self.multi_tf_engine = MultiTFConfluenceEngine(provider)

    # --------------------------------------------------
    # MAIN SCORER
    # --------------------------------------------------
    def score(self, intent, market_ctx) -> SignalQualityBreakdown:
        """
        intent      → trade intent (entry, stop, target, rr, confidence)
        market_ctx  → market snapshot (atr, regime, volatility_state)
        """

        structure = self._score_structure(intent)
        momentum = self._score_momentum(intent)
        volatility = self._score_volatility(intent, market_ctx)
        regime = self._score_regime(intent, market_ctx)

        # --------------------------------------------------
        # 🔗 MULTI-TF CONFLUENCE
        # --------------------------------------------------
        tf_result = self.multi_tf_engine.evaluate(
            symbol=intent.symbol,
            direction=intent.side,
        )

        tf_score = min(
            max(tf_result.get("confluence_score", 0.0), 0.0),
            self.MULTI_TF_MAX,
        )

        return SignalQualityBreakdown(
            structure=structure,
            momentum=momentum,
            volatility=volatility,
            regime=regime,
            multi_tf=tf_score,
            metadata={
                "multi_tf": tf_result,
            },
        )

    # --------------------------------------------------
    # COMPONENT SCORERS
    # --------------------------------------------------

    @staticmethod
    def _score_structure(intent) -> float:
        """
        Based on RR quality.
        """
        rr = max(intent.rr or 0.0, 0.0)

        if rr >= 3.0:
            return SignalQualityScorer.STRUCTURE_WEIGHT
        if rr >= 2.0:
            return SignalQualityScorer.STRUCTURE_WEIGHT * 0.8
        if rr >= 1.5:
            return SignalQualityScorer.STRUCTURE_WEIGHT * 0.6
        if rr >= 1.2:
            return SignalQualityScorer.STRUCTURE_WEIGHT * 0.4

        return SignalQualityScorer.STRUCTURE_WEIGHT * 0.2

    @staticmethod
    def _score_momentum(intent) -> float:
        """
        Uses signal confidence (0–1 expected).
        """
        confidence = max(min(intent.confidence or 0.0, 1.0), 0.0)
        return round(confidence * SignalQualityScorer.MOMENTUM_WEIGHT, 2)

    @staticmethod
    def _score_volatility(intent, market_ctx) -> float:
        """
        Penalize trades where ATR is too small or too large
        relative to stop distance.
        """
        atr = getattr(market_ctx, "atr", None)
        if not atr or atr <= 0:
            return SignalQualityScorer.VOLATILITY_WEIGHT * 0.5

        stop_dist = abs(intent.entry - intent.stop)
        if stop_dist <= 0:
            return 0.0

        ratio = atr / stop_dist

        if 0.5 <= ratio <= 2.0:
            return SignalQualityScorer.VOLATILITY_WEIGHT
        if 0.3 <= ratio <= 3.0:
            return SignalQualityScorer.VOLATILITY_WEIGHT * 0.7

        return SignalQualityScorer.VOLATILITY_WEIGHT * 0.4

    @staticmethod
    def _score_regime(intent, market_ctx) -> float:
        """
        Reward trend-following setups in trending regimes.
        """
        regime = getattr(market_ctx, "regime", None)

        if regime in ("TRENDING", "BREAKOUT"):
            return SignalQualityScorer.REGIME_WEIGHT

        if regime == "RANGING":
            return SignalQualityScorer.REGIME_WEIGHT * 0.6

        return SignalQualityScorer.REGIME_WEIGHT * 0.4
