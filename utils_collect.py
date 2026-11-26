import glob
import os
import numpy as np
from Metric.Metric import Metric

# Rebuild the per-patient metrics table (metrics_patient_info) from the saved out-of-fold predictions.
# Used to merge results produced on different machines: copy their data/Predictions/ folders here and run this script.
# Rows are inserted with INSERT OR REPLACE, so running it again is safe.
PREDICTIONS = "data/Predictions/LOPO"


def collect():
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
    print(f"{len(files)} folds written to metrics_patient_info")


if __name__ == "__main__":
    collect()
