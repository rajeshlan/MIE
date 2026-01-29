# dashboard/sections/trust_matrix.py

import pandas as pd
import streamlit as st


def render_trust_matrix(trust_map):
    st.caption(
        "Trust values are read-only.\n"
        "No mutation occurs until learning readiness is true."
    )

    if not trust_map:
        st.info(
            "🔒 Trust is read-only and locked.\n\n"
            "Trust values appear only after:\n"
            "• Closed trades exist\n"
            "• Learning readiness is true\n"
            "• Shadow learning passes audits\n\n"
            "No mutation occurs before that."
        )
        return

    rows = []
    for key, stats in trust_map.items():
        if "|" not in key:
            continue

        strategy, regime = key.split("|", 1)

        rows.append(
            {
                "Strategy": strategy,
                "Regime": regime,
                "Samples": stats["count"],
                "Wins": stats["wins"],
                "Trust": round(stats["trust"], 3),
            }
        )

    df = pd.DataFrame(rows)
    st.subheader("🧠 Strategy × Regime Trust")
    st.dataframe(df, width="stretch")
