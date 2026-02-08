# dashboard/views/summary.py

import streamlit as st
import pandas as pd

from state import load_symbol_scan

# 🔍 SCAN SNAPSHOT LOADER (READ-ONLY)
from loaders.scan_snapshot_loader import load_scan_snapshot


def render_summary():
    """
    Renders the multi-symbol scan table.
    Shows APPROVE + BLOCK decisions clearly.
    Hides meaningless SKIP rows.

    Engine status is rendered ONLY from telemetry.
    """

    # ==================================================
    # 🔒 ENGINE STATUS — TELEMETRY ONLY (NO GUESSING)
    # ==================================================
    from loaders.telemetry_loader import load_telemetry

    telemetry_status = load_telemetry()

    if telemetry_status.get("status") == "GREEN":
        st.success("🟢 Engine healthy — telemetry verified")
    else:
        st.error(
            f"🔴 Engine issue — {telemetry_status.get('reason', 'unknown')}"
        )

    # Extract telemetry payload for downstream use
    telemetry = telemetry_status.get("telemetry")

    # Guard: telemetry may not exist yet
    if not telemetry:
        st.info("Telemetry not available yet.")
        # We still allow scan rendering below
        # (telemetry governs engine status only)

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
                snapshot_df,
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No symbols evaluated in last scan.")

    st.divider()

    # ==================================================
    # LOAD SCAN DATA (DECISION VIEW)
    # ==================================================
    data = load_symbol_scan()

    if not data:
        st.info("No scan data yet.")
        return

    df = pd.DataFrame(data)

    if df.empty:
        st.info("No scan data yet.")
        return

    # --------------------------------------------------
    # PHASE-34 — SHOW ONLY MEANINGFUL DECISIONS
    # --------------------------------------------------
    df = df[df["verdict"].isin(["APPROVE", "BLOCK"])]

    # ===============================
    # SYMBOL COMPLETENESS (SCAN-BASED)
    # ===============================
    seen_symbols = set()
    if not df.empty and "symbol" in df.columns:
        seen_symbols = set(df["symbol"].unique())

    all_symbols = set(d.get("symbol") for d in data if d.get("symbol"))

    missing = []
    for sym in all_symbols - seen_symbols:
        missing.append(
            {
                "symbol": sym,
                "verdict": "IDLE",
                "confidence": None,
                "setup_grade": None,
                "regime": None,
                "reason": "No actionable signal",
            }
        )

    if missing:
        df = pd.concat([df, pd.DataFrame(missing)], ignore_index=True)

    # ==================================================
    # SORT & DISPLAY
    # ==================================================
    df = df.sort_values("confidence", ascending=False)

    df["confidence"] = pd.to_numeric(
        df["confidence"], errors="coerce"
    ).round(3)

    df["reason"] = df["reason"].fillna("—")

    st.dataframe(
        df[
            [
                "symbol",
                "verdict",
                "confidence",
                "setup_grade",
                "regime",
                "reason",
            ]
        ],
        width="stretch",
    )
