from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from Algorithm_accuracy import load_classical_metrics

METRICS_DIR = Path(__file__).resolve().parent


def plot_comparisons(metrics_path=None):
    """Load persisted classical and CNN metrics and render all six comparison plots."""
    metrics = load_classical_metrics(metrics_path=metrics_path)
    random_output = metrics['random_output']
    logistic_output = metrics['logistic_output']
    svm_output = metrics['svm_output']

    cnn_history = pd.read_csv(METRICS_DIR / 'CNN_metrics.csv')

    print(cnn_history.loc[24::25])

    # CNN and Random Forest accuracy visualiztion
    plt.figure()
    plt.plot(cnn_history.loc[24::25, ['Epoch']], cnn_history.loc[24::25, ['Val_Accuracy']], label='CNN Accuracy')
    plt.plot(random_output['N_estimators'], random_output['accuracy'], label='Random Forest Accuracy')
    plt.xlabel('Epochs')
    plt.ylabel('Accuracy')
    plt.title('Accuracy comparison between Cnn and Random Forest Algorithm')
    plt.legend()
    plt.show()
    plt.close()

    # CNN and Random Forest Loss visualization
    plt.figure()
    plt.plot(cnn_history.loc[24::25, ['Epoch']], cnn_history.loc[24::25, ['Val_Loss']], label='CNN Loss')
    plt.plot(random_output['N_estimators'], random_output['losses'], label='Random Forest Loss')
    plt.xlabel('Epochs')
    plt.ylabel('Loss')
    plt.title('Loss comparison between Cnn and Random Forest Algorithm')
    plt.legend()
    plt.show()
    plt.close()

    # Cnn and Logistic Regression accuracy algorithm
    plt.figure()
    plt.plot(cnn_history.loc[24::25, ['Epoch']], cnn_history.loc[24::25, ['Val_Accuracy']], label='CNN Accuracy')
    plt.plot(logistic_output['iterations'], logistic_output['accuracy'], label='Logistic Regression Accuracy')
    plt.xlabel('Epochs')
    plt.ylabel('Accuracy')
    plt.title('Accuracy comparison between Cnn and Logistic Regression Algorithm')
    plt.legend()
    plt.show()
    plt.close()

    # Cnn and Logistic Regression loss algorithm
    plt.figure()
    plt.plot(cnn_history.loc[24::25, ['Epoch']], cnn_history.loc[24::25, ['Val_Loss']], label='CNN Loss')
    plt.plot(logistic_output['iterations'], logistic_output['loss'], label='Logistic Regression Loss')
    plt.xlabel('Epochs')
    plt.ylabel('Accuracy')
    plt.title('Loss comparison between Cnn and Logistic Regression Algorithm')
    plt.legend()
    plt.show()
    plt.close()

    # Cnn and SVM accuracy algorithm
    plt.figure()
    plt.plot(cnn_history.loc[24::25, ['Epoch']], cnn_history.loc[24::25, ['Val_Accuracy']], label='CNN Accuracy')
    plt.plot(svm_output['max_iteration'], svm_output['accuracy'], label='SVM Accuracy')
    plt.xlabel('Epochs')
    plt.ylabel('Accuracy')
    plt.title('Accuracy comparison between Cnn and SVM Algorithm')
    plt.legend()
    plt.show()
    plt.close()

    # Cnn and SVM loss algorithm
    plt.figure()
    plt.plot(cnn_history.loc[24::25, ['Epoch']], cnn_history.loc[24::25, ['Val_Loss']], label='CNN Loss')
    plt.plot(svm_output['max_iteration'], svm_output['loss'], label='SVM Loss')
    plt.xlabel('Epochs')
    plt.ylabel('Accuracy')
    plt.title('Loss comparison between Cnn and SVM Algorithm')
    plt.legend()
    plt.show()
    plt.close()


def main(metrics_path=None):
    try:
        plot_comparisons(metrics_path=metrics_path)
    except FileNotFoundError as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())