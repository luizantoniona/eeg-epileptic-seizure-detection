import pandas as pd
import scikit_posthocs as sp
from scipy.stats import friedmanchisquare
from statsmodels.stats.multitest import multipletests

import Engine.Utils.Commons as cm
from Engine.Report.PatientResults import PatientResults

ALPHA = 0.05

# Compared factor -> names of the fixed factors that define each test
FACTORS = {
    "window": ("Architecture", "Representation"),
    "representation": ("Architecture", "Window"),
    "architecture": ("Representation", "Window"),
}


class FriedmanNemenyi:
    """
    Friedman test with the Nemenyi post hoc test, paired by test patient (every configuration is evaluated on the same
    test patients of the leave-one-patient-out cross-validation, so the patient is the unit of analysis).
    A family holds every test of one compared factor (one test per combination of the other two factors, e.g. the
    windows of each architecture × representation); the Friedman p-values of a family are adjusted with Holm's method,
    and the Nemenyi test already accounts for the pairs within a test.
    """

    @staticmethod
    def groups(factor: str) -> dict[tuple, dict]:
        """
        Tests of a factor: fixed levels -> {compared level: (architecture, representation, window)}. Levels are the
        architecture and representation names and the window length in seconds.
        """
        models = [model.name for model in cm.models()]
        signals = [signal.name for signal in cm.signals()]
        windows = cm.windows()

        if factor == "window":
            return {(model, signal): {window: (model, signal, window) for window in windows} for model in models for signal in signals}

        if factor == "representation":
            return {(model, window): {signal: (model, signal, window) for signal in signals} for model in models for window in windows}

        return {(signal, window): {model: (model, signal, window) for model in models} for signal in signals for window in windows}

    @staticmethod
    def values(columns: dict[str, tuple[str, str, int]], metric: str) -> pd.DataFrame | None:
        """
        Test patients × compared levels of one metric, or None when a configuration is missing.
        """
        tables = {level: PatientResults.table(*configuration) for level, configuration in columns.items()}
        if any(table is None for table in tables.values()):
            return None

        return pd.DataFrame({level: table[metric] for level, table in tables.items()})

    @staticmethod
    def test(values: pd.DataFrame) -> dict:
        """
        Friedman statistic and p-value, mean of each level, mean rank of each level (1 = best) and the Nemenyi p-value
        of every pair.
        """
        statistic, p_value = friedmanchisquare(*[values[level] for level in values.columns])
        nemenyi = sp.posthoc_nemenyi_friedman(values.to_numpy())

        return {
            "patients": len(values),
            "statistic": float(statistic),
            "p_value": float(p_value),
            "mean": values.mean(),
            "ranks": values.rank(axis=1, ascending=False).mean(),
            "nemenyi": nemenyi.set_axis(values.columns, axis=0).set_axis(values.columns, axis=1),
        }

    @staticmethod
    def family(factor: str, metric: str) -> list[dict]:
        """
        Every test of a factor for one metric, with the Holm-adjusted p-values. Tests with a missing configuration are
        left out (and reported).
        """
        tests = []

        for fixed, columns in FriedmanNemenyi.groups(factor).items():
            values = FriedmanNemenyi.values(columns, metric)
            if values is None:
                print(f"{factor} test {' - '.join(map(str, fixed))}: missing configuration, left out")
                continue

            tests.append({"factor": factor, "fixed": fixed, "metric": metric, **FriedmanNemenyi.test(values)})

        if tests:
            adjusted = multipletests([test["p_value"] for test in tests], method="holm")[1]
            for test, p_holm in zip(tests, adjusted):
                test["p_holm"] = float(p_holm)
                test["significant"] = test["p_holm"] < ALPHA

        return tests

    @staticmethod
    def overall(metric: str) -> dict | None:
        """
        Friedman/Nemenyi test of all complete configurations together (ranking of the configurations), or None when
        fewer than three are complete. "configurations" maps each level to its (architecture, representation, window).
        """
        configurations = {}

        for model, signal, window in PatientResults.configurations():
            if PatientResults.table(model, signal, window) is not None:
                configurations[f"{model} {signal} {window}"] = (model, signal, window)

        if len(configurations) < 3:
            return None

        test = FriedmanNemenyi.test(FriedmanNemenyi.values(configurations, metric))
        return {"factor": "configuration", "metric": metric, "configurations": configurations, **test}

    @staticmethod
    def significant_pairs(test: dict) -> list[tuple[str, str, float]]:
        """
        Pairs that differ in the Nemenyi test (p < ALPHA), only when the Friedman test (Holm-adjusted) is significant.
        Each pair is (better level, worse level, p-value), the better level having the lower mean rank.
        """
        if not test["significant"]:
            return []

        levels = list(test["nemenyi"].columns)
        pairs = []

        for i, first in enumerate(levels):
            for second in levels[i + 1:]:
                p_value = float(test["nemenyi"].loc[first, second])
                if p_value >= ALPHA:
                    continue

                better, worse = (first, second) if test["ranks"][first] <= test["ranks"][second] else (second, first)
                pairs.append((better, worse, p_value))

        return pairs
