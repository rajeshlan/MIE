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

    st.line_chart(confidences)
