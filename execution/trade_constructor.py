# execution/trade_constructor.py

import logging
from execution.atr_engine import ATREngine

logger = logging.getLogger("MIE")


def build_futures_trade_from_atr(
    *,
    symbol: str,
    timeframe: str,
    side: str,
    entry_price: float,
    data_provider,
    account_balance: float,
    risk_per_trade: float = 0.01,
    leverage: int = 3,
    atr_multiplier: float = 1.0,
    rr: float = 1.5,
):
    """
    Builds structured ATR-based futures trade.

    ✔ Dynamic stop using real ATR
    ✔ Fixed R:R
    ✔ Risk-based position sizing
    ✔ Hard validation guards
    ✔ Returns None if trade invalid
    """

    # --------------------------------------------------
    # 🛑 HARD GUARD — ENTRY PRICE
    # --------------------------------------------------
    if entry_price is None or entry_price <= 0:
        logger.warning(
            f"TRADE_CONSTRUCTOR REJECTED | {symbol} | invalid entry_price={entry_price}"
        )
        return None

    if side not in ["LONG", "SHORT"]:
        logger.warning(
            f"TRADE_CONSTRUCTOR REJECTED | {symbol} | invalid side={side}"
        )
        return None

    # --------------------------------------------------
    # 📊 GET ATR
    # --------------------------------------------------
    atr = ATREngine.compute(
        symbol=symbol,
        timeframe=timeframe,
        data_provider=data_provider,
    )

    if atr is None:
        atr = ATREngine.fallback_from_price(entry_price)

    if atr is None or atr <= 0:
        logger.warning(
            f"TRADE_CONSTRUCTOR REJECTED | {symbol} | invalid atr={atr}"
        )
        return None

    stop_distance = atr * atr_multiplier

    if stop_distance <= 0:
        logger.warning(
            f"TRADE_CONSTRUCTOR REJECTED | {symbol} | invalid stop_distance={stop_distance}"
        )
        return None

    # --------------------------------------------------
    # 🎯 CALCULATE STOP & TP
    # --------------------------------------------------
    if side == "LONG":
        stop_loss = entry_price - stop_distance
        take_profit = entry_price + (stop_distance * rr)
    else:
        stop_loss = entry_price + stop_distance
        take_profit = entry_price - (stop_distance * rr)

    if stop_loss <= 0 or take_profit <= 0:
        logger.warning(
            f"TRADE_CONSTRUCTOR REJECTED | {symbol} | invalid SL/TP"
        )
        return None

    # --------------------------------------------------
    # 💰 POSITION SIZING
    # --------------------------------------------------
    risk_amount = account_balance * risk_per_trade

    if risk_amount <= 0:
        logger.warning(
            f"TRADE_CONSTRUCTOR REJECTED | {symbol} | invalid risk_amount={risk_amount}"
        )
        return None

    position_size = risk_amount / stop_distance

    if position_size <= 0:
        logger.warning(
            f"TRADE_CONSTRUCTOR REJECTED | {symbol} | invalid position_size={position_size}"
        )
        return None

    trade = {
        "symbol": symbol,
        "side": side,
        "entry_price": round(entry_price, 4),
        "stop_loss": round(stop_loss, 4),
        "take_profit": round(take_profit, 4),
        "atr": round(atr, 4),
        "risk_amount": round(risk_amount, 2),
        "position_size": round(position_size, 4),
        "leverage": leverage,
        "rr": rr,
    }

    logger.info(
        f"TRADE_CONSTRUCTOR OK | {symbol} | entry={trade['entry_price']} | "
        f"sl={trade['stop_loss']} | tp={trade['take_profit']} | rr={rr}"
    )

    return trade
