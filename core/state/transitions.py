from core.state.states import TradeState
from core.state.memory import SignalMemory
from core.types import Verdict


MAX_REJECTIONS_BEFORE_COOLDOWN = 3
COOLDOWN_MINUTES = 30


def resolve_next_state(
    memory: SignalMemory,
    verdict: Verdict,
) -> TradeState:
    """
    Determines the next TradeState based on the verdict
    and historical memory.
    """

    # 1️⃣ If already cooling down, stay there
    if memory.is_in_cooldown():
        return TradeState.COOLDOWN

    # 2️⃣ Approved trade → green light
    if verdict == Verdict.APPROVE:
        return TradeState.APPROVED

    # 3️⃣ Blocked trades logic
    if verdict == Verdict.BLOCK:
        if memory.rejection_count + 1 >= MAX_REJECTIONS_BEFORE_COOLDOWN:
            memory.enter_cooldown(minutes=COOLDOWN_MINUTES)
            return TradeState.COOLDOWN
        return TradeState.BLOCKED

    # 4️⃣ Explicit skip (low quality / no setup)
    if verdict == Verdict.SKIP:
        return TradeState.SKIPPED

    # 5️⃣ Default fallback
    return TradeState.IDLE
