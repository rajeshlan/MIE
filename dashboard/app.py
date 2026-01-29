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
# 🧠 NEW WIRED LOADERS (KEEP)
# --------------------------------------------------
from loaders.snapshot_loader import load_latest_snapshots, scan_is_fresh
from loaders.telemetry_loader import load_telemetry
from loaders.trust_loader import load_trust

# --------------------------------------------------
# ❤️ ENGINE STATUS (AUTHORITATIVE)
# --------------------------------------------------
from loaders.engine_status import get_engine_status

# --------------------------------------------------
# ❤️ ENGINE STATUS RESOLVER (AUTHORITATIVE LOGIC)
# --------------------------------------------------
from state import resolve_engine_status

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
# 🔒 ENGINE STATUS (HONEST, HEARTBEAT-BASED)
# --------------------------------------------------
engine_heartbeat = get_engine_status()
engine = resolve_engine_status(engine_heartbeat)

if engine["state"] == "RUNNING":
    st.success(f"🟢 Engine running · last scan {int(engine['age'])}s ago")
elif engine["state"] == "STALE":
    st.warning(f"🟡 Engine stale · last scan {int(engine['age'])}s ago")
else:
    st.error("🔴 Engine DEAD — no recent heartbeat")

# --------------------------------------------------
# 📥 LOAD SCAN SNAPSHOTS (ACTIVITY ONLY)
# --------------------------------------------------
snapshots = load_latest_snapshots()

latest_scan_ts = None
if snapshots:
    ts = snapshots[-1].get("timestamp")
    if ts:
        try:
            latest_scan_ts = datetime.fromisoformat(ts).replace(
                tzinfo=timezone.utc
            )
        except Exception:
            latest_scan_ts = None

# --------------------------------------------------
# 🟡 IDLE vs 🟢 ACTIVE (NON-FATAL, SCAN-AWARE)
# --------------------------------------------------
if engine["state"] == "RUNNING":
    if not scan_is_fresh(latest_scan_ts):
        st.info("🟡 Engine idle — no valid setups (expected)")
    else:
        st.success("🟢 Engine active — scanning markets")

# --------------------------------------------------
# 📥 PHASE-34 — LOAD NORMALIZED DECISIONS (AUTHORITATIVE)
# --------------------------------------------------
decisions = load_latest_decisions()

# --------------------------------------------------
# 📥 OTHER STATE
# --------------------------------------------------
telemetry = load_telemetry()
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
# 📊 SUMMARY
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

# --------------------------------------------------
# 🛑 SAFETY
# --------------------------------------------------
with tabs[3]:
    render_safety(decisions)

# --------------------------------------------------
# 🧠 TELEMETRY
# --------------------------------------------------
with tabs[4]:
    render_telemetry(telemetry)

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
