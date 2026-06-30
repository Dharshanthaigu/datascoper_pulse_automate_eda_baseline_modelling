"""
pulse.core.model
=================
Trains baseline classification models (Logistic Regression + Random
Forest) on a cleaned DataFrame and evaluates them, returning a dict
of results suitable for saving to results/results.json.
"""
import json
import os
from typing import Dict, Any

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

from pulse.utils.logger import get_logger

logger = get_logger(__name__)


def _encode_categoricals(df: pd.DataFrame) -> pd.DataFrame:
    """Label-encode all object/string columns so sklearn can use them.
    Simple and explicit -- not one-hot, since this is a baseline model,
    not a production pipeline."""
    df = df.copy()
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = LabelEncoder().fit_transform(df[col].astype(str))
    return df


def train_baseline_models(
    df: pd.DataFrame,
    target_col: str,
    test_size: float = 0.2,
    random_state: int = 42,
) -> Dict[str, Any]:
    """
    Train Logistic Regression and Random Forest baseline classifiers
    on df, using target_col as the label.

    Returns a dict:
      {
        "target_col": ...,
        "train_shape": ...,
        "test_shape": ...,
        "models": {
          "logistic_regression": {accuracy, precision, recall, f1, confusion_matrix},
          "random_forest": {accuracy, precision, recall, f1, confusion_matrix},
        }
      }
    """
    if target_col not in df.columns:
        raise KeyError(f"target_col '{target_col}' not found in columns: {list(df.columns)}")

    df = df.copy()

    # Drop obvious non-predictive identifier-like columns if present
    # (only ones that are 100% unique -- a strong signal of an ID column)
    id_like = [c for c in df.columns if c != target_col and df[c].nunique() == len(df)]
    if id_like:
        logger.info(f"Dropping likely ID columns: {id_like}")
        df = df.drop(columns=id_like)

    X = df.drop(columns=[target_col])
    y = df[target_col]

    X = _encode_categoricals(X)
    if y.dtype == "object" or str(y.dtype) == "string":
        y = LabelEncoder().fit_transform(y.astype(str))

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )

    results: Dict[str, Any] = {
        "target_col": target_col,
        "train_shape": X_train.shape,
        "test_shape": X_test.shape,
        "models": {},
    }

    models = {
        "logistic_regression": LogisticRegression(max_iter=1000, random_state=random_state),
        "random_forest": RandomForestClassifier(random_state=random_state),
    }

    for name, model in models.items():
        model.fit(X_train, y_train)
        preds = model.predict(X_test)

        results["models"][name] = {
            "accuracy": round(float(accuracy_score(y_test, preds)), 4),
            "precision": round(float(precision_score(y_test, preds, average="weighted", zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, preds, average="weighted", zero_division=0)), 4),
            "f1": round(float(f1_score(y_test, preds, average="weighted", zero_division=0)), 4),
            "confusion_matrix": confusion_matrix(y_test, preds).tolist(),
        }
        logger.info(
            f"{name}: accuracy={results['models'][name]['accuracy']}, "
            f"f1={results['models'][name]['f1']}"
        )

    return results


def save_results(results: Dict[str, Any], output_path: str = "results/results.json") -> str:
    """Save the results dict to disk as JSON."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    logger.info(f"Saved results -> {output_path}")
    return output_path

