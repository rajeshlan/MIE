# execution/connector.py

import ccxt
import os
import logging


class BybitExecutor:
    def __init__(self):
        self.exchange = ccxt.bybit({
            "apiKey": os.getenv("BYBIT_API_KEY"),
            "secret": os.getenv("BYBIT_API_SECRET"),
            "enableRateLimit": True
        })

    def buy(self, symbol, amount):
        return self.exchange.create_market_buy_order(symbol, amount)

    def sell(self, symbol, amount):
        return self.exchange.create_market_sell_order(symbol, amount)
