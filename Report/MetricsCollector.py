import glob
import os
import numpy as np

PREDICTIONS = "data/Predictions/LOPO"


class MetricsCollector:
    """
    Class: MetricsCollector

    Rebuilds the per-patient metrics table (metrics_patient_info) from the saved out-of-fold predictions
    (data/Predictions/LOPO/{dataset}/{representation}/{model}/{window}/{patient}.npz).
    Rows are inserted with INSERT OR REPLACE, so running it again is safe.
    """

    @staticmethod
    def collect() -> int:
        """
        Write one row per saved fold. Returns the number of folds written.
        """
        from Metric.Metric import Metric

        files = sorted(glob.glob(f"{PREDICTIONS}/*/*/*/*/*.npz"))
        for path in files:
            dataset_name, signal_name, model_name, window_length, file_name = path.replace(os.sep, "/").split("/")[-5:]
            predictions = np.load(path)
            Metric(
                predictions["y_true"],
                predictions["y_pred"],
                dataset_name=dataset_name,
                model_name=model_name,
                model_data_domain=signal_name,
                model_window_length=int(window_length),
                probabilities=predictions["y_prob"],
                test_patient=file_name.removesuffix(".npz"),
            ).metrics_to_database()
        return len(files)
