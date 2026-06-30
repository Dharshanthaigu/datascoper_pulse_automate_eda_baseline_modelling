"""
tests/test_loader.py
=====================
Tests for pulse.core.loader — peek_csv_structure, load_csv, save_csv.
"""

import os 
import pandas as pd
import pytest
from pulse.core.loader import peek_csv_structure, load_csv,save_csv

# ---------- peek_csv_structure ----------
def test_peek_returns_expected_keys():
    result = peek_csv_structure("data/raw/titanic.csv")
    for key in ("path", "columns", "n_columns", "row_count", "sample_rows"):
        assert key in result

def test_peek_column_count_matches_real_file():
    result = peek_csv_structure("data/raw/titanic.csv")
    assert result["n_columns"] == 12
    assert "Survived" in result["columns"]
    assert "PassengerId" in result["columns"]

def test_peek_row_count_matches_real_file():
    result = peek_csv_structure("data/raw/titanic.csv")
    assert result["row_count"] == 891

def test_peek_sample_rows_respects_limit():
    result = peek_csv_structure("data/raw/titanic.csv", sample_rows=3)
    assert len(result["sample_rows"]) == 3

def test_peek_sample_rows_are_dicts():
    result = peek_csv_structure("data/raw/titanic.csv", sample_rows=2)
    for row in result["sample_rows"]:
        assert isinstance(row, dict)

def test_peek_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        peek_csv_structure("data/raw/does_not_exists.csv")

# ---------- load_csv ----------
def test_load_csv_returns_dataframe():
    df = load_csv("data/raw/titanic.csv")
    assert isinstance(df,pd.DataFrame)

def test_load_csv_shape_matches_real_file():
    df = load_csv("data/raw/titanic.csv")
    assert df.shape == (891, 12)

def test_load_csv_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_csv("data/raw/does_not_exist.csv")

# ---------- save_csv ----------

def test_save_csv_creates_file(tmp_path):
    df = pd.DataFrame({"a": [1,2,3], "b":["x","y","z"]})
    output_path = str(tmp_path/"out.csv")
    save_csv(df, output_path)
    assert os.path.exists(output_path)

def test_save_csv_creates_nested_directories(tmp_path):
    """save_csv should create intermediate directories that don't
    exist yet, not just write into an already-existing folder."""
    df = pd.DataFrame({"a": [1,2]})
    output_path =str(tmp_path/"nested"/"deeper"/"out.csv")
    save_csv(df,output_path)
    assert os.path.exists(output_path)

def test_save_csv_roundtrip_preserves_data(tmp_path):
    """Saving then loading should produce an equivalent dataframe."""
    df = pd.DataFrame({"a":[1,2,3],"b":["x","y","z"]})
    output_path = str(tmp_path/ "roundtrip.csv")
    save_csv(df,output_path)
    reloaded = load_csv(output_path)
    pd.testing.assert_frame_equal(df, reloaded)

def test_save_csv_does_not_write_index_column(tmp_path):
    """save_csv should write with index=False, so no stray 'Unnamed: 0'
    column should appear when the file is reloaded."""
    df = pd.DataFrame({"a":[1,2,3]})
    output_path = str(tmp_path/"no_index.csv")
    save_csv(df,output_path)
    reloaded = load_csv(output_path)
    assert "Unnamed: 0" not in reloaded.columns

 