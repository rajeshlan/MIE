import streamlit as st

from dashboard.loaders.performance_loader import load_performance


def render_mode_comparison():
    st.subheader("Mode Comparison: Replay vs Demo Dry Run")
    replay = load_performance(mode="REPLAY")
    demo = load_performance(mode="LIVE_DRY_RUN")

    replay_trades = replay.get("total_trades", 0) or 0
    demo_trades = demo.get("total_trades", 0) or 0

    c1, c2, c3 = st.columns(3)
    c1.metric("Replay Win Rate", f"{replay['win_rate']}%")
    c2.metric("Demo Win Rate", f"{demo['win_rate']}%")
    win_drift = (demo["win_rate"] - replay["win_rate"]) if demo_trades > 0 else None
    c3.metric("Win Rate Drift", f"{round(win_drift, 2)}%" if win_drift is not None else "N/A (no demo trades)")

    d1, d2, d3 = st.columns(3)
    d1.metric("Replay PnL", replay["total_pnl"])
    d2.metric("Demo PnL", demo["total_pnl"])
    pnl_drift = (demo["total_pnl"] - replay["total_pnl"]) if demo_trades > 0 else None
    d3.metric("PnL Drift", f"{round(pnl_drift, 4)}" if pnl_drift is not None else "N/A (no demo trades)")
