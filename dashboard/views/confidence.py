# dashboard/views/confidence.py

import streamlit as st


def render_confidence(decisions):
    st.subheader("📈 Confidence Analysis")

    confidences = [
        d.get("confidence")
        for d in decisions
        if d.get("confidence") is not None
    ]

    if not confidences:
        st.info("No confidence data available.")
        return

    if len(confidences) < 3:
        st.info(
            "📈 Confidence tracking initialized.\n\n"
            "Confidence stabilizes over time as signals are evaluated.\n"
            "Flat lines or zeros are expected in early phases."
        )

    if all(c == confidences[0] for c in confidences):
        st.caption(
            "Confidence is stable and flat. "
            "This indicates no learning pressure or unsafe drift."
        )

    st.line_chart(confidences)
