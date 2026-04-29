# core/context.py

from indicators.regime import detect_market_regime
from context.htf_bias import detect_htf_bias

# --------------------------------------------------
# 🧠 POSITION CONTROL (PHASE-196 GLOBAL)
# --------------------------------------------------
POSITION_MODE = "fixed"      # Options: "fixed" or "risk"
FIXED_USD_PER_TRADE = 2.0    # 🎯 For small account mode (flat $2 entry)
ACCOUNT_BALANCE = 100.0      # 🏦 Simulated capital (paper start)

class MarketContext:
    """
    MarketContext — THE SINGLE SOURCE OF TRUTH
    
    ✔ Maintains current Symbol/Timeframe state.
    ✔ Holds Market Regime and HTF Bias slots.
    ✔ Manages Position Control and Account simulation.
    """
    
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
        # 🔒 ACCOUNT STATE (UPDATED FOR $100 START)
        # --------------------------------------------------
        self.account_state = account_state or {
            "balance": ACCOUNT_BALANCE,
            "risk_per_trade": 0.01,   # 1% standard
            "open_positions": 0,
            "position_mode": POSITION_MODE,
            "fixed_usd": FIXED_USD_PER_TRADE
        }

    # --------------------------------------------------
    # 🧠 PHASE-12 — REGIME DETECTION
    # --------------------------------------------------
    def detect_regime(self):
        """Detects and stores the current market regime (Trending, Ranging, etc.)"""
        self.regime = detect_market_regime(self.df)
        self.market_regime = self.regime
        return self.regime

    # --------------------------------------------------
    # 🧠 PHASE-16 — HTF BIAS DETECTION
    # --------------------------------------------------
    def detect_htf_bias(self):
        """Detects and stores High Time Frame bias using provided storage."""
        self.htf_bias = detect_htf_bias(self.storage)
        return self.htf_bias