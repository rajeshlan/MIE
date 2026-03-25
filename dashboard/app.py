# dashboard/app.py

import sys
from pathlib import Path
import os

# ✅ PERMANENT FIX: Robustly add project root to sys.path
# This ensures that imports like 'execution', 'loaders', etc. work even when 
# running streamlit from inside the dashboard folder.
current_dir = Path(__file__).parent
root_dir = current_dir.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

import streamlit as st
from streamlit_autorefresh import st_autorefresh
from datetime import datetime, timezone

# --------------------------------------------------
# 🔁 LEGACY IMPORTS
# --------------------------------------------------
from views.summary import render_summary
from views.signals import render_signals
from views.confidence import render_confidence
from views.safety import render_safety
from state import load_decisions

# --------------------------------------------------
# 🧠 LOADERS
# --------------------------------------------------
from loaders.decision_loader import load_latest_decisions
from loaders.snapshot_loader import load_latest_snapshots, scan_is_fresh
from loaders.trust_loader import load_trust
from loaders.telemetry_loader import load_telemetry
from loaders.performance_loader import load_performance
from execution.state.paper_trade_store import PaperTradeStore

# --------------------------------------------------
# 🧩 SECTIONS
# --------------------------------------------------
from sections.symbol_table import render_symbol_table
from sections.telemetry import render_telemetry
from sections.trust_matrix import render_trust_matrix
from sections.confidence_trend import render_confidence_trend
from panels.opportunities import render_opportunities
from sections.decision_flow import render_decision_flow
from sections.execution_lifecycle import render_execution_lifecycle
from sections.mode_comparison import render_mode_comparison
from views.performance import render_performance

# --------------------------------------------------
# 🧠 APP CONFIG
# --------------------------------------------------
st.set_page_config(
    page_title="Market Intelligence Engine",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ✅ REFRESH: 5-second interval to stay synced with Engine output
st_autorefresh(interval=5000, key="auto_refresh")

st.title("🧠 Market Intelligence Dashboard")

# --------------------------------------------------
# 📥 LOAD STATE
# --------------------------------------------------
decisions = load_latest_decisions()
telemetry_status = load_telemetry()
trust_map = load_trust()

# --------------------------------------------------
# 🧭 TABS (PHASE-FINAL)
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
        "🧠 Decision Flow",
        "🚀 Execution",
        "📊 Performance",
        "🔴 Live Monitor",
        "⚖️ Mode Compare",
    ]
)

# --------------------------------------------------
# 📊 0: SUMMARY
# --------------------------------------------------
with tabs[0]:
    render_summary()
    st.divider()
    render_opportunities()

# --------------------------------------------------
# 📡 1: SIGNALS
# --------------------------------------------------
with tabs[1]:
    render_signals(decisions)

# --------------------------------------------------
# 📈 2: CONFIDENCE
# --------------------------------------------------
with tabs[2]:
    render_confidence(decisions)
    render_confidence_trend()

# --------------------------------------------------
# 🛑 3: SAFETY
# --------------------------------------------------
with tabs[3]:
    render_safety(decisions)

# --------------------------------------------------
# 🧠 4: TELEMETRY
# --------------------------------------------------
with tabs[4]:
    render_telemetry(telemetry_status)

# --------------------------------------------------
# 📋 5: SYMBOLS
# --------------------------------------------------
with tabs[5]:
    render_symbol_table()

# --------------------------------------------------
# 🔗 6: TRUST
# --------------------------------------------------
with tabs[6]:
    render_trust_matrix(trust_map)

# --------------------------------------------------
# 🧠 7: DECISION FLOW
# --------------------------------------------------
with tabs[7]:
    render_decision_flow()

# --------------------------------------------------
# 🚀 8: EXECUTION LIFECYCLE
# --------------------------------------------------
with tabs[8]:
    render_execution_lifecycle()

# --------------------------------------------------
# 📊 9: PERFORMANCE
# --------------------------------------------------
with tabs[9]:
    perf_mode = st.selectbox("Performance Mode", ["ALL", "REPLAY", "LIVE_DRY_RUN", "LIVE"], index=0)
    perf_dates = st.date_input("Performance Date Range", value=(), key="perf_date_range")
    
    start_date = perf_dates[0] if len(perf_dates) >= 1 else None
    end_date = perf_dates[1] if len(perf_dates) == 2 else None
    
    perf = load_performance(mode=perf_mode, start_date=start_date, end_date=end_date)
    render_performance(perf)

# --------------------------------------------------
# 🔴 10: LIVE MONITOR
# --------------------------------------------------
with tabs[10]:
    st.subheader("🔴 Live Engine Monitor (All Modes)")
    monitor_modes = st.multiselect(
        "Monitor Modes",
        ["REPLAY", "LIVE_DRY_RUN", "LIVE"],
        default=["REPLAY", "LIVE_DRY_RUN", "LIVE"],
        key="live_monitor_modes",
    )
    
    active_trades = []
    if "REPLAY" in monitor_modes:
        active_trades.extend(PaperTradeStore.get_active("REPLAY"))
    if "LIVE_DRY_RUN" in monitor_modes:
        active_trades.extend(PaperTradeStore.get_active("LIVE_DRY_RUN"))
    if "LIVE" in monitor_modes:
        active_trades.extend(PaperTradeStore.get_active("LIVE"))
    
    col1, col2 = st.columns(2)
    col1.metric("Active Trades", len(active_trades))
    col2.write(f"**Last Sync:** `{datetime.now(timezone.utc).strftime('%H:%M:%S')} UTC`")

    if active_trades:
        st.dataframe(active_trades, use_container_width=True, hide_index=True)
    else:
        st.info("No active positions found for selected modes.")

# --------------------------------------------------
# ⚖️ 11: MODE COMPARISON
# --------------------------------------------------
with tabs[11]:
    render_mode_comparison()