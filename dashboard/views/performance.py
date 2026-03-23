# dashboard/views/performance.py

import streamlit as st
import pandas as pd


def render_performance(perf: dict):
    """
    Renders the performance summary, equity curve, and historical trade log.
    
    ✔ Metrics Dashboard (Top Row)
    ✔ Interactive Equity Curve (Cumulative PnL)
    ✔ Sorted Trade Ledger
    """

    st.subheader("📊 Performance Summary")

    # ==================================================
    # 📈 1. TOP-LEVEL METRICS
    # ==================================================
    # Use columns to prevent vertical stacking and save screen real estate
    col1, col2, col3 = st.columns(3)
    col4, col5, col6 = st.columns(3)

    col1.metric("Total Trades", perf.get("total", 0))
    col2.metric("Wins ✅", perf.get("wins", 0))
    col3.metric("Losses ❌", perf.get("losses", 0))
    
    # Add a fallback for win_rate calculation to avoid division errors
    win_rate = perf.get("win_rate", 0)
    col4.metric("Win Rate", f"{win_rate}%")
    
    col5.metric("Total PnL", f"${perf.get('total_pnl', 0.0):.2f}")
    col6.metric("Avg PnL", f"${perf.get('avg_pnl', 0.0):.2f}")

    # ==================================================
    # 📉 2. EQUITY CURVE (VISUALIZATION)
    # ==================================================
    if not perf.get("trades"):
        st.divider()
        st.info("No closed trades recorded yet. Open positions are tracked in the Execution tab.")
        return

    # Convert to DataFrame and sanitize
    df = pd.DataFrame(perf["trades"])

    # Hardening: Ensure PnL is numeric for calculation
    df["pnl"] = pd.to_numeric(df["pnl"], errors="coerce").fillna(0.0)
    
    # Calculate Running Equity (Cumulative PnL)
    df["cumulative_pnl"] = df["pnl"].cumsum()

    st.divider()
    st.subheader("📈 Equity Curve")
    
    # Render the chart using the cumulative PnL column
    st.line_chart(
        df, 
        y="cumulative_pnl", 
        width='stretch',
        color="#29b5e8"
    )

    # ==================================================
    # 🧾 3. CLOSED TRADES (LEDGER)
    # ==================================================
    st.divider()
    st.subheader("🧾 Closed Trades")
    
    # Sort by closure date (most recent first)
    if "closed_at" in df.columns:
        df = df.sort_values("closed_at", ascending=False)

    # Filter columns for display to keep it clean
    display_cols = ["symbol", "side", "entry", "exit", "pnl", "closed_at"]
    existing_display_cols = [c for c in display_cols if c in df.columns]

    st.dataframe(
        df[existing_display_cols] if existing_display_cols else df,
        width='stretch',
        hide_index=True
    )
