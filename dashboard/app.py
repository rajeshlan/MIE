# dashboard/app.py

import streamlit as st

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
# 🧠 NEW WIRED LOADERS (KEEP)
# --------------------------------------------------
from loaders.snapshot_loader import load_latest_snapshots
from loaders.telemetry_loader import load_telemetry
from loaders.trust_loader import load_trust

# --------------------------------------------------
# 🧩 NEW SECTIONS (KEEP)
# --------------------------------------------------
from sections.symbol_table import render_symbol_table
from sections.telemetry import render_telemetry
from sections.trust_matrix import render_trust_matrix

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
# 📥 PHASE-34 — LOAD NORMALIZED DECISIONS (AUTHORITATIVE)
# --------------------------------------------------
decisions = load_latest_decisions()

# --------------------------------------------------
# 📥 OTHER STATE (UNCHANGED)
# --------------------------------------------------
snapshots = load_latest_snapshots()
telemetry = load_telemetry()
trust_map = load_trust()

# --------------------------------------------------
# 🧭 TABS (UNCHANGED STRUCTURE)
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
# 📊 SUMMARY TAB (TEMP — SAFE, MINIMAL)
# --------------------------------------------------
with tabs[0]:
    st.subheader("Latest Decisions")

    if not decisions:
        st.info("No decisions logged yet.")
    else:
        st.dataframe(decisions, use_container_width=True)

    # --------------------------------------------------
    # 🏆 PHASE-41 — OPPORTUNITIES
    # --------------------------------------------------
    st.divider()
    render_opportunities()

# --------------------------------------------------
# 📡 LEGACY TABS (USE NORMALIZED DECISIONS)
# --------------------------------------------------
with tabs[1]:
    render_signals(decisions)

with tabs[2]:
    render_confidence(decisions)

with tabs[3]:
    render_safety(decisions)

# --------------------------------------------------
# 🧠 NEW WIRED SECTIONS
# --------------------------------------------------
with tabs[4]:
    render_telemetry(telemetry)

with tabs[5]:
    render_symbol_table(snapshots)

with tabs[6]:
    render_trust_matrix(trust_map)
