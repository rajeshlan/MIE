import pandas as pd
import streamlit as st

def render_trust_matrix(trust_map):
    if not trust_map:
        st.info("No trust data yet")
        return

    rows = []
    for key, stats in trust_map.items():
        if "|" not in key:
            continue

        strategy, regime = key.split("|", 1)

        rows.append({
            "Strategy": strategy,
            "Regime": regime,
            "Samples": stats["count"],
            "Wins": stats["wins"],
            "Trust": round(stats["trust"], 3)
        })

    df = pd.DataFrame(rows)
    st.subheader("🧠 Strategy × Regime Trust")
    st.dataframe(df, width="stretch")
