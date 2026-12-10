from functools import cache

import pandas as pd

import Engine.Utils.Commons as cm
import Engine.Utils.Paths as Paths
from Engine.Report.ResultsSummary import METRICS
from Engine.Report.ResultsSummary import ResultsSummary


class PatientResults:
    """
    Per-patient metrics of the complete configurations (accuracy-like metrics in %, AUC in [0, 1]), read once per
    configuration. Every complete configuration has the same test patients, so the tables are paired by patient.
    """

    @staticmethod
    @cache
    def table(model_name: str, signal_name: str, window_length: int) -> pd.DataFrame | None:
        """
        Test patients × metrics of one configuration, or None when the configuration is not complete.
        The returned table is shared (cached): callers must not modify it.
        """
        dataset_name = cm.datasets().name

        if not ResultsSummary.configuration(dataset_name, signal_name, model_name, window_length)["complete"]:
            return None

        patients = ResultsSummary.patients(dataset_name, signal_name, model_name, window_length)
        return pd.DataFrame(patients).set_index("patient")[METRICS]

    @staticmethod
    def configurations() -> list[tuple[str, str, int]]:
        """
        Every (architecture, representation, window), in the order of the tables: architecture, representation, window.
        """
        return [(model.name, signal.name, window) for model in cm.models() for signal in cm.signals() for window in cm.windows()]

    @staticmethod
    def tuning_selection() -> dict:
        """
        Content of tuning_patients.json: tuning patients, rule, threshold, atypical subjects, seizure contrast and total
        seizure duration of every subject.
        """
        selection = ResultsSummary.read_json(Paths.tuning_patients_file(cm.datasets().name))
        if selection is None:
            raise FileNotFoundError("tuning_patients.json not found: run the training (or the tuning) first")

        return selection

    @staticmethod
    def long_table() -> pd.DataFrame:
        """
        One row per complete configuration × test patient, with every metric.
        """
        rows = []

        for model_name, signal_name, window_length in PatientResults.configurations():
            table = PatientResults.table(model_name, signal_name, window_length)
            if table is None:
                continue

            for patient, values in table.iterrows():
                rows.append({"architecture": model_name, "representation": signal_name, "window": window_length, "patient": patient, **values.to_dict()})

        return pd.DataFrame(rows)
