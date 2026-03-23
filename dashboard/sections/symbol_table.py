# dashboard/sections/symbol_table.py

import pandas as pd
import streamlit as st
from loaders.symbols_loader import load_symbols
from utils.dataframe_display import arrow_safe_dataframe


def render_symbol_table():
    st.subheader("🧭 Symbol Status")

    rows = load_symbols()

    if not rows:
        st.info("No symbols seen yet.")
        return

    idle = sum(1 for r in rows if r.get("status") == "IDLE")
    active = len(rows) - idle

    st.caption(f"{active} active • {idle} idle")

    st.caption(
        "Symbols marked SKIP have insufficient or invalid data for evaluation.\n"
        "They are NOT ignored — they are deferred for safety."
    )

    st.dataframe(
        arrow_safe_dataframe(pd.DataFrame(rows)),
        width="stretch",
        hide_index=True,
    )
