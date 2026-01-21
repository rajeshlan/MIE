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
