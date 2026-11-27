import argparse
from Report.MetricsCollector import MetricsCollector


class CollectCommand:
    """
    Class: CollectCommand

    Rebuilds the per-patient metrics table (metrics_patient_info) from the saved out-of-fold predictions.
    Used to merge results produced on different machines: copy their data/Predictions/ folders here and run it.
    """

    NAME = "collect"
    HELP = "rebuild the per-patient metrics table from the saved predictions (merges machines)"

    @staticmethod
    def add_arguments(parser: argparse.ArgumentParser):
        pass

    @staticmethod
    def execute(args: argparse.Namespace):
        count = MetricsCollector.collect()
        print(f"{count} folds written to metrics_patient_info")
