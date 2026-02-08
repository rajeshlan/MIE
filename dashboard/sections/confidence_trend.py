from pathlib import Path
import json
import streamlit as st
import pandas as pd

CONFIDENCE_FILE = Path("telemetry/confidence_scores.json")
EMA_FILE = Path("telemetry/confidence_ema.json")


def load_confidence_trend_payload():
    if not CONFIDENCE_FILE.exists():
        return None

    try:
        return json.loads(CONFIDENCE_FILE.read_text())
    except Exception:
        return None


def render_confidence_trend():
    st.subheader("📈 Confidence Trend (Read-Only)")

    payload = load_confidence_trend_payload()

    # ❌ Never assume telemetry exists
    if not payload or "confidence" not in payload:
        st.info("No confidence samples recorded yet.")
        return

    samples = payload["confidence"]

    # ❌ Never assume list length > 0
    # ❌ Never plot dicts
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

    # ---------------- EMA Overlay ----------------
    if EMA_FILE.exists():
        try:
            ema_payload = json.loads(EMA_FILE.read_text())
            ema_value = ema_payload.get("confidence_ema")

            if ema_value is not None:
                st.caption(f"EMA Confidence: **{round(float(ema_value), 3)}**")
        except Exception:
            pass
