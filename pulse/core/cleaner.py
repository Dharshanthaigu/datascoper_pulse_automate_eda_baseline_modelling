"""
pulse.core.cleaner
==================
Cleans a DataFrame and returns both the cleaned data
and a dict-based audit report of every change made.
"""
import pandas as pd
from typing import Dict,Any
from pulse.utils.logger import get_logger

logger = get_logger(__name__)

def _null_report(df:pd.DataFrame) -> Dict[str,int]:
    """Return a dict of {column: null_count} for columns that have nulls."""
    nulls =df.isnull().sum()
    return {col: int(count) for col, count in nulls.items() if count>0}

def _duplicate_count(df: pd.DataFrame) -> int:
    return int(df.duplicated().sum())

def clean(
    df: pd.DataFrame,
    target_col: str = None,
    drop_null_threshold: float = 0.5,
) -> tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Clean a DataFrame and return (cleaned_df, audit_report).

    Steps:
      1. Record initial shape + nulls
      2. Drop columns where null % exceeds drop_null_threshold
      3. Drop duplicate rows
      4. Fill remaining numeric nulls with median
      5. Fill remaining string/object nulls with 'Unknown'
      6. Strip whitespace from string columns
      7. Standardise any 'returned'/'gender'-style columns with mixed casing
      8. Record final shape + what changed
    """
    audit: Dict[str, Any] = {
        "initial_shape": df.shape,
        "initial_nulls": _null_report(df),
        "initial_duplicates": _duplicate_count(df),
        "dropped_columns":[],
        "duplicate_rows_removed": 0,
        "null_fills":{},
        "final_shape": None,
        "final_nulls": {}
    }

    df = df.copy()

    #step 1 - drop high null columns
    thresh = int(drop_null_threshold * len(df))
    before_cols = set(df.columns)
    df = df.dropna(thresh=thresh, axis=1)
    dropped = list(before_cols - set(df.columns))
    audit["dropped_columns"] = dropped
    if dropped:
        logger.info(f"Dropped high-null columns: {dropped}")
    
    # Step 2 — Drop duplicate rows
    before = len(df)
    df = df.drop_duplicates()
    removed = before - len(df)
    audit["duplicate_rows_removed"] = removed
    if removed:
        logger.info(f"Removed {removed} duplicate rows")

    # Step 3 — Fill numeric nulls with median
    numeric_cols = df.select_dtypes(include="number").columns
    for col in numeric_cols:
        n_null = int(df[col].isnull().sum())
        if n_null > 0:
            median_val = df[col].median()
            df[col] = df[col].fillna(median_val)
            audit["null_fills"][col] = {
                "strategy":"median",
                "value":round(float(median_val),4),
                "rows_filled":n_null
            }
            logger.info(f"Filled {n_null} nulls in '{col}' with meidan={median_val:.2f}")

    
    # Step 4 — Fill string nulls with 'Unknown'
    str_cols = df.select_dtypes(include=["object","string"]).columns
    for col in str_cols:
        n_null = int(df[col].isnull().sum())
        if n_null > 0:
            df[col] = df[col].fillna("Unknown")
            audit["null_fills"][col] = {
               "strategy": "constant",
                "value": "Unknown",
                "rows_filled": n_null, 
            }
            logger.info(f"Filled {n_null} nulls in '{col}' with 'Unknown'")
    
    # Step 5 — Strip whitespace from string columns
    for col in str_cols:
        if col in df.columns:
            df[col] = df[col].str.strip()

    # Step 6 — Standardise mixed-case categoricals (e.g. Yes/yes/YES -> yes)
    for col in str_cols:
        if col in df.columns:
            lowered = df[col].astype(str).str.lower()
            n_unique_orig = int(df[col].astype(str).nunique())
            n_unique_lower = int(lowered.nunique())
            if n_unique_orig > n_unique_lower:
                df[col] = lowered
                logger.info(f"Standardised casing in '{col}'")

    audit["final_shape"] = df.shape
    audit["final_nulls"] = _null_report(df)

    logger.info(
       f"Cleaning done: {audit['initial_shape']} -> {audit['final_shape']}"  
    )

    return df, audit