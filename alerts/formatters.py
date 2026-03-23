# alerts/formatters.py

def format_console_alert(payload: dict) -> str:
    tag = " [SYNTHETIC]" if payload.get("synthetic") else ""

    return (
        "\n🚨 EXECUTION INTENT DETECTED\n"
        "----------------------------------------\n"
        f"Symbol     : {payload.get('symbol', '—')}\n"
        f"Timeframe  : {payload.get('timeframe', '—')}\n"
        f"Strategy   : {payload.get('strategy', '—')}\n"
        f"Signal     : {payload.get('signal', '—')}\n"
        f"Position   : {payload.get('position', '—')}\n"
        f"Regime     : {payload.get('regime', '—')}\n"
        f"Confidence : {payload.get('confidence', '—')}\n"
        f"Trust      : {payload.get('trust', '—')}\n"
        f"Entry      : {payload.get('entry', '—')}\n"
        f"Stop       : {payload.get('stop', '—')}\n"
        f"Target     : {payload.get('target', '—')}\n"
        f"RR         : {payload.get('rr', '—')}\n"
        f"Leverage   : {payload.get('leverage', 3)}x\n"
        f"Mode       : {payload.get('mode', '—')}{tag}\n"
        "----------------------------------------"
    )
