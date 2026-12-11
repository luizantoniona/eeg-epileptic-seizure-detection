import fcntl
import json
import os
import signal
import subprocess
import sys
import time

import Engine.Utils.Paths as Paths
from Engine.Queue.Process import Process
from Engine.Queue.Queue import QUEUE_DIR
from Engine.Queue.Queue import Queue
from Engine.Queue.Queue import now
from Engine.Queue.QueueItem import DEFAULT_DATASET

RUNNER_LOCK = f"{QUEUE_DIR}/runner.lock"
RUNNER_FILE = f"{QUEUE_DIR}/runner.json"
STOP_AFTER_CURRENT = f"{QUEUE_DIR}/stop_after_current"
LOG_DIR = Paths.LOGS
QUEUE_LOG = f"{LOG_DIR}/queue.log"
RUNNER_OUTPUT = f"{LOG_DIR}/runner.out"
WAIT_SECONDS = 60
REPOSITORY = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class QueueRunner:
    """
    Runs the queue items in order, one training process at a time, detached from the terminal and the GUI.

    - One runner per machine: an exclusive lock (flock) on data/Queue/runner.lock, released by the system when the
      runner dies (even when killed), never inherited by the training process.
    - Each training process runs in its own process group (killing the group leaves no TensorFlow child behind);
      its host, pid and start time are saved in the item, so it can be identified and stopped from any session.
    - A finished item is "done" (exit 0) or "failed" (the runner stops and keeps the item). Stopped, skipped or
      cut-off items are "interrupted" and run again later, resuming from the saved trials, tuning and folds.
    """

    @staticmethod
    def log(message: str):
        """
        Append a timestamped event to data/logs/queue.log.
        """
        os.makedirs(LOG_DIR, exist_ok=True)
        with open(QUEUE_LOG, "a") as f:
            f.write(f"{now()} {message}\n")

    @staticmethod
    def info() -> dict | None:
        """
        Runner record (pid, host, start), or None when no runner is alive.
        """
        if not os.path.exists(RUNNER_FILE):
            return None

        try:
            with open(RUNNER_FILE) as f:
                runner = json.load(f)
        except (json.JSONDecodeError, OSError):
            # Written by a runner that is starting (or not yet visible on a network volume).
            return None

        return runner if Process.is_same(runner["pid"], runner["process_start"], runner["host"]) else None

    @staticmethod
    def start_detached() -> str:
        """
        Start the runner in the background (its own session), unless one is already active.
        """
        runner = QueueRunner.info()
        if runner:
            return f"runner already active (pid {runner['pid']}, since {runner['started']})"

        os.makedirs(LOG_DIR, exist_ok=True)
        with open(RUNNER_OUTPUT, "a") as output:
            process = subprocess.Popen([sys.executable, "-u", "cli.py", "queue", "run"], cwd=REPOSITORY, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)

        return f"runner started (pid {process.pid})"

    @staticmethod
    def recover():
        """
        Items left as "running" whose process no longer exists (runner killed, machine turned off) become interrupted.
        """
        for item in Queue.load():
            if item.status == "running" and not Process.is_same(item.pid, item.process_start, item.host):
                Queue.update(item.id, "process gone: interrupted", status="interrupted", pid=None, process_start=None, stop_request=None)
                QueueRunner.log(f"item {item.id} ({item.label()}) process gone: interrupted")

    @staticmethod
    def run():
        """
        Runner loop (foreground). Use start_detached() to run it in the background.
        """
        os.makedirs(QUEUE_DIR, exist_ok=True)
        lock = open(RUNNER_LOCK, "w")

        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            runner = QueueRunner.info()
            print(f"runner already active (pid {runner['pid'] if runner else '?'}, since {runner['started'] if runner else '?'})")
            return

        with open(RUNNER_FILE, "w") as f:
            json.dump({"pid": os.getpid(), "host": Process.host(), "process_start": Process.start_time(os.getpid()), "started": now()}, f, indent=2)
        QueueRunner.log(f"runner started (pid {os.getpid()})")
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))

        try:
            QueueRunner.loop()
        except (KeyboardInterrupt, SystemExit):
            QueueRunner.log("runner interrupted; a training process started by it keeps running (use stop to end it)")
        finally:
            os.remove(RUNNER_FILE)
            lock.close()

    @staticmethod
    def loop():
        """
        Run the items until the queue is empty, a stop is requested or an item fails; waits while a training process
        started outside the runner is alive.
        """
        waiting_logged = False

        while True:
            if os.path.exists(STOP_AFTER_CURRENT):
                os.remove(STOP_AFTER_CURRENT)
                QueueRunner.log("runner stopped (requested after the current item)")
                return

            QueueRunner.recover()
            others = Process.training_processes()
            if others:
                if not waiting_logged:
                    QueueRunner.log(f"waiting for training process(es) {others} started outside this runner")
                    waiting_logged = True
                time.sleep(WAIT_SECONDS)
                continue

            waiting_logged = False

            item = Queue.next_runnable()
            if item is None:
                QueueRunner.log("queue empty: runner stopped")
                return

            if not QueueRunner.run_item(item.id):
                return

    @staticmethod
    def run_item(item_id: int) -> bool:
        """
        Train one item. Returns False when the runner must stop.
        """
        item = Queue.get(item_id)
        prefix = f"{item.dataset}_" if item.dataset != DEFAULT_DATASET else ""
        log = f"{LOG_DIR}/train_{prefix}{item.domain}{item.window}_{'_'.join(item.models)}.log"
        command = [sys.executable, "-u", "cli.py", "train", "--dataset", item.dataset, "--domains", item.domain, "--windows", str(item.window), "--models", *item.models]

        with open(log, "a") as output:
            output.write(f"\n##### QUEUE item {item.id} started {now()} #####\n")
            output.flush()
            process = subprocess.Popen(command, cwd=REPOSITORY, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)

        Queue.update(item.id, f"started (pid {process.pid})", status="running", started=now(), finished=None, exit_code=None, host=Process.host(), pid=process.pid, process_start=Process.start_time(process.pid), log=log, stop_request=None)
        QueueRunner.log(f"start item {item.id} ({item.label()}) pid {process.pid}")

        exit_code = process.wait()
        request = Queue.get(item.id).stop_request
        values = dict(finished=now(), exit_code=exit_code, pid=None, process_start=None, stop_request=None)

        if request in ("stop", "skip"):
            Queue.update(item.id, f"{request}ped (exit {exit_code})", status="interrupted", **values)
            QueueRunner.log(f"item {item.id} ({item.label()}) {request}ped by request (exit {exit_code})")
            if request == "skip":
                Queue.move_to_end(item.id)
                return True

            QueueRunner.log("runner stopped by request")
            return False

        if exit_code == 0:
            Queue.update(item.id, "done", status="done", **values)
            QueueRunner.log(f"end item {item.id} ({item.label()}) done")
            return True

        Queue.update(item.id, f"failed (exit {exit_code})", status="failed", **values)
        QueueRunner.log(f"item {item.id} ({item.label()}) failed (exit {exit_code}): runner stopped, item kept in the queue")
        return False

    @staticmethod
    def describe_running() -> str:
        """
        One-line description of the running item (shown before stopping it).
        """
        item = Queue.running()
        if item is None:
            return "no queue item is running"

        elapsed = ""
        if Process.is_same(item.pid, item.process_start, item.host):
            elapsed = f", running for {Process.elapsed_text(item.process_start)}"

        return f"item {item.id} ({item.label()}) pid {item.pid} on {item.host}{elapsed}"

    @staticmethod
    def request_stop_after_current() -> str:
        """
        Ask the runner to stop when the current item ends.
        """
        if not QueueRunner.info():
            return "no runner active"

        os.makedirs(QUEUE_DIR, exist_ok=True)
        open(STOP_AFTER_CURRENT, "w").close()
        QueueRunner.log("stop after the current item requested")
        return "the runner will stop after the current item"

    @staticmethod
    def stop_current(request: str) -> str:
        """
        request = "stop" (interrupt the item and stop the runner) or "skip" (interrupt the item, move it to the end
        and continue). The process is identified by host + pid + start time before being killed.
        """
        item = Queue.running()
        if item is None:
            runner = QueueRunner.info()
            if request == "stop" and runner:
                # Idle runner (e.g. waiting for a process started outside the queue): stop the runner itself.
                outcome = Process.terminate(runner["pid"], group=False)
                QueueRunner.log(f"idle runner pid {runner['pid']} {outcome} by request")
                return f"no item running; runner {outcome}"

            return "no queue item is running"

        if item.host != Process.host():
            return f"item {item.id} is running on {item.host}: stop it there"

        if not Process.is_same(item.pid, item.process_start, item.host):
            QueueRunner.recover()
            return f"item {item.id}: its process no longer exists (marked as interrupted)"

        runner_alive = QueueRunner.info() is not None
        Queue.update(item.id, f"{request} requested", stop_request=request)
        QueueRunner.log(f"{request} requested for item {item.id} ({item.label()}) pid {item.pid}")
        # The runner reads stop_request when the process ends, so it marks the item and stops (or continues on skip).
        outcome = Process.terminate(item.pid, group=True)
        QueueRunner.log(f"item {item.id} pid {item.pid} {outcome}")

        if not runner_alive:
            # Nobody is waiting for the process: record the interruption here.
            Queue.update(item.id, f"{request}ped without runner", status="interrupted", finished=now(), pid=None, process_start=None, stop_request=None)
            if request == "skip":
                Queue.move_to_end(item.id)

        return f"item {item.id} ({item.label()}) {outcome}"

    @staticmethod
    def stop_external(pid: int) -> str:
        """
        Stop a training process started outside the queue (after checking that it is a training process).
        """
        if pid not in Process.training_processes():
            return f"pid {pid} is not a training process on this machine"

        if any(item.pid == pid for item in Queue.load() if item.status == "running"):
            return f"pid {pid} belongs to a queue item: use stop or skip"

        cmdline = Process.cmdline(pid)
        group = os.getpgid(pid) == pid
        outcome = Process.terminate(pid, group=group)
        QueueRunner.log(f"external training process {pid} ({cmdline}) {outcome} by request")

        return f"pid {pid} {outcome}"
