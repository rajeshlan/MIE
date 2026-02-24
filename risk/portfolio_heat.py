# risk/portfolio_heat.py

def get_dynamic_portfolio_cap(volatility_state: str) -> float:
    """
    Dynamic portfolio heat cap based on volatility regime.
    Returns fraction of equity allowed at risk.
    """

    if volatility_state == "HIGH":
        return 0.02  # 2%

    if volatility_state == "LOW":
        return 0.04  # 4%

    return 0.03  # NORMAL default
