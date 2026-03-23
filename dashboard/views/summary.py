# dashboard/views/summary.py

import streamlit as st
import pandas as pd

from utils.dataframe_display import arrow_safe_dataframe
from state import load_symbol_scan
from dashboard.loaders.decision_loader import load_latest_decisions
# 🔍 SCAN SNAPSHOT LOADER (READ-ONLY)
from loaders.scan_snapshot_loader import load_scan_snapshot
# 📦 LIVE TRADE LOADER
from execution.state.paper_trade_store import PaperTradeStore

def render_summary():
    """
    Renders the multi-symbol scan table and active trade status.
    Shows APPROVE + BLOCK decisions clearly.
    Hides meaningless SKIP rows.
    """

    # ==================================================
    # 🔒 ENGINE STATUS — TELEMETRY ONLY
    # ==================================================
    from loaders.telemetry_loader import load_telemetry

    telemetry_status = load_telemetry()

    if telemetry_status.get("status") == "GREEN":
        st.success("🟢 Engine healthy — telemetry verified")
    else:
        st.error(
            f"🔴 Engine issue — {telemetry_status.get('reason', 'unknown')}"
        )

    telemetry = telemetry_status.get("telemetry")

    if not telemetry:
        st.info("Telemetry not available yet.")

    st.subheader("🧠 Multi-Symbol Scan")

    # ==================================================
    # 🔍 LAST SCAN SNAPSHOT (READ-ONLY)
    # ==================================================
    snapshot = load_scan_snapshot()

    if snapshot:
        st.subheader("🔍 Last Scan (Read-Only)")
        st.caption(
            f"Scan time: {snapshot.get('timestamp')} | "
            f"Mode: {snapshot.get('mode')}"
        )

        rows = snapshot.get("symbols", [])
        if rows:
            snapshot_df = pd.DataFrame(rows)
            if "confidence" in snapshot_df.columns:
                snapshot_df["confidence"] = pd.to_numeric(
                    snapshot_df["confidence"], errors="coerce"
                )

            st.dataframe(
                arrow_safe_dataframe(snapshot_df),
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("No symbols evaluated in last scan.")

    st.divider()

    # ==================================================
    # 📊 SCAN DATA (DECISION VIEW)
    # ==================================================
    data = load_symbol_scan() or []
    decision_data = load_latest_decisions(limit=300) or []
    data = [*data, *decision_data]

    if data:
        df = pd.DataFrame(data)
        if not df.empty:
            # PHASE-34 — SHOW ONLY MEANINGFUL DECISIONS
            if "verdict" in df.columns:
                df = df[df["verdict"].isin(["APPROVE", "BLOCK", "IDLE", "REJECT", "WAIT"])]

            # SYMBOL COMPLETENESS
            seen_symbols = set(df["symbol"].unique()) if "symbol" in df.columns else set()
            all_symbols = set(d.get("symbol") for d in data if d.get("symbol"))

            missing = []
            for sym in all_symbols - seen_symbols:
                missing.append({
                    "symbol": sym,
                    "verdict": "IDLE",
                    "confidence": 0.0,
                    "setup_grade": None,
                    "regime": None,
                    "reason": "No actionable signal",
                })

            # ✅ FIX: SAFE CONCATENATION
            missing_df = pd.DataFrame(missing)
            if not missing_df.empty:
                df = pd.concat([df, missing_df], ignore_index=True)

            # SORT & DISPLAY
            if "confidence" in df.columns:
                df["confidence"] = pd.to_numeric(df["confidence"], errors="coerce").fillna(0.0)
                df = df.sort_values("confidence", ascending=False)
                df["confidence"] = df["confidence"].round(3)
            
            if "reason" in df.columns:
                df["reason"] = df["reason"].fillna("—")

            display_cols = ["symbol", "verdict", "confidence", "setup_grade", "regime", "reason"]
            actual_cols = [c for c in display_cols if c in df.columns]
            
            st.dataframe(
                arrow_safe_dataframe(df[actual_cols]),
                width="stretch",
                hide_index=True
            )
    else:
        st.info("No scan data yet.")

    st.divider()

    # ==================================================
    # 🟢 ACTIVE TRADES (LIVE)
    # ==================================================
    st.subheader("🟢 Active Trades (Replay / Dry Run / Live)")
    
    # Aggregating trades from all paper/live environments
    trades = [
        *PaperTradeStore.get_active("REPLAY"),
        *PaperTradeStore.get_active("LIVE_DRY_RUN"),
        *PaperTradeStore.get_active("LIVE"),
    ]

    if trades:
        trades_df = pd.DataFrame(trades)
        
        # UI Polish: Order columns by financial priority
        cols_to_show = ["symbol", "side", "entry", "stop", "target", "position_size", "notional_value"]
        existing_cols = [c for c in cols_to_show if c in trades_df.columns]
        
        display_trades = trades_df[existing_cols] if existing_cols else trades_df
        
        st.dataframe(
            arrow_safe_dataframe(display_trades),
            width="stretch",
            hide_index=True
        )
    else:
        st.info("No active trades across REPLAY/LIVE_DRY_RUN/LIVE.")