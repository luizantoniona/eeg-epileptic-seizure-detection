"""
Folders and files under data/, the root of every input and output of the experiments.
"""

DATA = "data"

CACHE = f"{DATA}/Cache"
LOGS = f"{DATA}/logs"
PREDICTIONS = f"{DATA}/Predictions"
QUEUE = f"{DATA}/Queue"
REPORT = f"{DATA}/Report"

DATABASE = f"{DATA}/eeg_data.db"


def dataset_dir(dataset_name: str) -> str:
    """
    Folder of the raw recordings of a dataset (e.g. data/CHBMIT).
    """
    return f"{DATA}/{dataset_name}"


def tuning_patients_file(dataset_name: str) -> str:
    """
    Tuning patients and seizure statistics of every subject of a dataset.
    """
    return f"{CACHE}/{dataset_name}/tuning_patients.json"


def configuration_dir(kind: str, dataset_name: str, signal_name: str, model_name: str, window_length: int) -> str:
    """
    Folder of the outputs of one configuration. kind: Models, Predictions, Hyperparameters, Tuner or Continuous.
    """
    return f"{DATA}/{kind}/{dataset_name}/{signal_name}/{model_name}/{window_length}"
