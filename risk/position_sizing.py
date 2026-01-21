# risk/position_sizing.py

from dataclasses import dataclass

@dataclass
class RiskProfile:
    account_balance: float
    risk_per_trade: float = 0.01  # 1% default


@dataclass
class TradeRisk:
    entry: float
    stop_loss: float
    take_profit: float
    position_size: float
    risk_reward: float


def calculate_trade_risk(
    price: float,
    signal: str,
    risk_profile: RiskProfile,
    stop_loss_pct: float = 0.01,
    reward_multiplier: float = 2.0
) -> TradeRisk:
    """
    Core risk calculation logic.
    """

    if signal not in ("BUY", "SELL"):
        raise ValueError("Signal must be BUY or SELL")

    # Stop-loss & Take-profit
    if signal == "BUY":
        stop_loss = price * (1 - stop_loss_pct)
        take_profit = price * (1 + stop_loss_pct * reward_multiplier)
        risk_per_unit = price - stop_loss
    else:
        stop_loss = price * (1 + stop_loss_pct)
        take_profit = price * (1 - stop_loss_pct * reward_multiplier)
        risk_per_unit = stop_loss - price

    # Capital risked
    capital_at_risk = risk_profile.account_balance * risk_profile.risk_per_trade

    # Position sizing
    position_size = capital_at_risk / risk_per_unit

    # Risk-reward ratio
    reward = abs(take_profit - price)
    risk = abs(price - stop_loss)
    rr = round(reward / risk, 2) if risk != 0 else 0.0

    return TradeRisk(
        entry=round(price, 2),
        stop_loss=round(stop_loss, 2),
        take_profit=round(take_profit, 2),
        position_size=round(position_size, 4),
        risk_reward=rr
    )
