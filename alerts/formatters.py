# alerts/formatters.py

def format_console_alert(payload: dict) -> str:
    tag = " [SYNTHETIC]" if payload.get("synthetic") else ""

    return (
        "\n🚨 EXECUTION INTENT DETECTED\n"
        "----------------------------------------\n"
        f"Symbol     : {payload['symbol']}\n"
        f"Timeframe  : {payload['timeframe']}\n"
        f"Strategy   : {payload['strategy']}\n"
        f"Signal     : {payload['signal']}\n"
        f"Position   : {payload['position']}\n"
        f"Regime     : {payload['regime']}\n"
        f"Confidence : {payload['confidence']}\n"
        f"Trust      : {payload.get('trust', '—')}\n"
        f"Entry      : {payload['entry']}\n"
        f"Stop       : {payload['stop']}\n"
        f"Target     : {payload['target']}\n"
        f"RR         : {payload['rr']}\n"
        f"Mode       : {payload['mode']}{tag}\n"
        "----------------------------------------"
    )
