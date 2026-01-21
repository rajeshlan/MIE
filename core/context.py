# core/context.py

from indicators.regime import detect_market_regime
from context.htf_bias import detect_htf_bias


class MarketContext:
    def __init__(
        self,
        symbol: str,
        timeframe: str,
        dataframe,
        storage=None,
        mode: str = "LIVE",          # LIVE | REPLAY | SCAN
        account_state: dict | None = None,
    ):
        self.symbol = symbol
        self.timeframe = timeframe

        # --------------------------------------------------
        # 📊 DATAFRAME (SINGLE SOURCE OF TRUTH)
        # --------------------------------------------------
        self.df = dataframe
        self.dataframe = dataframe  # backward-compatible alias

        self.storage = storage
        self.mode = mode

        # --------------------------------------------------
        # 🧠 PHASE-12 — MARKET REGIME SLOT (READ-ONLY)
        # --------------------------------------------------
        self.regime = None
        self.market_regime = None  # legacy alias

        # --------------------------------------------------
        # 🧠 PHASE-16 — HTF BIAS SLOT (READ-ONLY)
        # --------------------------------------------------
        self.htf_bias = None

        # --------------------------------------------------
        # 🔗 CONTEXT SNAPSHOT (ATTACHED BY PIPELINE)
        # --------------------------------------------------
        self.context = None

        # --------------------------------------------------
        # 🔒 DEFAULT ACCOUNT STATE (SAFE MOCK)
        # --------------------------------------------------
        self.account_state = account_state or {
            "balance": 10_000,
            "risk_per_trade": 0.01,
            "open_positions": 0,
        }

    # --------------------------------------------------
    # 🧠 PHASE-12 — REGIME DETECTION (READ-ONLY)
    # --------------------------------------------------
    def detect_regime(self):
        self.regime = detect_market_regime(self.df)
        self.market_regime = self.regime
        return self.regime

    # --------------------------------------------------
    # 🧠 PHASE-16 — HTF BIAS DETECTION (READ-ONLY)
    # --------------------------------------------------
    def detect_htf_bias(self):
        self.htf_bias = detect_htf_bias(self.storage)
        return self.htf_bias
