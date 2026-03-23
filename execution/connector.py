import os
import time
import ccxt


def mask_key(key: str) -> str:
    if not key:
        return "NONE"

    key = key.strip()

    if len(key) <= 6:
        return "*****"

    return key[:3] + "*****" + key[-3:]


class BybitExecutor:
    """
    Bybit Futures Executor (Mainnet)

    - Time drift synchronization enabled
    - Safe key masking
    - Connectivity + auth validation on init
    """

    def __init__(self, *, allow_connectivity: bool = False):
        self.allow_connectivity = allow_connectivity
        self.exchange = None
        self._api_key = os.getenv("BYBIT_API_KEY")
        self._api_secret = os.getenv("BYBIT_API_SECRET")

        print("KEY:", mask_key(self._api_key))

        if not self.allow_connectivity:
            print("🟡 BYBIT CONNECTOR IN SAFE MODE (no exchange connection)")
            return

        self._connect_and_validate()

    def _connect_and_validate(self):
        self.exchange = ccxt.bybit(
            {
                "apiKey": self._api_key.strip() if self._api_key else None,
                "secret": self._api_secret.strip() if self._api_secret else None,
                "enableRateLimit": True,
                "options": {
                    "defaultType": "swap",
                    "adjustForTimeDifference": True,
                },
            }
        )

        self.exchange.load_time_difference()
        print("🟢 BYBIT MAINNET CONNECTED")

        # --------------------------------------------------
        # 🔍 Connectivity + Auth Validation
        # --------------------------------------------------
        try:
            server_time = self.exchange.fetch_time()
            local_time = int(time.time() * 1000)
            drift = server_time - local_time

            print("⏱ SERVER TIME:", server_time)
            print("⏱ LOCAL TIME :", local_time)
            print(f"⏱ DRIFT (ms): {drift}")

            print("✅ BASIC CONNECTIVITY WORKING")

            self.exchange.fetch_balance()
            print("✅ AUTH SUCCESS")

        except Exception as e:
            print("❌ AUTH FAILED:", e)

    def _ensure_live_connectivity(self):
        if self.exchange is None:
            raise RuntimeError(
                "LIVE CONNECTIVITY BLOCKED: connector started in safe mode"
            )

    def set_leverage(self, symbol: str, leverage: int) -> None:
        self._ensure_live_connectivity()
        try:
            self.exchange.set_leverage(leverage, symbol)
            print(f"⚙️ Leverage set to {leverage}x for {symbol}")
        except Exception as e:
            print(f"⚠️ Failed to set leverage: {e}")

    # -----------------------------------
    # 🟢 MARKET BUY
    # -----------------------------------
    def buy(self, symbol: str, amount: float):
        self._ensure_live_connectivity()
        return self.exchange.create_market_buy_order(symbol, amount)

    # -----------------------------------
    # 🔴 MARKET SELL
    # -----------------------------------
    def sell(self, symbol: str, amount: float):
        self._ensure_live_connectivity()
        return self.exchange.create_market_sell_order(symbol, amount)
