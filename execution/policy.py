import os
from dataclasses import dataclass


@dataclass(frozen=True)
class RuntimePolicy:
    mode: str
    is_live_cli: bool
    allow_live_orders: bool
    allow_exchange_connectivity: bool
    profile: str


def resolve_runtime_policy(*, is_live_cli: bool) -> RuntimePolicy:
    """
    Fail-closed execution policy.
    LIVE orders require explicit dual opt-in:
    - REAL_TRADING=1
    - ENABLE_LIVE_ORDERS=1
    """
    real_trading = os.getenv("REAL_TRADING") == "1"
    live_orders_enabled = os.getenv("ENABLE_LIVE_ORDERS") == "1"

    if not is_live_cli:
        return RuntimePolicy(
            mode="REPLAY",
            is_live_cli=False,
            allow_live_orders=False,
            allow_exchange_connectivity=False,
            profile="replay",
        )

    allow_live_orders = real_trading and live_orders_enabled
    mode = "LIVE" if allow_live_orders else "LIVE_DRY_RUN"

    return RuntimePolicy(
        mode=mode,
        is_live_cli=True,
        allow_live_orders=allow_live_orders,
        allow_exchange_connectivity=allow_live_orders,
        profile="live_real" if allow_live_orders else "demo_dry_run",
    )
