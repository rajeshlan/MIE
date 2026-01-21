# risk/filters.py

def validate_risk(signal, account_state) -> bool:
    """
    Hard risk constraints
    """
    if signal.action == "hold":
        return False

    if account_state.balance <= 0:
        return False

    return True
