import streamlit as st

def render_telemetry(telemetry):
    st.subheader("📈 Signal Telemetry")

    cols = st.columns(3)

    with cols[0]:
        st.metric("Regimes Seen", len(telemetry.get("regimes", {})))

    with cols[1]:
        st.metric("Strategies Tried", len(telemetry.get("strategy_attempts", {})))

    with cols[2]:
        st.metric(
            "Signals Passed",
            sum(telemetry.get("strategy_success", {}).values())
        )
