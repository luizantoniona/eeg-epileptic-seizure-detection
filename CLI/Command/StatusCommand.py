import argparse

from Engine.Queue.Process import Process
from Engine.Queue.Progress import Progress
from Engine.Queue.Queue import Queue
from Engine.Queue.QueueRunner import QueueRunner

DONE_SHOWN = 10


class StatusCommand:
    """
    Runner, training in progress, errors (only when there are any), pending and finished queue items.
    """

    NAME = "status"
    HELP = "runner, training in progress, errors, pending and finished queue items"

    @staticmethod
    def add_arguments(parser: argparse.ArgumentParser):
        """
        --all shows every finished item.
        """
        parser.add_argument("--all", action="store_true", help=f"show every finished item (default: last {DONE_SHOWN})")

    @staticmethod
    def execute(args: argparse.Namespace):
        """
        Print the runner, the item in progress (model, phase, epoch, log), errors, pending and finished items.
        """
        QueueRunner.recover()
        items = Queue.load()

        print("== Runner")
        runner = QueueRunner.info()
        print(f"active (pid {runner['pid']}, since {runner['started']})" if runner else "stopped")

        print("== Running")
        item = next((i for i in items if i.status == "running"), None)
        errors = []

        if item:
            elapsed = Process.elapsed_text(item.process_start) if Process.is_same(item.pid, item.process_start, item.host) else "?"
            print(f"Item:     {item.id} · {item.dataset} · {item.domain} · {item.window} s · models: {' '.join(item.models)} (pid {item.pid} on {item.host}, {elapsed})")

            progress = Progress.read(item.log, item.domain, item.window, item.models, item.dataset)
            errors = progress["errors"]

            if progress["model"]:
                print(f"Model:    {progress['model']} ({progress['position']})")
            if progress["phase"] == "tuning":
                best = f"{progress['best_val_loss']:.4f}" if progress["best_val_loss"] is not None else "-"
                print(f"Phase:    tuning - trial {progress['trial'] or '?'}/{progress['trials_total'] or '?'}, inner fold {progress['inner_fold']}/{progress['inner_folds_total']}, best val_loss so far: {best}")
            elif progress["phase"] == "folds":
                print(f"Phase:    folds - {progress['folds_done']}/{progress['folds_total']} done, current: {progress['current_fold']}")
            else:
                print(f"Phase:    {progress['phase']}")

            if progress.get("epoch"):
                loss = f"{progress['last_val_loss']:.4f}" if progress["last_val_loss"] is not None else "-"
                print(f"Epoch:    {progress['epoch']} (last val_loss: {loss})")

            print(f"Log:      {item.log}")
        else:
            print("no queue item running")

        external = [pid for pid in Process.training_processes() if not (item and pid == item.pid)]
        for pid in external:
            print(f"Outside the queue: pid {pid} ({Process.cmdline(pid)})")

        if errors:
            print("== Errors in the log")
            for line in errors:
                print(line)

        print("== Pending")
        pending = [i for i in items if i.status in ("pending", "interrupted", "failed")]
        for i in pending:
            tag = "" if i.status == "pending" else f"  [{i.status}]"
            print(f"{i.id:>3}  {i.label()}{tag}")

        if not pending:
            print("none")

        print("== Done")
        done = [i for i in items if i.status == "done"]
        for i in done if args.all else done[-DONE_SHOWN:]:
            print(f"{i.id:>3}  {i.label():<30}  {i.started} -> {i.finished}")

        if not done:
            print("none")
