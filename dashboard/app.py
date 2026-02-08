# dashboard/app.py

import streamlit as st
from datetime import datetime, timezone

# --------------------------------------------------
# 🔁 LEGACY IMPORTS (KEEP)
# --------------------------------------------------
from views.summary import render_summary
from views.signals import render_signals
from views.confidence import render_confidence
from views.safety import render_safety
from state import load_decisions  # kept for backward compatibility

# --------------------------------------------------
# 🧠 NEW DECISION LOADER (PHASE-34)
# --------------------------------------------------
from loaders.decision_loader import load_latest_decisions

# --------------------------------------------------
# 🧠 WIRED LOADERS
# --------------------------------------------------
from loaders.snapshot_loader import load_latest_snapshots, scan_is_fresh
from loaders.trust_loader import load_trust
from loaders.telemetry_loader import load_telemetry  # AUTHORITATIVE

# --------------------------------------------------
# 🧩 SECTIONS
# --------------------------------------------------
from sections.symbol_table import render_symbol_table
from sections.telemetry import render_telemetry
from sections.trust_matrix import render_trust_matrix
from sections.confidence_trend import render_confidence_trend  # ✅ NEW

# --------------------------------------------------
# 🏆 PHASE-41 — OPPORTUNITIES PANEL
# --------------------------------------------------
from panels.opportunities import render_opportunities


# --------------------------------------------------
# 🧠 APP CONFIG
# --------------------------------------------------
st.set_page_config(
    page_title="Market Intelligence Engine",
    layout="wide",
)

st.title("🧠 Market Intelligence Dashboard")

# --------------------------------------------------
# 📥 PHASE-34 — LOAD NORMALIZED DECISIONS
# --------------------------------------------------
decisions = load_latest_decisions()

# --------------------------------------------------
# 📥 TELEMETRY STATUS (SINGLE SOURCE)
# --------------------------------------------------
telemetry_status = load_telemetry()

# --------------------------------------------------
# 📥 OTHER STATE
# --------------------------------------------------
trust_map = load_trust()

# --------------------------------------------------
# 🧭 TABS
# --------------------------------------------------
tabs = st.tabs(
    [
        "📊 Summary",
        "📡 Signals",
        "📈 Confidence",
        "🛑 Safety",
        "🧠 Telemetry",
        "📋 Symbols",
        "🔗 Trust",
    ]
)

# --------------------------------------------------
# 📊 SUMMARY (ONLY PLACE FOR ENGINE STATUS)
# --------------------------------------------------
with tabs[0]:
    render_summary()
    st.divider()
    render_opportunities()

# --------------------------------------------------
# 📡 SIGNALS
# --------------------------------------------------
with tabs[1]:
    render_signals(decisions)

# --------------------------------------------------
# 📈 CONFIDENCE
# --------------------------------------------------
with tabs[2]:
    render_confidence(decisions)
    render_confidence_trend()  # ✅ WIRED HERE

# --------------------------------------------------
# 🛑 SAFETY
# --------------------------------------------------
with tabs[3]:
    render_safety(decisions)

# --------------------------------------------------
# 🧠 TELEMETRY (STATUS OBJECT PASSED)
# --------------------------------------------------
with tabs[4]:
    render_telemetry(telemetry_status)

# --------------------------------------------------
# 📋 SYMBOLS
# --------------------------------------------------
with tabs[5]:
    render_symbol_table()

# --------------------------------------------------
# 🔗 TRUST
# --------------------------------------------------
with tabs[6]:
    render_trust_matrix(trust_map)
