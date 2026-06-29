"""
tests/test_eda.py
==================
Tests for pulse.core.eda.generate_eda
"""
import base64
import pandas as pd
import pytest
from pulse.core.loader import load_csv
from pulse.core.cleaner import clean
from pulse.core.eda import generate_eda


@pytest.fixture(scope="module")
def cleaned_titanic():
    """Load + clean the real titanic.csv once for all tests."""
    df, _ = clean(load_csv("data/raw/titanic.csv"))
    return df


def test_generate_eda_returns_dict(cleaned_titanic):
    report = generate_eda(cleaned_titanic, target_col="Survived")
    assert isinstance(report, dict)


def test_report_has_expected_top_level_keys(cleaned_titanic):
    report = generate_eda(cleaned_titanic, target_col="Survived")
    for key in ("shape", "dtypes", "summary_stats", "charts"):
        assert key in report


def test_shape_matches_input_dataframe(cleaned_titanic):
    report = generate_eda(cleaned_titanic, target_col="Survived")
    assert report["shape"] == cleaned_titanic.shape


def test_null_heatmap_always_generated(cleaned_titanic):
    """null_heatmap should always be produced, even with no nulls."""
    report = generate_eda(cleaned_titanic, target_col="Survived")
    assert "null_heatmap" in report["charts"]
    assert len(report["charts"]["null_heatmap"]) > 0


def test_distributions_generated_for_numeric_data(cleaned_titanic):
    """Titanic has numeric columns (Age, Fare, etc.), so a distributions
    chart should be generated."""
    report = generate_eda(cleaned_titanic, target_col="Survived")
    assert "distributions" in report["charts"]


def test_correlation_matrix_generated(cleaned_titanic):
    """Titanic has multiple numeric columns, so a correlation matrix
    should be generated."""
    report = generate_eda(cleaned_titanic, target_col="Survived")
    assert "correlation_matrix" in report["charts"]


def test_class_balance_generated_for_valid_target(cleaned_titanic):
    report = generate_eda(cleaned_titanic, target_col="Survived")
    assert "class_balance" in report["charts"]


def test_class_balance_skipped_for_invalid_target(cleaned_titanic):
    """If target_col doesn't exist in the dataframe, no class_balance
    chart should be generated, and nothing should raise."""
    report = generate_eda(cleaned_titanic, target_col="NotARealColumn")
    assert "class_balance" not in report["charts"]


def test_no_target_col_skips_class_balance(cleaned_titanic):
    """Calling generate_eda with no target_col at all should not crash
    and should simply omit class_balance."""
    report = generate_eda(cleaned_titanic)
    assert "class_balance" not in report["charts"]


def test_charts_are_valid_base64(cleaned_titanic):
    """Every chart value should be valid base64 -- i.e. it should decode
    without error and produce non-empty bytes (a real PNG payload)."""
    report = generate_eda(cleaned_titanic, target_col="Survived")
    for name, encoded in report["charts"].items():
        decoded = base64.b64decode(encoded)
        assert len(decoded) > 0


def test_charts_start_with_png_signature(cleaned_titanic):
    """Decoded chart bytes should start with the PNG magic number,
    confirming matplotlib actually wrote a real PNG and not garbage."""
    report = generate_eda(cleaned_titanic, target_col="Survived")
    png_signature = b"\x89PNG\r\n\x1a\n"
    for name, encoded in report["charts"].items():
        decoded = base64.b64decode(encoded)
        assert decoded.startswith(png_signature)


def test_handles_dataframe_with_no_numeric_columns():
    """If a dataframe has zero numeric columns, distributions and
    correlation_matrix should be skipped gracefully, no crash."""
    df = pd.DataFrame({"col_a": ["x", "y", "z"], "col_b": ["p", "q", "r"]})
    report = generate_eda(df)
    assert "distributions" not in report["charts"]
    assert "correlation_matrix" not in report["charts"]
    assert "null_heatmap" in report["charts"]