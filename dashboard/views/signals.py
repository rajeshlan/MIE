# dashboard/views/signals.py

import streamlit as st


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

    for decision in approved[:10]:
        st.json(decision)
