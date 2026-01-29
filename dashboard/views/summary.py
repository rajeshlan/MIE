# dashboard/views/summary.py

import streamlit as st
import pandas as pd

from state import load_symbol_scan
from dashboard.loaders.engine_status import get_engine_status


def render_summary():
    """
    Renders the multi-symbol scan table.
    Shows APPROVE + BLOCK decisions clearly.
    Hides meaningless SKIP rows.
    """

    st.subheader("🧠 Multi-Symbol Scan")

    # ======================================
    # REAL ENGINE STATUS (NO HARDCODED TEXT)
    # ======================================
    status = get_engine_status()

    if status["alive"]:
        st.success(
            f"🟢 Engine RUNNING | Phase {status['phase']} | "
            f"Last heartbeat {int(status['age'])}s ago"
        )
    else:
        st.error(
            f"🔴 Engine STOPPED — {status['reason']}"
        )

    st.divider()

    # ======================================
    # LOAD SCAN DATA
    # ======================================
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

    # Symbols that appeared in scan data but produced no actionable rows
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

    # ======================================
    # SORT & DISPLAY
    # ======================================
    df = df.sort_values("confidence", ascending=False)

    # 🔧 SAFE NUMERIC COERCION (EXACT FIX)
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
