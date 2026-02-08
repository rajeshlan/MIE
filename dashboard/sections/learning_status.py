import streamlit as st

def render_learning_status(learning_enabled: bool, reason: str):
    if learning_enabled:
        st.success("🔓 Learning Enabled")
    else:
        st.warning(f"🔒 Learning Locked — {reason}")
