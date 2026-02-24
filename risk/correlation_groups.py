# risk/correlation_groups.py

CORRELATION_GROUPS = {
    "BTC": {"BTCUSDT", "ETHUSDT"},
    "ALT_L1": {"SOLUSDT", "BNBUSDT"},
    "ALT_MISC": {"XRPUSDT"},
}


def get_group(symbol: str):
    for group_name, symbols in CORRELATION_GROUPS.items():
        if symbol in symbols:
            return group_name
    return None
