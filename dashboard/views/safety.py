# dashboard/views/safety.py

import streamlit as st
from execution.state.paper_trade_store import PaperTradeStore


def render_safety(decisions):
    st.subheader("🛑 Safety Status")

    st.caption(
        "Safety counters increment only when loss or protection events occur.\n"
        "Zero values indicate a stable, protected system."
    )

    pauses = sum(1 for d in decisions if d.get("paused"))
    daily_hits = sum(1 for d in decisions if d.get("daily_loss_hit"))
    streak_hits = sum(1 for d in decisions if d.get("consecutive_loss_hit"))
    blocked = sum(1 for d in decisions if str(d.get("verdict", "")).upper() in ("REJECT", "BLOCK"))
    open_total = (
        len(PaperTradeStore.get_active("REPLAY"))
        + len(PaperTradeStore.get_active("LIVE_DRY_RUN"))
        + len(PaperTradeStore.get_active("LIVE"))
    )

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Pauses", pauses)
    col2.metric("Daily Loss Hit", daily_hits)
    col3.metric("Consecutive Loss Hit", streak_hits)
    col4.metric("Blocked Decisions", blocked)
    col5.metric("Open Trades (All Modes)", open_total)
