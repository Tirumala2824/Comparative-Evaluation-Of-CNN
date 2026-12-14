import json
import os
from pathlib import Path

DEFAULT_METRICS_PATH = Path(__file__).resolve().parent / "classical_metrics.json"

CLASSICAL_METRICS_SCHEMA = {
    "random_output": ("N_estimators", "accuracy", "losses"),
    "decision_output": ("max_depth", "accuracy", "loss"),
    "logistic_output": ("iterations", "accuracy", "loss"),
    "svm_output": ("max_iteration", "accuracy", "loss"),
}


def dataprocessing(filepath):
    from PIL import Image
    import numpy as np

    features = []
    for file in filepath:
        image = Image.open(file, 'r')
        image = image.resize((128, 128))
        img = np.array(image)
        img = img.flatten()
        features.append(img)
    return features


def validate_classical_metrics(metrics):
    """Validate that loaded classical metrics match the expected four-model schema."""
    if not isinstance(metrics, dict):
        raise ValueError("Classical metrics payload must be a JSON object.")

    for section, expected_keys in CLASSICAL_METRICS_SCHEMA.items():
        if section not in metrics or not isinstance(metrics[section], dict):
            raise ValueError(f"Missing or invalid metrics section: '{section}'.")

        section_data = metrics[section]
        lengths = []
        for key in expected_keys:
            if key not in section_data or not isinstance(section_data[key], list):
                raise ValueError(
                    f"Missing or invalid list for key '{key}' in section '{section}'."
                )
            for item in section_data[key]:
                if isinstance(item, bool) or not isinstance(item, (int, float)):
                    raise ValueError(
                        f"Non-numeric entry in '{section}.{key}': {item!r}."
                    )
            lengths.append(len(section_data[key]))

        if len(set(lengths)) > 1:
            raise ValueError(
                f"Mismatched series lengths in section '{section}': {lengths}."
            )

    return metrics


def load_classical_metrics(metrics_path=None):
    """Load and validate persisted classical baseline metrics from JSON."""
    path = Path(metrics_path) if metrics_path is not None else DEFAULT_METRICS_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Classical metrics file not found at '{path}'. "
            'Run `python "Comparing Algorithm/Algorithm_accuracy.py"` first to train '
            "the classical baselines and generate it."
        )

    metrics = json.loads(path.read_text(encoding="utf-8"))
    return validate_classical_metrics(metrics)


def run_classical_sweep(data_dir=None, output_path=None):
    """Load bottle images, train all 34 classical baseline models, and persist metrics."""
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import LabelEncoder
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.tree import DecisionTreeClassifier
    from sklearn.metrics import accuracy_score, mean_squared_error
    from sklearn.linear_model import LogisticRegression
    from sklearn.svm import SVC

    data = data_dir if data_dir is not None else os.environ.get("BOTTLE_DATASET_DIR", "images")
    target_path = Path(output_path) if output_path is not None else DEFAULT_METRICS_PATH

    filepath = []
    labels = []

    for folder in os.listdir(data):
        file_path = os.path.join(data, folder)
        if os.path.isdir(file_path):
            for file in os.listdir(file_path):
                # print(os.path.join(file_path,file))

                filepath.append(os.path.join(file_path, file))
                labels.append(folder)

    X = dataprocessing(filepath)
    labelss = LabelEncoder()
    y = labelss.fit_transform(labels)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    print('=' * 50)
    print('\t Random Forest Classification ')
    # Random Forest Accuracy
    n_esti = [i * 10 for i in range(1, 11)]
    rand_accuracy = []
    rand_loss = []
    for i in n_esti:
        random1 = RandomForestClassifier(n_estimators=i)
        random1.fit(X_train, y_train)
        y_pred = random1.predict(X_test)
        accuracy = float(accuracy_score(y_pred, y_test))
        rand_accuracy.append(accuracy)
        mse_Random = float(mean_squared_error(y_pred, y_test))
        rand_loss.append(mse_Random)
        print(f'Accuracy of a Random Forest Classifier in {i} estimators : {accuracy}')
        print(f'MSE of a Random Forest Classifier in {i} estimators :{mse_Random}')
    random_output = {
        'N_estimators': n_esti,
        'accuracy': rand_accuracy,
        'losses': rand_loss,
    }
    print('=' * 50)
    # Decision Tree Accuracy
    print('\t Decison Tree Classifier ')
    max_depth = [3, 5, 7, 9]
    decision_accuracy = []
    decision_loss = []
    for i in max_depth:
        decision = DecisionTreeClassifier(max_depth=i)
        decision.fit(X_train, y_train)
        y_pred1 = decision.predict(X_test)
        accuracy1 = float(accuracy_score(y_pred1, y_test))
        decision_accuracy.append(accuracy1)
        mse_Decision = float(mean_squared_error(y_pred1, y_test))
        decision_loss.append(mse_Decision)
        print(f'Accuracy of a Decision Tree Classifier in {i} max depth : {accuracy1}')
        print(f'Mse of a Decision Tree Classifier  in {i} max depth: {mse_Decision}')
    decision_output = {
        'max_depth': max_depth,
        'accuracy': decision_accuracy,
        'loss': decision_loss,
    }
    print('=' * 50)
    print(f'\t Logistic Regression')
    # Logistic regression accuracy
    max_iteration = [i * 10 for i in range(1, 11)]
    log_accuracy = []
    log_loss = []
    for i in max_iteration:
        log1 = LogisticRegression(max_iter=i)
        log1.fit(X_train, y_train)
        y_pred2 = log1.predict(X_test)
        accuracy2 = float(accuracy_score(y_pred2, y_test))
        log_accuracy.append(accuracy2)
        print(f'Accuracy for a Logistic Regression in {i} iterations: {accuracy2}')
        mse_Logistic = float(mean_squared_error(y_pred2, y_test))
        log_loss.append(mse_Logistic)
        print(f'Mean Squared Error for a Logistic Regression in {i} iterations: {mse_Logistic}')
    logistic_output = {
        'iterations': max_iteration,
        'accuracy': log_accuracy,
        'loss': log_loss,
    }
    print('=' * 50)
    print('\t Support Vector Machine')
    # SVM for Accuracy
    svm_accuracy = []
    svm_loss = []
    for i in max_iteration:
        log2 = SVC(max_iter=i)
        log2.fit(X_train, y_train)
        y_pred3 = log2.predict(X_test)
        accuracy3 = float(accuracy_score(y_pred3, y_test))
        svm_accuracy.append(accuracy3)
        print(f'Accuracy for a SVM in {i} iterations : {accuracy3}')
        mse_Svm = float(mean_squared_error(y_pred3, y_test))
        svm_loss.append(mse_Svm)
        print(f'Mean Squared Error for a SVM in {i} iterations: {mse_Svm}')

    svm_output = {
        'max_iteration': max_iteration,
        'accuracy': svm_accuracy,
        'loss': svm_loss,
    }

    metrics = {
        'random_output': random_output,
        'decision_output': decision_output,
        'logistic_output': logistic_output,
        'svm_output': svm_output,
    }

    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    try:
        from icecream import ic
    except ImportError:
        pass
    else:
        ic(random_output)
        ic(decision_output)
        ic(logistic_output)
        ic(svm_output)

    return metrics


if __name__ == "__main__":
    run_classical_sweep()