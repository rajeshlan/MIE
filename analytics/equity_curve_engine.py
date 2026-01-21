# analytics/equity_curve_engine.py

from pathlib import Path
from datetime import datetime
import json

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

OUT_FILE = DATA_DIR / "equity_curve.json"

DEFAULT_STATE = {
    "starting_equity": 100000.0,
    "current_equity": 100000.0,
    "peak_equity": 100000.0,
    "max_drawdown": 0.0,
    "current_drawdown": 0.0,
    "trades": 0,
    "updated_at": None,
}


def load_equity():
    if not OUT_FILE.exists():
        return DEFAULT_STATE.copy()
    return json.loads(OUT_FILE.read_text())


def save_equity(state):
    state["updated_at"] = datetime.utcnow().isoformat()
    OUT_FILE.write_text(json.dumps(state, indent=2))


def update_equity(pnl: float):
    state = load_equity()

    state["trades"] += 1
    state["current_equity"] += pnl

    if state["current_equity"] > state["peak_equity"]:
        state["peak_equity"] = state["current_equity"]

    drawdown = (
        (state["peak_equity"] - state["current_equity"])
        / state["peak_equity"]
    )

    state["current_drawdown"] = round(drawdown, 4)
    state["max_drawdown"] = max(state["max_drawdown"], state["current_drawdown"])

    save_equity(state)
    return state
