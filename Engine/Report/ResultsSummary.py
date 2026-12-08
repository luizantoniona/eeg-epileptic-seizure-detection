import json
import os
from statistics import mean
from statistics import pstdev

import Engine.Utils.Commons as cm

METRICS = ["accuracy", "precision", "sensitivity", "specificity", "f1_score", "auc"]


class ResultsSummary:
    """
    Results of the finished folds, read from the per-patient metrics table (metrics_patient_info, filled by
    `cli.py collect`) and from the run info saved by the Trainer (fold .json and best_hyperparameters.json).
    Means and standard deviations (pstdev) are taken across test patients; accuracy-like metrics are in %.
    """

    @staticmethod
    def configurations() -> list[dict]:
        """
        One summary per configuration with results, ordered by window, representation and model.
        """
        from Engine.Database.DatabaseMetrics import DatabaseMetrics

        signal_order = [signal.name for signal in cm.signals()]
        model_order = [model.name for model in cm.models()]
        rows = DatabaseMetrics().patient_metric_configurations()
        keys = sorted(
            ((row["dataset_name"], row["model_data_domain"], row["model_name"], int(row["model_window_length"])) for row in rows),
            key=lambda key: (key[3], signal_order.index(key[1]) if key[1] in signal_order else 99, model_order.index(key[2]) if key[2] in model_order else 99),
        )
        return [ResultsSummary.configuration(*key) for key in keys]

    @staticmethod
    def configuration(dataset_name: str, signal_name: str, model_name: str, window_length: int) -> dict:
        """
        Mean and standard deviation of each metric, plus the tuning and training times of one configuration.
        A configuration is complete when it has one fold per evaluation patient of its dataset.
        """
        from Engine.Trainer.TuningPatients import evaluation_patients

        patients = ResultsSummary.patients(dataset_name, signal_name, model_name, window_length)
        tuning = ResultsSummary.tuning(dataset_name, signal_name, model_name, window_length)
        expected = evaluation_patients(dataset_name)
        summary = {
            "dataset": dataset_name,
            "domain": signal_name,
            "model": model_name,
            "window": window_length,
            "folds": len(patients),
            "expected_folds": len(expected) if expected is not None else None,
        }
        summary["complete"] = expected is not None and sorted(patient["patient"] for patient in patients) == expected

        for metric in METRICS:
            values = [patient[metric] for patient in patients if patient[metric] is not None]
            summary[metric] = (mean(values), pstdev(values)) if values else None

        fold_seconds = [patient["training_seconds"] for patient in patients if patient["training_seconds"] is not None]
        summary["fold_seconds"] = mean(fold_seconds) if fold_seconds else None
        summary["tuning_seconds"] = tuning.get("tuning_seconds") if tuning else None
        summary["total_seconds"] = (summary["tuning_seconds"] or 0) + sum(fold_seconds) if fold_seconds or summary["tuning_seconds"] else None

        hosts = sorted({patient["host"] for patient in patients if patient["host"]})
        summary["hosts"] = ", ".join(hosts)

        environments = sorted({patient["environment"] for patient in patients if patient["environment"]})
        summary["environments"] = ", ".join(environments)

        return summary

    @staticmethod
    def patients(dataset_name: str, signal_name: str, model_name: str, window_length: int) -> list[dict]:
        """
        Metrics (database) and run info (fold .json) of each test patient, ordered by patient.
        """
        from Engine.Dataset.DatasetTypeEnum import dataset_enum_by_name
        from Engine.IA.NeuralNetworkTypeEnum import neural_network_enum_by_name
        from Engine.Metric.Evaluator import Evaluator
        from Engine.Object.Signal.SignalTypeEnum import signal_enum_by_name

        evaluator = Evaluator(dataset_enum_by_name(dataset_name), neural_network_enum_by_name(model_name), signal_enum_by_name(signal_name), window_length)
        predictions_dir = cm.output_dir("Predictions", dataset_name, signal_name, model_name, window_length)

        patients = []
        for evaluation in evaluator.evaluations:
            run_info = ResultsSummary.read_json(f"{predictions_dir}/{evaluation.test_patient}.json") or {}
            machine = run_info.get("machine") or {}
            patients.append(
                {
                    "patient": evaluation.test_patient,
                    "segments": evaluation.total_samples,
                    "true_positives": evaluation.true_positives,
                    "true_negatives": evaluation.true_negatives,
                    "false_positives": evaluation.false_positives,
                    "false_negatives": evaluation.false_negatives,
                    "accuracy": evaluation.accuracy * 100,
                    "precision": evaluation.precision * 100,
                    "sensitivity": evaluation.sensitivity * 100,
                    "specificity": evaluation.specificity * 100,
                    "f1_score": evaluation.f1_score * 100,
                    "auc": evaluation.auc,
                    "epochs": run_info.get("epochs_trained"),
                    "training_seconds": run_info.get("training_seconds"),
                    "gpu_peak_memory_mb": run_info.get("gpu_peak_memory_mb"),
                    "host": machine.get("host"),
                    "environment": machine.get("environment"),
                }
            )
        return patients

    @staticmethod
    def tuning(dataset_name: str, signal_name: str, model_name: str, window_length: int) -> dict | None:
        """
        Content of best_hyperparameters.json (tuning patients, search, time, machine and selected hyperparameters).
        """
        return ResultsSummary.read_json(f"{cm.output_dir('Hyperparameters', dataset_name, signal_name, model_name, window_length)}/best_hyperparameters.json")

    @staticmethod
    def read_json(path: str) -> dict | None:
        """
        Content of a JSON file, or None when it does not exist.
        """
        if not os.path.exists(path):
            return None

        with open(path) as f:
            return json.load(f)
