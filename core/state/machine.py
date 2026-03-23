from core.state.states import TradeState
from core.state.memory import SignalMemory
from core.state.transitions import resolve_next_state
from core.types import Verdict


class TradeStateMachine:
    """
    Governs trade lifecycle states using verdicts and memory.
    """

    def __init__(self):
        self.memory = SignalMemory()
        self.transition_log = []

    _allowed = {
        TradeState.WAITING: {TradeState.VALIDATING},
        TradeState.VALIDATING: {TradeState.APPROVED, TradeState.BLOCKED, TradeState.SKIPPED},
        TradeState.APPROVED: {TradeState.EXECUTED, TradeState.SKIPPED},
        TradeState.EXECUTED: {TradeState.ACTIVE, TradeState.SKIPPED},
        TradeState.ACTIVE: {TradeState.EXITED},
    }

    def transition(self, from_state: TradeState, to_state: TradeState, reason: str = "") -> tuple[bool, str]:
        allowed_targets = self._allowed.get(from_state, set())
        if to_state not in allowed_targets:
            msg = f"INVALID_TRANSITION:{from_state.name}->{to_state.name}"
            self.transition_log.append({"ok": False, "event": msg, "reason": reason})
            return False, msg
        self.memory.last_state = to_state
        self.transition_log.append(
            {"ok": True, "event": f"{from_state.name}->{to_state.name}", "reason": reason}
        )
        return True, "OK"

    def process_verdict(self, verdict: Verdict) -> TradeState:
        """
        Applies verdict to memory and updates state.
        """

        next_state = resolve_next_state(self.memory, verdict)

        # Update memory side-effects
        if verdict == Verdict.APPROVE:
            self.memory.register_approval(signal="TRADE")

        elif verdict == Verdict.BLOCK:
            self.memory.register_block()

        elif verdict == Verdict.SKIP:
            self.memory.last_state = TradeState.SKIPPED

        else:
            self.memory.last_state = TradeState.IDLE

        return next_state

    def current_state(self) -> TradeState:
        return self.memory.last_state
