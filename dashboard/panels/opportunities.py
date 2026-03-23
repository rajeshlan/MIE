#dashboard/panels/opportunities.py

import json
from pathlib import Path
import streamlit as st
from dashboard.loaders.decision_loader import load_latest_decisions

DATA_PATH = Path("dashboard/data/ranked_opportunities.json")

def render_opportunities():
    st.subheader("🏆 Top Ranked Opportunities")

    ranked = []
    decisions = load_latest_decisions(limit=300)
    approved = [d for d in decisions if d.get("approved") is True]
    if approved:
        approved.sort(
            key=lambda d: float(d.get("rank_score") or d.get("confidence") or 0.0),
            reverse=True,
        )
        ranked = approved[:10]
    elif DATA_PATH.exists():
        with open(DATA_PATH, "r") as f:
            ranked = json.load(f)

    if not ranked:
        st.warning("No valid opportunities after trust & risk filtering.")
        return

    for i, r in enumerate(ranked[:5], start=1):
        cols = st.columns([2, 2, 2, 2, 2, 2])

        cols[0].markdown(f"**{i}. {r['symbol']}**")
        score = r.get("rank_score", r.get("score", 0))
        cols[1].markdown(f"Score: `{float(score):.3f}`")
        cols[2].markdown(f"Conf: `{r.get('confidence', 0)}`")
        cols[3].markdown(f"Trust: `{r.get('trust')}`")
        cols[4].markdown(f"Regime: `{r.get('regime')}`")

        tag = "🧪 Synthetic" if r.get("synthetic") else "Live"
        cols[5].markdown(tag)
