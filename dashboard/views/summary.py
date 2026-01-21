# dashboard/views/summary.py

import streamlit as st
import pandas as pd
from state import load_symbol_scan


def render_summary():
    """
    Renders the multi-symbol scan table.
    Shows APPROVE + BLOCK decisions clearly.
    Hides meaningless SKIP rows.
    """

    st.subheader("🧠 Multi-Symbol Scan")

    data = load_symbol_scan()

    if not data:
        st.info("No scan data yet.")
        return

    df = pd.DataFrame(data)

    if df.empty:
        st.info("No scan data yet.")
        return

    # --------------------------------------------------
    # ✅ PHASE-34 FIX
    # Show only meaningful decisions
    # --------------------------------------------------
    df = df[df["verdict"].isin(["APPROVE", "BLOCK"])]

    if df.empty:
        st.info("No actionable or blocked decisions yet.")
        return

    # Sort by confidence (highest first)
    df = df.sort_values("confidence", ascending=False)

    # Ensure clean display values
    df["confidence"] = df["confidence"].round(3)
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
        use_container_width=True,
    )
