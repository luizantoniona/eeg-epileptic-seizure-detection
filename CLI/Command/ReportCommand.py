import argparse


class ReportCommand:
    """
    Results of the finished configurations as CSV files: folds, configurations, test patients, hyperparameters,
    Friedman tests with the Nemenyi post hoc test (paired by test patient, Holm's correction) and the tuning patients.
    Written to data/Report/{dataset}/, rebuilt on every run. Run `collect` first when results came from other machines.
    """

    NAME = "report"
    HELP = "CSV files with the results of the finished configurations (data/Report)"

    @staticmethod
    def add_arguments(parser: argparse.ArgumentParser):
        """
        The report has no options.
        """

    @staticmethod
    def execute(args: argparse.Namespace):
        """
        Write the report and print the files written.
        """
        from Engine.Report.Report import Report

        for path in Report.run():
            print(path)
