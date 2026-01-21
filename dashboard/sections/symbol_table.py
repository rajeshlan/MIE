import pandas as pd
import streamlit as st

def render_symbol_table(snapshots):
    if not snapshots:
        st.info("No snapshots available")
        return

    rows = []
    for s in snapshots:
        rows.append({
            "Symbol": s.get("symbol"),
            "Verdict": s.get("verdict"),
            "Confidence": s.get("confidence"),
            "Grade": s.get("setup_grade"),
            "Regime": s.get("regime"),
            "Strategy": s.get("strategy"),
            "Reason": " | ".join(s.get("notes", []))
        })

    df = pd.DataFrame(rows)

    st.subheader("📊 Symbol Decisions (Latest)")
    st.dataframe(df, width="stretch")
