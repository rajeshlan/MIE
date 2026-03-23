import pandas as pd
import streamlit as st

def render_performance_breakdown(df):
    if df.empty:
        st.warning("No trade data available for performance breakdown.")
        return

    # 🛠️ Data Preparation
    df["closed_at"] = pd.to_datetime(df["closed_at"])
    df["date"] = df["closed_at"].dt.date
    
    # 📈 1. Equity Curve (Cumulative PnL)
    # This is more intuitive than daily spikes for long-term tracking
    df_sorted = df.sort_values("closed_at")
    df_sorted["cumulative_pnl"] = df_sorted["pnl"].cumsum()

    st.subheader("🚀 Equity Curve")
    st.line_chart(df_sorted.set_index("closed_at")["cumulative_pnl"])

    # 📅 2. Daily PnL
    daily = df.groupby("date")["pnl"].sum()
    
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("📅 Daily PnL")
        st.line_chart(daily)
    
    with col2:
        total_pnl = df["pnl"].sum()
        st.metric("Total Net PnL", f"${total_pnl:,.2f}", delta=f"{daily.iloc[-1]:.2f} (Today)")

    # 📊 3. Weekly PnL
    # FIX: Convert Period back to timestamp so Streamlit can render it correctly
    weekly_resampled = df.set_index("closed_at")["pnl"].resample("W").sum()
    
    st.subheader("📊 Weekly PnL")
    st.bar_chart(weekly_resampled)

    # 📋 4. Stats Summary Table
    with st.expander("View Raw Performance Data"):
        st.dataframe(df[["symbol", "strategy", "side", "pnl", "closed_at"]], width='stretch')
