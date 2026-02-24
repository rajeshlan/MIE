import streamlit as st
import pandas as pd

from dashboard.loaders.decision_log_loader import load_decision_log
from loaders.telemetry_loader import load_telemetry


def render_decision_flow():
    """
    Institutional decision audit:
    - Structured journal (authoritative)
    - Telemetry fallback
    """

    st.subheader("🧠 Decision Flow — Full Audit Trail")

    # --------------------------------------------------
    # 🔍 PRIMARY: Decision Journal (Structured)
    # --------------------------------------------------
    decisions = load_decision_log()

    if decisions:
        st.markdown("### 🔬 Structured Decision Journal (Latest 50)")

        for d in reversed(decisions[-50:]):
            label = (
                f"{d.get('symbol')} | "
                f"{d.get('verdict')} | "
                f"{d.get('confidence')}"
            )

            with st.expander(label):
                st.json(d)

        st.divider()

    # --------------------------------------------------
    # 📊 SECONDARY: Telemetry Snapshot View
    # --------------------------------------------------
    telemetry = load_telemetry()

    if not telemetry or "decisions" not in telemetry:
        if not decisions:
            st.info("No decision history recorded yet.")
        return

    telemetry_decisions = telemetry["decisions"]

    if not telemetry_decisions:
        return

    st.markdown("### 📊 Telemetry Decision Snapshot")

    df = pd.DataFrame(telemetry_decisions)

    if "timestamp" in df.columns:
        df = df.sort_values("timestamp", ascending=False)

    st.dataframe(
        df,
        use_container_width=True,
        height=500,
    )
