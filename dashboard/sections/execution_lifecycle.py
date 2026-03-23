# sections/execution_lifecycle.py

import streamlit as st
import pandas as pd
from datetime import datetime, timezone

from execution.state.paper_trade_store import PaperTradeStore


def render_execution_lifecycle():
    """
    Displays full lifecycle of paper trades including duration and current open positions.
    """

    # ==================================================
    # 📦 1. CURRENT OPEN POSITIONS (REPLAY MODE)
    # ==================================================
    st.subheader("📦 Current Open Positions")

    replay_active = PaperTradeStore.get_active("REPLAY")
    dry_active = PaperTradeStore.get_active("LIVE_DRY_RUN")
    active_positions = [*replay_active, *dry_active]

    if active_positions:
        active_df = pd.DataFrame(active_positions)
        
        # Display clean table of live exposures
        st.dataframe(
            active_df, 
            width='stretch', 
            hide_index=True
        )
    else:
        st.caption("No active positions in REPLAY/LIVE_DRY_RUN modes.")

    st.divider()

    # ==================================================
    # 🚀 2. EXECUTION HISTORY & LIFECYCLE (DRY RUN)
    # ==================================================
    st.subheader("🚀 Execution Lifecycle — Paper Trades")

    mode_filter = st.multiselect(
        "Execution Modes",
        options=["REPLAY", "LIVE_DRY_RUN", "LIVE"],
        default=["REPLAY", "LIVE_DRY_RUN", "LIVE"],
        key="execution_modes_filter",
    )
    date_range = st.date_input("Date Range", value=(), key="execution_date_range")

    mode_map = {
        "REPLAY": "replay",
        "LIVE_DRY_RUN": "live_dry_run",
        "LIVE": "live",
    }
    trades = []
    for m in mode_filter:
        trades.extend(PaperTradeStore.load_all(mode_map[m]))

    if not trades:
        st.info("No historical paper trade data found.")
        return

    rows = []
    current_time = datetime.now(timezone.utc)

    for trade in trades:
        opened_raw = trade.get("opened_at")
        duration_min = None

        if opened_raw:
            try:
                opened = datetime.fromisoformat(opened_raw)

                # Force UTC if timezone is missing in string
                if opened.tzinfo is None:
                    opened = opened.replace(tzinfo=timezone.utc)

                duration = current_time - opened
                duration_min = round(duration.total_seconds() / 60, 2)
            except (ValueError, TypeError):
                duration_min = None

        # Build clean row object for the dataframe
        rows.append({
            "symbol": trade.get("symbol") or "N/A",
            "mode": trade.get("mode") or "DRY_RUN",
            "opened_at": trade.get("opened_at"),
            "side": trade.get("position") or trade.get("side") or "N/A",
            "entry": trade.get("filled_entry") or trade.get("entry") or 0.0,
            "stop": trade.get("stop") or 0.0,
            "target": trade.get("target") or 0.0,
            "rr": trade.get("rr") or 0.0,
            "status": trade.get("status") or "UNKNOWN",
            "pnl": trade.get("pnl") or 0.0,
            "duration_min": duration_min,
        })

    df = pd.DataFrame(rows)
    if len(date_range) == 2 and "opened_at" in df.columns:
        opened = pd.to_datetime(df["opened_at"], errors="coerce")
        df = df[(opened.dt.date >= date_range[0]) & (opened.dt.date <= date_range[1])]

    # Sort by duration to show the most recent/relevant trades at the top
    if not df.empty and "duration_min" in df.columns:
        df = df.sort_values("duration_min", ascending=True)

    st.dataframe(
        df, 
        width='stretch', 
        height=400,
        hide_index=True
    )
