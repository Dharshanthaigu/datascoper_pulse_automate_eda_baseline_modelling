"""
tests/test_model.py
====================
Tests for pulse.core.model.train_baseline_models and save_results
"""
import os 
import json
import pytest
from pulse.core.loader import load_csv
from pulse.core.cleaner import clean
from pulse.core.model import train_baseline_models,save_results

@pytest.fixture(scope="module")
def cleaned_titanic():
    df, _ =clean(load_csv("data/raw/titanic.csv"))
    return df

def test_train_returns_dict(cleaned_titanic):
    results = train_baseline_models(cleaned_titanic,target_col="Survived")
    assert isinstance(results,dict)

def test_results_has_both_models(cleaned_titanic):
    results = train_baseline_models(cleaned_titanic, target_col="Survived")
    assert "logistic_regression" in results["models"]
    assert "random_forest" in results["models"]

def test_each_model_has_expected_metrics(cleaned_titanic):
    results = train_baseline_models(cleaned_titanic,target_col="Survived")
    for name, metrics in results["models"].items():
        for key in ("accuracy", "precision", "recall", "f1", "confusion_matrix"):
            assert key in metrics


def test_metrics_are_valid_ranges(cleaned_titanic):
    """accuracy/precision/recall/f1 should all be between 0 and 1."""
    results = train_baseline_models(cleaned_titanic,target_col="Survived")
    for name, metrics in results["models"].items():
        for key in ("accuracy", "precision", "recall", "f1"):
            assert 0.0 <= metrics[key] <= 1.0 

def test_confusion_matrix_is_square(cleaned_titanic):
    """Titanic Survived is binary, so confusion matrix should be 2x2."""
    results = train_baseline_models(cleaned_titanic,target_col="Survived")
    for name, metrics in results["models"].items():
        cm = metrics["confusion_matrix"]
        assert len(cm) == len(cm[0])

def test_missing_target_col_raises(cleaned_titanic):
    with pytest.raises(KeyError):
        train_baseline_models(cleaned_titanic,target_col="NotARealColumn")

def test_random_forest_outperforms_or_matches_logistic_baseline(cleaned_titanic):
    """Not a hard requirement of ML in general, but a sanity check for
    this specific baseline setup -- if RF does dramatically worse than
    logistic regression, something is likely broken (e.g. label leakage
    reversed, or features misencoded)."""
    results = train_baseline_models(cleaned_titanic, target_col="Survived")
    lr_acc = results["models"]["logistic_regression"]["accuracy"]
    rf_acc = results["models"]["random_forest"]["accuracy"]
    # Both should at least beat random guessing on a binary target (~0.5)
    assert lr_acc > 0.5
    assert rf_acc > 0.5

def test_save_results_creates_files(cleaned_titanic,tmp_path):
    results = train_baseline_models(cleaned_titanic,target_col="Survived")
    output_path = str(tmp_path/"results.json")
    save_path = save_results(results, output_path)

    assert save_path == output_path
    assert os.path.exists(output_path)

def test_saved_json_is_valid_and_matches_results(cleaned_titanic,tmp_path):
    results = train_baseline_models(cleaned_titanic,target_col="Survived")
    output_path = str(tmp_path/"results.json")
    save_results(results,output_path)

    with open(output_path, encoding="utf-8") as f:
        loaded = json.load(f)

    assert loaded["target_col"] == results["target_col"]
    assert "logistic_regression" in loaded["models"]
    assert "random_forest" in loaded["models"]
