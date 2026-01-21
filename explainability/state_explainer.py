# explainability/state_explainer.py

from enums.trade_state import TradeState

STATE_DESCRIPTIONS = {
    TradeState.NO_SIGNAL: "No valid signal detected",
    TradeState.WAITING: "Waiting for confirmation",
    TradeState.CONFIRMED: "Signal confirmed",
    TradeState.REJECTED: "Signal rejected by filters",
    TradeState.APPROVED: "Trade approved for execution",
}


def explain_state(state):
    if state is None:
        return {
            "state": None,
            "description": "No state generated"
        }

    return {
        "state": state.name,
        "description": STATE_DESCRIPTIONS.get(
            state,
            "Unknown trade state"
        )
    }
