import streamlit as st

def render_safety(decisions):
    st.subheader("🛑 Safety Status")

    pauses = sum(1 for d in decisions if d.get("paused"))
    daily_hits = sum(1 for d in decisions if d.get("daily_loss_hit"))
    streak_hits = sum(1 for d in decisions if d.get("consecutive_loss_hit"))

    col1, col2, col3 = st.columns(3)
    col1.metric("Pauses", pauses)
    col2.metric("Daily Loss Hit", daily_hits)
    col3.metric("Consecutive Loss Hit", streak_hits)
