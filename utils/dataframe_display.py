# utils/dataframe_display.py
import pandas as pd

def arrow_safe_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cleans a DataFrame to ensure it is compatible with Streamlit's 
    Arrow-based rendering engine.
    """
    if df is None or df.empty:
        # Return an empty DF with columns to avoid rendering errors
        return pd.DataFrame()

    processed_df = df.copy()

    # ✅ FIX: Convert all 'object' or 'complex' columns to strings
    # This prevents the 'ValueError: invalid __array_struct__'
    for col in processed_df.columns:
        if processed_df[col].dtype == 'object':
            processed_df[col] = processed_df[col].astype(str)
            
    return processed_df