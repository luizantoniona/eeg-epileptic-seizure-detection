import os
import shutil

import pandas as pd

import Engine.Utils.Commons as cm
import Engine.Utils.Paths as Paths
from Engine.Report.PatientResults import PatientResults
from Engine.Report.ResultsSummary import METRICS
from Engine.Report.ResultsSummary import ResultsSummary
from Engine.Report.Statistics.FriedmanNemenyi import FACTORS
from Engine.Report.Statistics.FriedmanNemenyi import FriedmanNemenyi

OUTPUT = Paths.REPORT
STATISTICS_METRICS = ["accuracy", "auc"]
KEYS = ["architecture", "representation", "window"]


class Report:
    """
    Results of the finished configurations as CSV files, written to data/Report/{dataset}/ (the folder is rebuilt on
    every run):

        results/folds.csv            one row per configuration × test patient (metrics, confusion matrix, run info)
        results/configurations.csv   one row per configuration (mean and standard deviation across test patients)
        results/patients.csv         one row per test patient over the complete configurations
        hyperparameters.csv          hyperparameters selected by the tuning and tuning time of each configuration
        statistics/friedman.csv      Friedman test of each factor (Holm-adjusted per factor) and of all configurations
        statistics/nemenyi.csv       Nemenyi p-value of every pair of every test
        statistics/ranks.csv         mean and mean rank (1 = best) of every level of every test
        tuning_patients.csv          seizure contrast, seizure duration and role of every subject

    Statistics use only complete configurations (run `cli.py collect` first when results came from other machines).
    """

    @staticmethod
    def run() -> list[str]:
        """
        Write every output and return the files written.
        """
        folder = f"{OUTPUT}/{cm.datasets().name}"
        if os.path.isdir(folder):
            shutil.rmtree(folder)

        tables = {
            "results/folds.csv": Report.folds(),
            "results/configurations.csv": Report.configurations(),
            "results/patients.csv": Report.patients(),
            "hyperparameters.csv": Report.hyperparameters(),
            **Report.statistics(),
            "tuning_patients.csv": Report.tuning_patients(),
        }

        written = []
        for name, table in tables.items():
            path = f"{folder}/{name}"
            os.makedirs(os.path.dirname(path), exist_ok=True)
            table.to_csv(path, index=False, float_format="%.10g")
            written.append(path)

        return written

    @staticmethod
    def folds() -> pd.DataFrame:
        """
        Metrics, confusion matrix and run info of every fold with results.
        """
        rows = []

        for model, signal, window in PatientResults.configurations():
            for patient in ResultsSummary.patients(cm.datasets().name, signal, model, window):
                rows.append({"architecture": model, "representation": signal, "window": window, **patient})

        return pd.DataFrame(rows)

    @staticmethod
    def configurations() -> pd.DataFrame:
        """
        Mean and standard deviation of each metric, folds and times of every configuration with results.
        """
        rows = []

        for summary in ResultsSummary.configurations():
            row = {"architecture": summary["model"], "representation": summary["domain"], "window": summary["window"]}
            row.update({key: summary[key] for key in ("folds", "expected_folds", "complete")})

            for metric in METRICS:
                row[f"{metric}_mean"], row[f"{metric}_std"] = summary[metric] if summary[metric] else (None, None)

            row.update({key: summary[key] for key in ("tuning_seconds", "fold_seconds", "total_seconds", "hosts", "environments")})
            rows.append(row)

        return pd.DataFrame(rows)

    @staticmethod
    def patients() -> pd.DataFrame:
        """
        Each test patient over the complete configurations: mean, minimum and maximum accuracy, mean of the other
        metrics and number of configurations with an AUC below 0.5.
        """
        rows = []
        results = PatientResults.long_table()

        if results.empty:
            return pd.DataFrame(rows)

        for patient, values in results.groupby("patient"):
            row = {"patient": patient, "configurations": len(values)}
            row.update({"accuracy_mean": values["accuracy"].mean(), "accuracy_min": values["accuracy"].min(), "accuracy_max": values["accuracy"].max()})
            row.update({f"{metric}_mean": values[metric].mean() for metric in METRICS if metric != "accuracy"})
            row["auc_below_0.5"] = int((values["auc"] < 0.5).sum())
            rows.append(row)

        return pd.DataFrame(rows)

    @staticmethod
    def hyperparameters() -> pd.DataFrame:
        """
        Selected hyperparameters (one column each) and tuning time of every configuration with tuning.
        """
        rows = []

        for model, signal, window in PatientResults.configurations():
            saved = ResultsSummary.tuning(cm.datasets().name, signal, model, window)
            if not saved:
                continue

            rows.append({"architecture": model, "representation": signal, "window": window, "tuning_seconds": saved.get("tuning_seconds"), **saved["hyperparameters"]})

        return pd.DataFrame(rows)

    @staticmethod
    def statistics() -> dict[str, pd.DataFrame]:
        """
        Friedman, Nemenyi and rank tables of every test of every factor, plus the test of all configurations.
        """
        friedman, nemenyi, ranks = [], [], []
        tests = [test for factor in FACTORS for metric in STATISTICS_METRICS for test in FriedmanNemenyi.family(factor, metric)]

        overall = FriedmanNemenyi.overall("accuracy")
        if overall is not None:
            tests.append({**overall, "fixed": (), "p_holm": None, "significant": None})

        for test in tests:
            fixed = dict(zip([name.lower() for name in FACTORS.get(test["factor"], ())], test["fixed"]))
            key = {"factor": test["factor"], **{column: fixed.get(column) for column in KEYS}, "metric": test["metric"]}

            friedman.append({**key, **{name: test[name] for name in ("patients", "statistic", "p_value", "p_holm", "significant")}})

            levels = list(test["nemenyi"].columns)
            for i, first in enumerate(levels):
                ranks.append({**key, "level": first, "mean": float(test["mean"][first]), "mean_rank": float(test["ranks"][first])})
                for second in levels[i + 1:]:
                    nemenyi.append({**key, "level_1": first, "level_2": second, "p_value": float(test["nemenyi"].loc[first, second])})

        return {
            "statistics/friedman.csv": pd.DataFrame(friedman),
            "statistics/nemenyi.csv": pd.DataFrame(nemenyi),
            "statistics/ranks.csv": pd.DataFrame(ranks),
        }

    @staticmethod
    def tuning_patients() -> pd.DataFrame:
        """
        Seizure contrast, total seizure duration, atypical flag and role (tuning or evaluation) of every subject.
        """
        selection = PatientResults.tuning_selection()
        threshold = selection["atypical_contrast_threshold"]

        rows = []
        for subject, contrast in selection["contrast"].items():
            rows.append({
                "subject": subject,
                "contrast": contrast,
                "seizure_seconds": selection["seizure_seconds"][subject],
                "atypical": contrast < threshold,
                "role": "tuning" if subject in selection["tuning_patients"] else "evaluation",
            })

        return pd.DataFrame(rows)
