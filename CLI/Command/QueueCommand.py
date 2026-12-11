import argparse

from Engine.Queue.Process import Process
from Engine.Queue.Queue import Queue
from Engine.Queue.QueueRunner import QueueRunner

DESCRIPTION = """Experiment queue (data/Queue/queue.json): items run in order, one training process at a time.

  add <repr> <window> [--models ...]   add one item per model (default: CNN RNN CRNN) and start the runner
      [--dataset NAME]                 dataset to train on (default: CHBMIT)
  list                                 list the items
  remove <id>                          remove an item that is not running
  up <id> / down <id>                  move an item waiting to run one place up / down
  start                               start the runner in the background (e.g. after turning the machine on)
  run                                  run the runner in the foreground
  stop [--after-current | --pid PID]   stop the current item and the runner / stop after the current item /
                                       stop a training process started outside the queue
  skip                                 interrupt the current item, move it to the end and continue

Stopped, skipped and cut-off items are "interrupted" and resume later (saved trials, tuning and folds are reused).
stop and skip ask for confirmation (--yes to skip it)."""


class QueueCommand:
    """
    Manage the experiment queue and its runner.
    """

    NAME = "queue"
    HELP = "experiment queue: add, list, remove, up, down, start, run, stop, skip"

    @staticmethod
    def add_arguments(parser: argparse.ArgumentParser):
        """
        One subcommand per queue action.
        """
        parser.formatter_class = argparse.RawDescriptionHelpFormatter
        parser.description = DESCRIPTION
        actions = parser.add_subparsers(dest="action", required=True, metavar="<action>")

        add = actions.add_parser("add", help="add one item per model and start the runner")
        add.add_argument("domain", help="Time, PSDWelch, PSDMultitaper, Spectrogram or DWT")
        add.add_argument("window", type=int, help="1, 2, 5 or 10")
        add.add_argument("--models", nargs="+", default=["CNN", "RNN", "CRNN"])
        add.add_argument("--dataset", default="CHBMIT", help="CHBMIT or Siena (default: CHBMIT)")
        add.add_argument("--no-start", action="store_true", help="do not start the runner")

        actions.add_parser("list", help="list the items")
        remove = actions.add_parser("remove", help="remove an item that is not running")
        remove.add_argument("id", type=int)
        for direction in ("up", "down"):
            move = actions.add_parser(direction, help=f"move an item waiting to run one place {direction}")
            move.add_argument("id", type=int)
        actions.add_parser("start", help="start the runner in the background")
        actions.add_parser("run", help="run the runner in the foreground")

        stop = actions.add_parser("stop", help="stop the current item and the runner")
        stop.add_argument("--after-current", action="store_true", help="let the current item finish, then stop the runner")
        stop.add_argument("--pid", type=int, help="stop a training process started outside the queue")
        stop.add_argument("--yes", action="store_true", help="do not ask for confirmation")
        skip = actions.add_parser("skip", help="interrupt the current item, move it to the end and continue")
        skip.add_argument("--yes", action="store_true", help="do not ask for confirmation")

    @staticmethod
    def confirm(question: str, yes: bool) -> bool:
        """
        Ask for confirmation in the terminal (skipped with --yes).
        """
        if yes:
            return True

        confirmed = input(f"{question} [y/N] ").strip().lower() in ("y", "yes")
        if not confirmed:
            print("cancelled")

        return confirmed

    @staticmethod
    def execute(args: argparse.Namespace):
        """
        Run the action, reporting invalid requests as errors.
        """
        try:
            QueueCommand.dispatch(args)
        except ValueError as error:
            print(f"error: {error}")

    @staticmethod
    def dispatch(args: argparse.Namespace):
        """
        Call the Queue / QueueRunner operation of the action.
        """
        if args.action == "add":
            for item in Queue.add(args.domain, args.window, args.models, args.dataset):
                print(f"added item {item.id}: {item.label()}")
            if not args.no_start:
                print(QueueRunner.start_detached())
        elif args.action == "list":
            for item in Queue.load():
                print(f"{item.id:>3}  {item.status:<11}  {item.label():<30}  {item.finished or item.started or item.added}")
        elif args.action == "remove":
            print(f"removed item {Queue.remove(args.id).id}")
        elif args.action in ("up", "down"):
            item = Queue.move(args.id, -1 if args.action == "up" else 1)
            print(f"moved item {item.id} ({item.label()}) {args.action}")
        elif args.action == "start":
            print(QueueRunner.start_detached())
        elif args.action == "run":
            QueueRunner.run()
        elif args.action == "stop" and args.after_current:
            print(QueueRunner.request_stop_after_current())
        elif args.action == "stop" and args.pid:
            if QueueCommand.confirm(f"Stop training process {args.pid} ({Process.cmdline(args.pid)})?", args.yes):
                print(QueueRunner.stop_external(args.pid))
        elif args.action in ("stop", "skip"):
            what = "stop it and the runner" if args.action == "stop" else "interrupt it and move it to the end of the queue"
            if QueueCommand.confirm(f"{QueueRunner.describe_running()}: {what}?", args.yes):
                print(QueueRunner.stop_current(args.action))
