import argparse

from Engine.Report.MetricsCollector import MetricsCollector


class CollectCommand:
    """
    Rebuilds the per-patient metrics table (metrics_patient_info) from the saved predictions.
    Each fold already writes its row when it ends; collect is used to merge results produced on other machines:
    copy their data/Predictions/ and data/Hyperparameters/ here (without overwriting) and run it.
    Every saved {patient}.npz becomes one row (INSERT OR REPLACE), so it can be run any number of times;
    rows are never deleted.
    """

    NAME = "collect"
    HELP = "rebuild the per-patient metrics table from data/Predictions (run after copying another machine's results)"

    @staticmethod
    def add_arguments(parser: argparse.ArgumentParser):
        """
        No options.
        """
        pass

    @staticmethod
    def execute(args: argparse.Namespace):
        """
        Rebuild the table and report the number of folds written.
        """
        count = MetricsCollector.collect()
        print(f"{count} folds written to metrics_patient_info")
