"""
pulse.core.eda
===============
Generates EDA artifacts (matplotlib charts as base64-encoded PNGs)
plus a dict-based summary report, mirroring the (data, audit) pattern
used by cleaner.py and merger.py.
"""
import base64
import io
from typing import Dict, Any

import pandas as pd
import matplotlib
matplotlib.use("Agg")  # non-interactive backend, safe for CLI/headless use
import matplotlib.pyplot as plt

from pulse.utils.logger import get_logger

logger = get_logger(__name__)


def _fig_to_base64(fig) -> str:
    """Render a matplotlib figure to a base64-encoded PNG string."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=100)
    plt.close(fig)
    buf.seek(0)
    encoded = base64.b64encode(buf.read()).decode("utf-8")
    return encoded


def _null_heatmap(df: pd.DataFrame) -> str:
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.imshow(df.isnull().astype(int).T, aspect="auto", cmap="viridis")
    ax.set_yticks(range(len(df.columns)))
    ax.set_yticklabels(df.columns, fontsize=8)
    ax.set_xlabel("Row index")
    ax.set_title("Null Value Heatmap")
    return _fig_to_base64(fig)


def _distributions(df: pd.DataFrame, max_cols: int = 6) -> str:
    numeric_cols = list(df.select_dtypes(include="number").columns)[:max_cols]
    if not numeric_cols:
        return ""
    n = len(numeric_cols)
    fig, axes = plt.subplots(1, n, figsize=(4 * n, 3))
    if n == 1:
        axes = [axes]
    for ax, col in zip(axes, numeric_cols):
        ax.hist(df[col].dropna(), bins=20, color="steelblue")
        ax.set_title(col, fontsize=9)
    fig.suptitle("Numeric Distributions")
    return _fig_to_base64(fig)


def _correlation_matrix(df: pd.DataFrame) -> str:
    numeric_df = df.select_dtypes(include="number")
    if numeric_df.shape[1] < 2:
        return ""
    corr = numeric_df.corr()
    fig, ax = plt.subplots(figsize=(6, 5))
    im = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr.columns)))
    ax.set_yticks(range(len(corr.columns)))
    ax.set_xticklabels(corr.columns, rotation=45, ha="right", fontsize=8)
    ax.set_yticklabels(corr.columns, fontsize=8)
    fig.colorbar(im, ax=ax, shrink=0.8)
    ax.set_title("Correlation Matrix")
    return _fig_to_base64(fig)


def _class_balance(df: pd.DataFrame, target_col: str) -> str:
    fig, ax = plt.subplots(figsize=(5, 4))
    counts = df[target_col].value_counts()
    ax.bar(counts.index.astype(str), counts.values, color="darkorange")
    ax.set_title(f"Class Balance: {target_col}")
    ax.set_ylabel("Count")
    return _fig_to_base64(fig)


def generate_eda(
    df: pd.DataFrame,
    target_col: str = None,
) -> Dict[str, Any]:
    """
    Generate EDA charts + summary stats for a cleaned DataFrame.

    Returns a dict containing:
      - shape, dtypes, summary_stats (describe())
      - charts: dict of base64-encoded PNG strings
        (null_heatmap, distributions, correlation_matrix,
         class_balance [only if target_col given and valid])
    """
    report: Dict[str, Any] = {
        "shape": df.shape,
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "summary_stats": df.describe(include="all").fillna("").to_dict(),
        "charts": {},
    }

    report["charts"]["null_heatmap"] = _null_heatmap(df)
    logger.info("Generated null heatmap")

    dist = _distributions(df)
    if dist:
        report["charts"]["distributions"] = dist
        logger.info("Generated distribution charts")

    corr = _correlation_matrix(df)
    if corr:
        report["charts"]["correlation_matrix"] = corr
        logger.info("Generated correlation matrix")

    if target_col and target_col in df.columns:
        report["charts"]["class_balance"] = _class_balance(df, target_col)
        logger.info(f"Generated class balance chart for '{target_col}'")
    elif target_col:
        logger.info(f"Skipped class balance: '{target_col}' not in columns")

    return report