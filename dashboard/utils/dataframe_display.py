# dashboard/utils/dataframe_display.py
"""PyArrow-safe DataFrames for Streamlit st.dataframe (mixed JSON types)."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd


def _cell_to_display_str(v: Any) -> str:
    if v is None:
        return "—"
    if isinstance(v, float) and pd.isna(v):
        return "—"
    if isinstance(v, (dict, list, tuple)):
        try:
            return json.dumps(v, default=str)[:2000]
        except Exception:
            return str(v)[:2000]
    return str(v)


def arrow_safe_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Coerce every cell to str so PyArrow can serialize (no object columns with
    mixed float/dict/str that confuse Arrow).
    """
    if df.empty:
        return df
    out = pd.DataFrame()
    for col in df.columns:
        out[col] = df[col].map(_cell_to_display_str)
    return out
