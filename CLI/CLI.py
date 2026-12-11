import argparse

from CLI.Command.CollectCommand import CollectCommand
from CLI.Command.ConfigureCommand import ConfigureCommand
from CLI.Command.PredictCommand import PredictCommand
from CLI.Command.QueueCommand import QueueCommand
from CLI.Command.ReportCommand import ReportCommand
from CLI.Command.StatusCommand import StatusCommand
from CLI.Command.TrainCommand import TrainCommand

COMMANDS = [
    ConfigureCommand,
    TrainCommand,
    QueueCommand,
    StatusCommand,
    CollectCommand,
    ReportCommand,
    PredictCommand,
]


class CLI:
    """
    Builds the command-line parser from the registered commands and dispatches to the selected one.
    Each command only parses its options and calls the project modules, which are shared with the GUI.
    """

    @staticmethod
    def parser() -> argparse.ArgumentParser:
        """
        Parser with one subcommand per registered command.
        """
        parser = argparse.ArgumentParser(prog="cli.py", description="EEG epileptic seizure detection: dataset, training queue and results.")
        subparsers = parser.add_subparsers(dest="command", required=True, metavar="<command>")

        for command in COMMANDS:
            subparser = subparsers.add_parser(command.NAME, help=command.HELP, description=command.HELP)
            command.add_arguments(subparser)
            subparser.set_defaults(execute=command.execute)

        return parser

    @staticmethod
    def run(argv: list[str] | None = None):
        """
        Parse the arguments and run the selected command.
        """
        args = CLI.parser().parse_args(argv)
        args.execute(args)
