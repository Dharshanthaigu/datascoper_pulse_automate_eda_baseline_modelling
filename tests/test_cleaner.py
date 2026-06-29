"""Tests for pulse.core.cleaner"""
import pandas as pd
import pytest
from pulse.core.cleaner import clean

def make_dirty_df():
    """A small, controlled dirty DataFrame for testing."""
    return pd.DataFrame({
        "id":       [1, 2, 3, 4, 4],          # row 4 is a duplicate
        "age":      [25, None, 35, 40, 40],    # one null
        "city":     ["New York", None, "Boston", "Dallas", "Dallas"],  # one null
        "returned": ["Yes", "no", "YES", "No", "No"],  # mixed casing
        "junk":     [None, None, None, None, None],    # 100% null column
    })

def test_duplicate_removal():
    df,audit = clean(make_dirty_df())
    assert audit["duplicate_rows_removed"] == 1

def test_high_null_column_dropped():
    df,audit = clean(make_dirty_df())
    assert "junk" in audit["dropped_columns"]
    assert "junk" not in df.columns

def test_numeric_null_filled():
    df,audit = clean(make_dirty_df())
    assert df["age"].isnull().sum() == 0 
    assert audit["null_fills"]["age"]["strategy"] == "median"

def test_string_null_filled():
    df,audit = clean(make_dirty_df())
    assert df["city"].isnull().sum() == 0
    assert audit["null_fills"]["city"]["value"] == "Unknown"

def test_casing_standardised():
    df,audit = clean(make_dirty_df())
    assert df["returned"].nunique() == 2          # only 'yes' and 'no'
    assert set(df["returned"].unique()) == {"yes", "no"}

def test_final_shape_smaller():
    original = make_dirty_df()
    df, audit = clean(original)
    # fewer rows (duplicate removed) and fewer columns (junk dropped)
    assert df.shape[0] < original.shape[0]
    assert df.shape[1] < original.shape[1]

def test_titanic_cleans_without_error():
    """Integration test — run cleaner on real Titanic data."""
    real_df = pd.read_csv("data/raw/titanic.csv")
    cleaned , audit = clean(real_df,target_col="Survived")
    assert cleaned.isnull().sum().sum() == 0
    assert audit["final_shape"][0] > 0 