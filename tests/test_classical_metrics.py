"""Regression tests for decoupled classical training and persisted metrics."""
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
import pytest

ROOT = Path(__file__).resolve().parents[1]
COMPARING_DIR = ROOT / "Comparing Algorithm"

if str(COMPARING_DIR) not in sys.path:
    sys.path.insert(0, str(COMPARING_DIR))


def _create_synthetic_dataset(root: Path, per_class: int = 5) -> Path:
    rng = np.random.default_rng(42)
    for cls_idx, cls_name in enumerate(["good", "dented_cap", "misaligned_label"]):
        cls_dir = root / cls_name
        cls_dir.mkdir(parents=True, exist_ok=True)
        for i in range(per_class):
            base = (cls_idx * 70 + 30) % 255
            arr = np.clip(rng.normal(base, 20, size=(128, 128, 3)), 0, 255).astype(np.uint8)
            Image.fromarray(arr, mode="RGB").save(cls_dir / f"img_{i:02d}.png")
    return root


def _sample_metrics() -> dict:
    steps_10 = [i * 10 for i in range(1, 11)]
    return {
        "random_output": {
            "N_estimators": steps_10,
            "accuracy": [0.5 + 0.04 * i for i in range(10)],
            "losses": [0.5 - 0.04 * i for i in range(10)],
        },
        "decision_output": {
            "max_depth": [3, 5, 7, 9],
            "accuracy": [0.6, 0.65, 0.7, 0.72],
            "loss": [0.4, 0.35, 0.3, 0.28],
        },
        "logistic_output": {
            "iterations": steps_10,
            "accuracy": [0.45 + 0.03 * i for i in range(10)],
            "loss": [0.55 - 0.03 * i for i in range(10)],
        },
        "svm_output": {
            "max_iteration": steps_10,
            "accuracy": [0.4 + 0.03 * i for i in range(10)],
            "loss": [0.6 - 0.03 * i for i in range(10)],
        },
    }


def test_import_algorithm_accuracy_is_fast_and_performs_zero_fits(tmp_path):
    dataset_dir = _create_synthetic_dataset(tmp_path / "bottles", per_class=5)
    env = os.environ.copy()
    env["BOTTLE_DATASET_DIR"] = str(dataset_dir)
    env["PYTHONPATH"] = str(COMPARING_DIR)

    # 1. Clean subprocess import timing check (< 200 ms) and no sklearn loaded
    timing_code = textwrap.dedent(
        """
        import sys, time
        t0 = time.perf_counter()
        import Algorithm_accuracy
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert "sklearn" not in sys.modules, "sklearn should not be imported at module load"
        print(f"{elapsed_ms:.3f}")
        """
    )
    res = subprocess.run(
        [sys.executable, "-c", timing_code],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    elapsed_ms = float(res.stdout.strip())
    assert elapsed_ms < 200.0, f"Expected import < 200 ms, got {elapsed_ms:.2f} ms"

    # 2. Explicit fit-count guard with sklearn patched prior to import
    fit_check_code = textwrap.dedent(
        """
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.tree import DecisionTreeClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.svm import SVC

        fit_calls = 0
        for cls in (RandomForestClassifier, DecisionTreeClassifier, LogisticRegression, SVC):
            orig_fit = cls.fit
            def _wrapped_fit(self, *args, _orig=orig_fit, **kwargs):
                global fit_calls
                fit_calls += 1
                return _orig(self, *args, **kwargs)
            cls.fit = _wrapped_fit

        import Algorithm_accuracy
        assert fit_calls == 0, f"Expected 0 fit calls on import, got {fit_calls}"
        """
    )
    subprocess.run(
        [sys.executable, "-c", fit_check_code],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )


def test_run_classical_sweep_persists_and_loads_round_trip(tmp_path):
    from Algorithm_accuracy import load_classical_metrics, run_classical_sweep

    dataset_dir = _create_synthetic_dataset(tmp_path / "bottles", per_class=5)
    metrics_file = tmp_path / "classical_metrics.json"

    returned = run_classical_sweep(data_dir=str(dataset_dir), output_path=metrics_file)
    assert metrics_file.exists()

    raw = json.loads(metrics_file.read_text(encoding="utf-8"))
    loaded = load_classical_metrics(metrics_file)

    assert loaded == returned == raw
    assert list(loaded["random_output"].keys()) == ["N_estimators", "accuracy", "losses"]
    assert list(loaded["decision_output"].keys()) == ["max_depth", "accuracy", "loss"]
    assert list(loaded["logistic_output"].keys()) == ["iterations", "accuracy", "loss"]
    assert list(loaded["svm_output"].keys()) == ["max_iteration", "accuracy", "loss"]
    assert len(loaded["random_output"]["N_estimators"]) == 10
    assert len(loaded["decision_output"]["max_depth"]) == 4
    assert len(loaded["logistic_output"]["iterations"]) == 10
    assert len(loaded["svm_output"]["max_iteration"]) == 10


def test_load_classical_metrics_missing_file_raises_descriptive_error(tmp_path):
    from Algorithm_accuracy import load_classical_metrics

    missing = tmp_path / "does_not_exist.json"
    with pytest.raises(FileNotFoundError, match=r"Algorithm_accuracy\.py"):
        load_classical_metrics(missing)


def test_streamlit_app_does_not_import_algorithm_accuracy_or_sklearn():
    source = (COMPARING_DIR / "Deplolyment_Using_Streamlit.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported_modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_modules.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.add(node.module.split(".")[0])

    assert "Algorithm_accuracy" not in imported_modules
    assert "sklearn" not in imported_modules


def test_output_visualization_generates_six_plots_without_fitting(tmp_path, monkeypatch):
    import Output_Visualization

    metrics_file = tmp_path / "classical_metrics.json"
    metrics_file.write_text(json.dumps(_sample_metrics(), indent=2), encoding="utf-8")

    show_calls = []
    monkeypatch.setattr(plt, "show", lambda *args, **kwargs: show_calls.append(1))

    rc = Output_Visualization.main(metrics_path=metrics_file)
    assert rc == 0
    assert len(show_calls) == 6


def test_output_visualization_missing_metrics_prints_actionable_error(tmp_path, capsys):
    import Output_Visualization

    missing = tmp_path / "missing_classical_metrics.json"
    rc = Output_Visualization.main(metrics_path=missing)
    captured = capsys.readouterr()

    assert rc == 1
    assert "Algorithm_accuracy.py" in captured.err
