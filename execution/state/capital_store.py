# execution/state/capital_store.py

from typing import Dict
import json
import os

DATA_DIR = "data"
CAPITAL_FILE = os.path.join(DATA_DIR, "paper_capital.json")


class CapitalStore:
    """
    PHASE-103+ — CAPITAL & RISK STATE MANAGEMENT
    
    ✔ SMALL ACCOUNT MODE: Default balance set to $100.00.
    ✔ Maintains 1% Risk-per-trade (Optimized for $100.00 account).
    ✔ Tracks Equity Peaks (High-Water Mark) and Historical Max Drawdown.
    ✔ Persistent JSON storage for Paper/Live simulations.
    """

    # ✅ STEP 4: FORCE PAPER ACCOUNT = $100
    DEFAULT_STATE = {
        "starting_balance": 100.0,
        "balance": 100.0,
        "equity_peak": 100.0,
        "max_drawdown_pct": 0.0,
        "risk_per_trade_pct": 1.0,   # ✅ STAGE 6: Locked at 1.0% for safety
    }

    @staticmethod
    def _ensure():
        """Ensures the data directory and capital file exist with default values."""
        if not os.path.exists(DATA_DIR):
            os.makedirs(DATA_DIR)

        if not os.path.exists(CAPITAL_FILE):
            with open(CAPITAL_FILE, "w") as f:
                json.dump(CapitalStore.DEFAULT_STATE, f, indent=4)

    @staticmethod
    def load() -> Dict:
        """Loads the current capital state from disk."""
        CapitalStore._ensure()
        try:
            with open(CAPITAL_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return CapitalStore.DEFAULT_STATE

    @staticmethod
    def save(state: Dict):
        """Saves the provided capital state to disk."""
        with open(CAPITAL_FILE, "w") as f:
            json.dump(state, f, indent=4)

    @staticmethod
    def update_after_trade(pnl: float):
        """
        Updates balance, equity peak, and historical max drawdown after a trade settlement.
        """
        state = CapitalStore.load()

        # Update absolute balance
        state["balance"] += pnl

        # Update Equity Peak (High-Water Mark)
        if state["balance"] > state["equity_peak"]:
            state["equity_peak"] = state["balance"]

        # Calculate Current Drawdown from Peak
        current_dd = (state["equity_peak"] - state["balance"]) / state["equity_peak"] * 100
        
        # Only update max_drawdown_pct if the current DD is the worst we've seen
        if current_dd > state.get("max_drawdown_pct", 0.0):
            state["max_drawdown_pct"] = round(current_dd, 2)

        CapitalStore.save(state)
        
        print("-" * 30)
        print(f"💰 CAPITAL UPDATE")
        print(f"   PnL:      {pnl:+.2f}")
        print(f"   Balance:  ${state['balance']:.2f}")
        print(f"   Max DD:   {state['max_drawdown_pct']}%")
        print("-" * 30)

    @staticmethod
    def set_risk(pct: float):
        """Manual override for risk percentage if needed for scaling."""
        state = CapitalStore.load()
        state["risk_per_trade_pct"] = pct
        CapitalStore.save(state)

    @staticmethod
    def reset_to_default():
        """Helper method to hard-reset the account to $100 for fresh testing."""
        CapitalStore.save(CapitalStore.DEFAULT_STATE)
        print("🔄 CapitalStore reset to $100.00 default.")