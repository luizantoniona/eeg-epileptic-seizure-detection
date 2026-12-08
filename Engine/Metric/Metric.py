import numpy as np
from sklearn.metrics import roc_auc_score

from Engine.Database.DatabaseMetrics import DatabaseMetrics


def safe_division(numerator, denominator) -> float:
    """
    numerator / denominator, or 0 when the denominator is 0.
    """
    return numerator / denominator if denominator else 0.0


def compute_metrics(true_positives: int, true_negatives: int, false_positives: int, false_negatives: int) -> dict:
    """
    Compute classification metrics with seizure as the positive class.
    """
    total = true_positives + true_negatives + false_positives + false_negatives

    accuracy = safe_division(true_positives + true_negatives, total)
    precision = safe_division(true_positives, true_positives + false_positives)
    sensitivity = safe_division(true_positives, true_positives + false_negatives)
    specificity = safe_division(true_negatives, true_negatives + false_positives)
    false_positive_rate = safe_division(false_positives, false_positives + true_negatives)
    f1_score = safe_division(2 * precision * sensitivity, precision + sensitivity)

    return {
        "accuracy": accuracy,
        "precision": precision,
        "sensitivity": sensitivity,
        "specificity": specificity,
        "true_positive_rate": sensitivity,
        "false_positive_rate": false_positive_rate,
        "f1_score": f1_score,
    }


class Metric:
    """
    Binary classification metrics where label 1 = seizure (positive class) and 0 = normal.
    """

    def __init__(self, test, predictions, dataset_name: str, model_name: str, model_data_domain: str, model_window_length: int, probabilities=None, test_patient: str = ""):
        self.dataset_name = dataset_name
        self.model_name = model_name
        self.model_data_domain = model_data_domain
        self.model_window_length = model_window_length
        self.test_patient = test_patient

        y_true = np.asarray(test).astype(int).ravel()
        y_pred = np.asarray(predictions).astype(int).ravel()

        self.true_positives = int(np.sum((y_true == 1) & (y_pred == 1)))
        self.true_negatives = int(np.sum((y_true == 0) & (y_pred == 0)))
        self.false_positives = int(np.sum((y_true == 0) & (y_pred == 1)))
        self.false_negatives = int(np.sum((y_true == 1) & (y_pred == 0)))
        self.total_samples = len(y_true)

        metrics = compute_metrics(self.true_positives, self.true_negatives, self.false_positives, self.false_negatives)
        self.accuracy = metrics["accuracy"]
        self.precision = metrics["precision"]
        self.sensitivity = metrics["sensitivity"]
        self.specificity = metrics["specificity"]
        self.true_positive_rate = metrics["true_positive_rate"]
        self.false_positive_rate = metrics["false_positive_rate"]
        self.f1_score = metrics["f1_score"]

        self.auc = None
        if probabilities is not None and len(np.unique(y_true)) == 2:
            self.auc = float(roc_auc_score(y_true, np.asarray(probabilities).ravel()))

    def all_metrics(self):
        """
        Print every metric of the test patient.
        """
        print(f"[Test Patient]: {self.test_patient}")
        print(f"[True Positives]: {self.true_positives}")
        print(f"[True Negatives]: {self.true_negatives}")
        print(f"[False Positives]: {self.false_positives}")
        print(f"[False Negatives]: {self.false_negatives}")
        print(f"[Total Samples]: {self.total_samples}")
        print(f"[Accuracy]: {self.accuracy}")
        print(f"[Precision]: {self.precision}")
        print(f"[Sensitivity]: {self.sensitivity}")
        print(f"[Specificity]: {self.specificity}")
        print(f"[F1-Score]: {self.f1_score}")
        print(f"[TPR]: {self.true_positive_rate}")
        print(f"[FPR]: {self.false_positive_rate}")
        print(f"[AUC]: {self.auc}")

    def metrics_to_database(self):
        """
        Store the metrics of the test patient (one row of metrics_patient_info).
        """
        database = DatabaseMetrics()
        database.insert_patient_metrics_data(
            self.dataset_name,
            self.model_name,
            self.model_data_domain,
            self.model_window_length,
            self.test_patient,
            self.accuracy,
            self.precision,
            self.sensitivity,
            self.specificity,
            self.true_positive_rate,
            self.false_positive_rate,
            self.f1_score,
            self.auc,
            self.true_positives,
            self.true_negatives,
            self.false_positives,
            self.false_negatives,
            self.total_samples,
        )
