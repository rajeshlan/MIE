# dashboard/views/signals.py

import streamlit as st
import pandas as pd

from utils.dataframe_display import arrow_safe_dataframe


def render_signals(decisions: list[dict]) -> None:
    st.subheader("📡 Signals")

    if not decisions:
        st.info(
            "📭 No signals generated yet.\n\n"
            "Signals only appear when ALL gates pass:\n"
            "• Regime validity\n"
            "• Risk approval\n"
            "• Cooldowns cleared\n\n"
            "Silence = protection."
        )
        return

    approved = [
        d for d in decisions
        if isinstance(d, dict) and d.get("approved") is True
    ]

    if not approved:
        st.info(
            "No approved signals.\n\n"
            "Signals are being evaluated, but none passed all gates yet."
        )
        return

    approved.sort(
        key=lambda d: d.get("timestamp", ""),
        reverse=True,
    )

    df = pd.DataFrame(approved[:200])
    if df.empty:
        st.info("No approved signals to display.")
        return

    preferred = [
        "timestamp",
        "symbol",
        "mode",
        "signal",
        "strategy",
        "confidence",
        "flow_score",
        "setup_grade",
        "ict_mss",
        "lifecycle_state",
        "reason",
    ]
    cols = [c for c in preferred if c in df.columns]
    view = df[cols].copy()
    view = arrow_safe_dataframe(view)
    st.dataframe(view, width="stretch", height=460, hide_index=True)

    with st.expander("Latest Raw Approved Decisions"):
        for decision in approved[:10]:
            st.json(decision)
