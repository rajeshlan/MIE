# dashboard/sections/telemetry.py

import streamlit as st

from adapters.telemetry_metrics import (
    extract_strategy_metrics,
    extract_regime_metrics,
    extract_confidence_metrics,
    extract_shadow_metrics,
)


def render_telemetry(telemetry_status):
    telemetry = telemetry_status["telemetry"]

    if not telemetry:
        st.info("Telemetry not available yet.")
        return

    # -----------------------------
    # 🧠 STRATEGY ACTIVITY
    # -----------------------------
    st.subheader("🧠 Strategy Activity")
    strategies = extract_strategy_metrics(telemetry)
    if strategies:
        st.table(strategies)
    else:
        st.caption("No strategy activity recorded")

    # -----------------------------
    # 🌍 REGIMES SEEN
    # -----------------------------
    st.subheader("🌍 Regimes Seen")
    regimes = extract_regime_metrics(telemetry)
    if regimes:
        st.table(regimes)
    else:
        st.caption("No regimes detected")

    # -----------------------------
    # 📈 CONFIDENCE
    # -----------------------------
    st.subheader("📈 Confidence Summary")
    confidence = extract_confidence_metrics(telemetry)
    if confidence:
        st.json(confidence)
    else:
        st.caption("No confidence samples yet")

    # -----------------------------
    # 👻 SHADOW HEALTH
    # -----------------------------
    st.subheader("👻 Shadow Health")
    shadow = extract_shadow_metrics(telemetry)
    st.metric("Shadow Entries", shadow["entries"])
