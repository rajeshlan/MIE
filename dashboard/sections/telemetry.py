# dashboard/sections/telemetry.py

import streamlit as st

from adapters.telemetry_metrics import (
    extract_strategy_metrics,
    extract_regime_metrics,
    extract_confidence_metrics,
    extract_shadow_metrics,
)


def render_telemetry(telemetry_status):
    """
    Renders a deep-dive into the engine's operational telemetry.
    Includes strategy activity, regime tracking, and raw data snapshots.
    """
    
    # Extract the nested telemetry dictionary
    telemetry = telemetry_status.get("telemetry")

    if not telemetry:
        st.info("📡 Telemetry data is currently empty or unavailable.")
        return

    # -----------------------------
    # 🧠 STRATEGY ACTIVITY
    # -----------------------------
    st.subheader("🧠 Strategy Activity")
    strategies = extract_strategy_metrics(telemetry)
    if strategies:
        st.table(strategies)
    else:
        st.caption("No strategy activity recorded in this window.")

    # -----------------------------
    # 🌍 REGIMES SEEN
    # -----------------------------
    st.subheader("🌍 Regimes Seen")
    regimes = extract_regime_metrics(telemetry)
    if regimes:
        st.table(regimes)
    else:
        st.caption("No market regimes detected yet.")

    # -----------------------------
    # 📈 CONFIDENCE
    # -----------------------------
    st.subheader("📈 Confidence Summary")
    confidence = extract_confidence_metrics(telemetry)
    if confidence:
        st.json(confidence)
    else:
        st.caption("No confidence samples processed yet.")

    # -----------------------------
    # 👻 SHADOW HEALTH
    # -----------------------------
    st.subheader("👻 Shadow Health")
    shadow = extract_shadow_metrics(telemetry)
    
    # Display shadow health in a clean metric row
    col1, col2 = st.columns(2)
    col1.metric("Shadow Entries", shadow.get("entries", 0))
    col2.metric("Sync Status", "ACTIVE" if shadow.get("entries", 0) > 0 else "IDLE")

    st.divider()

    # --------------------------------------------------
    # 📡 RAW TELEMETRY SNAPSHOT (DEBUG MODE)
    # --------------------------------------------------
    # ✅ FIX: Provides transparency for engine developers
    st.subheader("📡 Raw Telemetry Snapshot")
    with st.expander("View Full JSON Payload"):
        st.json(telemetry)
