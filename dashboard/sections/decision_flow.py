import streamlit as st
import pandas as pd

from utils.dataframe_display import arrow_safe_dataframe
from dashboard.loaders.decision_log_loader import load_decision_log
from dashboard.loaders.decision_loader import load_latest_decisions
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
        arrow_safe_dataframe(df),
        width='stretch',
        height=500,
    )

    st.markdown("### Traceability Matrix (Normalized)")
    latest = load_latest_decisions(limit=200)
    if latest:
        trace_df = pd.DataFrame(latest)
        preferred_cols = [
            "timestamp",
            "symbol",
            "mode",
            "signal",
            "confidence",
            "flow_score",
            "ict_mss",
            "verdict",
            "approved",
            "lifecycle_state",
            "reason",
            "trust_reason",
            "wait_reason",
        ]
        cols = [c for c in preferred_cols if c in trace_df.columns]
        st.dataframe(
            arrow_safe_dataframe(trace_df[cols]),
            width="stretch",
            height=420,
            hide_index=True,
        )
