# dashboard/sections/telemetry.py

import streamlit as st


def render_telemetry(telemetry):
    st.subheader("📈 Signal Telemetry")

    st.info(
        "📊 Telemetry tracks signal attempts and regime detections.\n\n"
        "Zero values mean:\n"
        "• No unsafe signals attempted\n"
        "• No forced evaluations\n\n"
        "This is correct behavior for a defensive engine."
    )

    if not telemetry:
        st.info("Telemetry not available yet.")
        return

    cols = st.columns(3)

    with cols[0]:
        st.metric("Regimes Seen", len(telemetry.get("regimes", {})))

    with cols[1]:
        st.metric(
            "Strategies Tried",
            len(telemetry.get("strategy_attempts", {})),
        )

    with cols[2]:
        st.metric(
            "Signals Passed",
            sum(telemetry.get("strategy_success", {}).values()),
        )
