"""
Patients reserved for hyperparameter tuning (the same for every configuration).

Rule, defined from the signals and annotations only (never from model results):
1) seizure contrast of each subject: median, over its seizures, of RMS(seizure) / RMS(interictal stretch of the same
   length, at least INTERICTAL_GAP_SECONDS from every seizure of the record, drawn with a fixed seed);
2) atypical subjects: contrast below ATYPICAL_CONTRAST (seizures that barely change, or lower, the EEG amplitude);
3) N_TUNING_PATIENTS are taken in proportion to the atypical/typical groups; within each group the subjects are
   ranked by total seizure duration and evenly spaced positions are taken (spreads the amount of data).

The result is saved with the contrasts in data/Cache/{dataset}/tuning_patients.json.
"""

import json
import os

import numpy as np

import Engine.Dataset.Dataset as Dataset
import Engine.Utils.Paths as Paths
from Engine.Dataset.DatasetTypeEnum import DatasetTypeEnum
from Engine.Preprocessor.Loader.Loader import Loader
from Engine.Preprocessor.Segmenter.Segmenter import Segmenter

N_TUNING_PATIENTS = 6

ATYPICAL_CONTRAST = 1.25

RANDOM_SEED = 42


def tuning_patients(dataset_type: DatasetTypeEnum) -> list[str]:
    path = Paths.tuning_patients_file(dataset_type.name)

    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)["tuning_patients"]

    seizure_seconds, contrast = seizure_statistics(dataset_type)

    by_duration = lambda p: (seizure_seconds[p], p)
    atypical = sorted((p for p in contrast if contrast[p] < ATYPICAL_CONTRAST), key=by_duration)
    typical = sorted((p for p in contrast if contrast[p] >= ATYPICAL_CONTRAST), key=by_duration)

    n_atypical = int(round(N_TUNING_PATIENTS * len(atypical) / len(contrast)))
    chosen = sorted(evenly_spaced(atypical, n_atypical) + evenly_spaced(typical, N_TUNING_PATIENTS - n_atypical))

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(
            {
                "tuning_patients": chosen,
                "rule": __doc__.strip(),
                "atypical_contrast_threshold": ATYPICAL_CONTRAST,
                "atypical": atypical,
                "contrast": {p: round(contrast[p], 3) for p in sorted(contrast)},
                "seizure_seconds": {p: seizure_seconds[p] for p in sorted(seizure_seconds)},
            },
            f,
            indent=2,
        )

    return chosen


def evaluation_patients(dataset_name: str) -> list[str] | None:
    """
    Subjects left for the leave-one-patient-out evaluation (every subject of tuning_patients.json except the tuning
    patients), or None while that file does not exist (it is only read here, never computed).
    """
    path = Paths.tuning_patients_file(dataset_name)
    if not os.path.exists(path):
        return None

    with open(path) as f:
        saved = json.load(f)

    return sorted(set(saved["seizure_seconds"]) - set(saved["tuning_patients"]))


def evenly_spaced(ranked: list, k: int) -> list:
    """
    k evenly spaced positions (centres of k equal strata) of a ranked list.
    """
    n = len(ranked)
    return [ranked[int((2 * i + 1) * n / (2 * k))] for i in range(k)]


def seizure_statistics(dataset_type: DatasetTypeEnum) -> tuple[dict, dict]:
    """
    Total seizure duration (s) and seizure contrast (median RMS ratio) of each subject.
    """
    rng = np.random.default_rng(RANDOM_SEED)
    seizure_seconds, ratios = {}, {}

    for summary in Loader.load_anomalous_summaries(dataset_type=dataset_type):
        subject = Dataset.subject_of(summary.dataset_name, summary.record_name)
        raw = summary.read_edf()

        for start, end in zip(summary.start_occurrence, summary.end_occurrence):
            length = end - start
            seizure_seconds[subject] = seizure_seconds.get(subject, 0) + length

            candidates = Segmenter.interictal_window_starts(summary, length)
            if len(candidates) == 0:
                continue

            t0 = int(rng.choice(candidates))
            seizure = raw.get_data(tmin=start, tmax=end)
            interictal = raw.get_data(tmin=t0, tmax=t0 + length)
            ratios.setdefault(subject, []).append(np.sqrt((seizure**2).mean() / (interictal**2).mean()))

        raw.close()

    contrast = {subject: float(np.median(values)) for subject, values in ratios.items()}

    return seizure_seconds, contrast
