import streamlit as st
import pandas as pd
from datetime import datetime, timezone

from execution.state.paper_trade_store import PaperTradeStore


def render_execution_lifecycle():
    """
    Displays full lifecycle of paper trades including duration.
    """

    st.subheader("🚀 Execution Lifecycle — Paper Trades")

    # ✅ FIX — Mode alignment
    trades = PaperTradeStore.load_all("live_dry_run")

    if not trades:
        st.info("No active or historical paper trades.")
        return

    rows = []

    for trade in trades:

        opened_raw = trade.get("opened_at")
        duration_min = None

        if opened_raw:
            try:
                opened = datetime.fromisoformat(opened_raw)

                if opened.tzinfo is None:
                    opened = opened.replace(tzinfo=timezone.utc)

                duration = datetime.now(timezone.utc) - opened
                duration_min = round(duration.total_seconds() / 60, 2)
            except Exception:
                duration_min = None

        rows.append(
            {
                "symbol": trade.get("symbol"),
                "mode": trade.get("mode"),
                "position": trade.get("position"),
                "entry": trade.get("filled_entry"),
                "stop": trade.get("stop"),
                "target": trade.get("target"),
                "rr": trade.get("rr"),
                "status": trade.get("status"),
                "pnl": trade.get("pnl"),
                "duration_min": duration_min,
            }
        )

    df = pd.DataFrame(rows)

    st.dataframe(df, width="stretch", height=400)