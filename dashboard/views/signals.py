# dashboard/views/signals.py

import streamlit as st


def render_signals(decisions: list[dict]) -> None:
    st.subheader("📡 Signals")

    if not decisions:
        st.info("No signals available yet.")
        return

    approved = [
        d for d in decisions
        if isinstance(d, dict) and d.get("approved") is True
    ]

    if not approved:
        st.warning("No approved signals found.")
        return

    approved.sort(
        key=lambda d: d.get("timestamp", ""),
        reverse=True,
    )

    for decision in approved[:10]:
        st.json(decision)
