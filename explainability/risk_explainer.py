def explain_risk(decision):
    if not decision.get("approved"):
        return {
            "risk_status": "Rejected",
            "reason": decision.get("risk_note")
        }

    return {
        "risk_status": "Accepted",
        "entry": decision.get("entry"),
        "stop_loss": decision.get("stop_loss"),
        "take_profit": decision.get("take_profit"),
        "rr": decision.get("risk_reward")
    }
