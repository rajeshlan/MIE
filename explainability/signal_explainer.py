def explain_signal(signal_dict):
    if not signal_dict or signal_dict.get("signal") is None:
        return {
            "signal": None,
            "reason": "No strategy conditions satisfied"
        }

    return {
        "signal": signal_dict["signal"],
        "reason": signal_dict.get("reason", "Strategy conditions met")
    }
