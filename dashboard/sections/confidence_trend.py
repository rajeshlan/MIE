import streamlit as st
import pandas as pd

from loaders.telemetry_loader import load_telemetry


def render_confidence_trend():
    st.subheader("📈 Confidence Trend (Read-Only)")

    telemetry_status = load_telemetry()

    if not telemetry_status["ok"]:
        st.info("Telemetry not healthy — confidence unavailable.")
        return

    telemetry = telemetry_status["telemetry"]
    samples = telemetry.get("confidence", [])

    if not isinstance(samples, list) or len(samples) == 0:
        st.info("No confidence samples recorded yet.")
        return

    df = pd.DataFrame(
        {
            "step": range(len(samples)),
            "confidence": samples,
        }
    )

    st.line_chart(
        df.set_index("step"),
        height=220,
        width="stretch",
    )

    st.caption(f"Samples: {len(samples)} | Latest: {round(samples[-1], 3)}")
