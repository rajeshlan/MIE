#execution/state/capital_store.py

from typing import Dict
import json
import os

DATA_DIR = "data"
CAPITAL_FILE = os.path.join(DATA_DIR, "paper_capital.json")


class CapitalStore:

    DEFAULT_STATE = {
        "starting_balance": 10000.0,
        "balance": 10000.0,
        "equity_peak": 10000.0,
        "max_drawdown_pct": 0.0,
        "risk_per_trade_pct": 1.0,   # 1%
    }

    @staticmethod
    def _ensure():
        if not os.path.exists(DATA_DIR):
            os.makedirs(DATA_DIR)

        if not os.path.exists(CAPITAL_FILE):
            with open(CAPITAL_FILE, "w") as f:
                json.dump(CapitalStore.DEFAULT_STATE, f, indent=4)

    @staticmethod
    def load() -> Dict:
        CapitalStore._ensure()
        with open(CAPITAL_FILE, "r") as f:
            return json.load(f)

    @staticmethod
    def save(state: Dict):
        with open(CAPITAL_FILE, "w") as f:
            json.dump(state, f, indent=4)

    @staticmethod
    def update_after_trade(pnl: float):
        state = CapitalStore.load()

        state["balance"] += pnl

        if state["balance"] > state["equity_peak"]:
            state["equity_peak"] = state["balance"]

        dd = (state["equity_peak"] - state["balance"]) / state["equity_peak"] * 100
        state["max_drawdown_pct"] = round(dd, 2)

        CapitalStore.save(state)
