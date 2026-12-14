"""Repository data-contract smoke tests.

These tests validate artifact presence and readability without training models or
calling external services.
"""
from pathlib import Path
import csv
import json
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
COMPARING_DIR = ROOT / "Comparing Algorithm"
ARTIFACTS = ["Comparing Algorithm/ANN_metrics.csv", "Comparing Algorithm/CNN_metrics.csv"]

if str(COMPARING_DIR) not in sys.path:
    sys.path.insert(0, str(COMPARING_DIR))

from Algorithm_accuracy import (  # noqa: E402
    CLASSICAL_METRICS_SCHEMA,
    DEFAULT_METRICS_PATH,
    load_classical_metrics,
    validate_classical_metrics,
)


def test_declared_data_artifacts_exist():
    missing = [name for name in ARTIFACTS if not (ROOT / name).exists()]
    assert not missing, f"Missing declared data artifacts: {missing}"


def test_csv_artifacts_have_a_header():
    for name in ARTIFACTS:
        path = ROOT / name
        if path.suffix.lower() == '.csv':
            with path.open(newline='', encoding='utf-8-sig', errors='replace') as handle:
                header = next(csv.reader(handle), [])
            assert header and any(cell.strip() for cell in header), f"CSV has no header: {name}"


def test_json_artifacts_are_parseable():
    for name in ARTIFACTS:
        path = ROOT / name
        if path.suffix.lower() == '.json':
            json.loads(path.read_text(encoding='utf-8'))


def test_classical_metrics_schema_contract():
    assert CLASSICAL_METRICS_SCHEMA == {
        "random_output": ("N_estimators", "accuracy", "losses"),
        "decision_output": ("max_depth", "accuracy", "loss"),
        "logistic_output": ("iterations", "accuracy", "loss"),
        "svm_output": ("max_iteration", "accuracy", "loss"),
    }

    sample = {
        "random_output": {"N_estimators": [10, 20], "accuracy": [0.5, 0.75], "losses": [0.5, 0.25]},
        "decision_output": {"max_depth": [3, 5], "accuracy": [0.6, 0.7], "loss": [0.4, 0.3]},
        "logistic_output": {"iterations": [10, 20], "accuracy": [0.55, 0.65], "loss": [0.45, 0.35]},
        "svm_output": {"max_iteration": [10, 20], "accuracy": [0.5, 0.6], "loss": [0.5, 0.4]},
    }
    assert validate_classical_metrics(sample) == sample

    bad_missing_key = {**sample, "random_output": {"N_estimators": [10], "accuracy": [0.5]}}
    with pytest.raises(ValueError, match="losses"):
        validate_classical_metrics(bad_missing_key)

    bad_length = {
        **sample,
        "svm_output": {"max_iteration": [10, 20], "accuracy": [0.5], "loss": [0.5, 0.4]},
    }
    with pytest.raises(ValueError, match="Mismatched series lengths"):
        validate_classical_metrics(bad_length)

    if DEFAULT_METRICS_PATH.exists():
        load_classical_metrics(DEFAULT_METRICS_PATH)
