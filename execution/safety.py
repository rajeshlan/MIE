# execution/safety.py

def validate_execution(risk_decision):
    if not risk_decision.approved:
        return False, "Risk rejected trade"

    if risk_decision.position_size <= 0:
        return False, "Invalid position size"

    return True, None
