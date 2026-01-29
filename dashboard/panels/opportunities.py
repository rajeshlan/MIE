#dashboard/panels/opportunities.py

import json
from pathlib import Path
import streamlit as st

DATA_PATH = Path("dashboard/data/ranked_opportunities.json")

def render_opportunities():
    st.subheader("🏆 Top Ranked Opportunities")

    if not DATA_PATH.exists():
        st.info("No opportunity data available yet.")
        return

    with open(DATA_PATH, "r") as f:
        ranked = json.load(f)

    if not ranked:
        st.warning("No valid opportunities after trust & risk filtering.")
        return

    for i, r in enumerate(ranked[:5], start=1):
        cols = st.columns([2, 2, 2, 2, 2, 2])

        cols[0].markdown(f"**{i}. {r['symbol']}**")
        cols[1].markdown(f"Score: `{r.get('score', 0):.3f}`")
        cols[2].markdown(f"Conf: `{r.get('confidence', 0)}`")
        cols[3].markdown(f"Trust: `{r.get('trust')}`")
        cols[4].markdown(f"Regime: `{r.get('regime')}`")

        tag = "🧪 Synthetic" if r.get("synthetic") else "Live"
        cols[5].markdown(tag)
