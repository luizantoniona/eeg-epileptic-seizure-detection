import glob
import os
import re
import threading

import Engine.Utils.Commons as cm

TRAINER_FILE = "Engine/Trainer/Trainer.py"
TUNING_FOLDS = 6
TAIL_BYTES = 4 * 2**20  # logs grow to hundreds of MB (progress bars): key lines are read from the end only
TRAINING_MARK = "##### TRAINING (LOPOCV) "
NO_GPU_MARK = "WARNING: NO GPU"  # start of Trainer.NO_GPU_WARNING (importing the Trainer would load TensorFlow)
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")
TRAINING = re.compile(re.escape(TRAINING_MARK) + r"(\w+) ")
TRIAL = re.compile(r"Running Trial #(\d+)")
BEST = re.compile(r"Best val_loss So Far: ([0-9.]+)")
FOLD = re.compile(r"===== FOLD \(test patient\) (\w+) =====")
EPOCH = re.compile(r"Epoch (\d+/\d+)")
VAL_LOSS = re.compile(r"val_loss: ([0-9.]+)")
KEY_WORDS = ("#####", "=====", "Epoch ", "Trial", "TUNING", "FOLD", "BEST", "Best", "Traceback", "Error", "patients", "USING")


class LogState:
    """
    What the progress needs from the most recent run in a log, updated line by line as the log grows.
    """

    def __init__(self):
        self.offset = 0
        self.inode = None
        self.partial = ""
        self.reset_run()

    def reset_run(self):
        """
        Forget the previous run (a new run starts at "##### PREPROCESSING").
        """
        self.started = False
        self.errors: list[str] = []
        self.reset_model(None)

    def reset_model(self, model: str | None):
        """
        Start following a new model of the run.
        """
        self.model = model
        self.trial = None
        self.inner_fold = 1
        self.best = None
        self.fold = None
        self.epoch = None
        self.val_loss = None

    def feed(self, line: str):
        """
        Update the state with one line of the log.
        """
        if "##### PREPROCESSING" in line:
            self.reset_run()
            self.started = True

        if "Traceback" in line or "FAILED" in line or NO_GPU_MARK in line:
            self.errors = (self.errors + [line])[-5:]

        if match := TRAINING.search(line):
            self.reset_model(match.group(1))
        elif match := TRIAL.search(line):
            self.trial, self.inner_fold = int(match.group(1)), 1
        elif "TUNING FOLD (validation patient)" in line:
            self.inner_fold += 1
        elif match := FOLD.search(line):
            self.fold = match.group(1)

        if match := BEST.search(line):
            self.best = float(match.group(1))

        if match := EPOCH.search(line):
            self.epoch = match.group(1)

        if match := VAL_LOSS.search(line):
            self.val_loss = float(match.group(1))


class Progress:
    """
    Progress of a training run read from its log (the most recent run in the file): current model, tuning trial and
    inner fold, or folds done, last epoch and errors. Each log is read once and then only its new part, so following a
    log of hundreds of MB costs only what was written since the previous call.
    """

    states: dict[str, LogState] = {}
    lock = threading.Lock()

    @staticmethod
    def tuner_trials() -> int | None:
        """
        TUNER_MAX_TRIALS read from the Trainer source (importing the Trainer would load TensorFlow).
        """
        try:
            with open(TRAINER_FILE) as f:
                match = re.search(r"^TUNER_MAX_TRIALS = (\d+)", f.read(), re.M)

            return int(match.group(1)) if match else None
        except OSError:
            return None

    @staticmethod
    def read_text(log_path: str, tail_bytes: int | None = None) -> str:
        """
        Text of the log (only its last tail_bytes when given), with carriage returns as line breaks.
        """
        with open(log_path, "rb") as f:
            if tail_bytes is not None:
                f.seek(max(0, os.path.getsize(log_path) - tail_bytes))
            return f.read().decode(errors="replace").replace("\r", "\n")

    @staticmethod
    def state(log_path: str) -> LogState:
        """
        State of the log updated with what was written since the previous call (read from the start when the file
        is new, was replaced or shrank).
        """
        with Progress.lock:
            stat = os.stat(log_path)
            state = Progress.states.get(log_path)

            if state is None or state.inode != stat.st_ino or stat.st_size < state.offset:
                state = Progress.states[log_path] = LogState()
                state.inode = stat.st_ino

            if stat.st_size > state.offset:
                with open(log_path, "rb") as f:
                    f.seek(state.offset)
                    chunk = f.read(stat.st_size - state.offset)

                state.offset += len(chunk)
                lines = (state.partial + chunk.decode(errors="replace").replace("\r", "\n")).split("\n")
                state.partial = lines.pop()

                for line in lines:
                    state.feed(line)

            return state

    @staticmethod
    def key_lines(log_path: str, count: int = 100) -> list[str]:
        """
        Last lines of the log without the progress-bar updates (epochs, trials, folds, results and errors).
        """
        if not os.path.exists(log_path):
            return []

        selected = []
        for line in Progress.read_text(log_path, TAIL_BYTES).split("\n"):
            line = ANSI_ESCAPE.sub("", line).strip()
            # progress-bar updates contain "step - " and no val_loss; the end-of-epoch line has val_loss
            if "val_loss:" in line or (any(word in line for word in KEY_WORDS) and "step - " not in line):
                selected.append(line)

        return selected[-count:]

    @staticmethod
    def read(log_path: str, domain: str, window: int, models: list[str], dataset: str | None = None) -> dict:
        """
        Phase (starting, preprocessing, tuning or folds), model, trial/fold position, last epoch and errors of the
        most recent run in the log (dataset: the one trained on, default cm.datasets()).
        """
        dataset = dataset or cm.datasets().name
        progress = {"phase": "starting", "model": None, "position": None, "errors": []}
        if not os.path.exists(log_path):
            return progress

        state = Progress.state(log_path)
        progress["errors"] = list(state.errors)

        if state.started:
            progress["phase"] = "preprocessing"

        if state.model is None:
            return progress

        progress["model"] = state.model
        progress["position"] = f"{models.index(state.model) + 1}/{len(models)}" if state.model in models else None

        if state.fold is not None:
            from Engine.Trainer.TuningPatients import evaluation_patients

            directory = cm.output_dir("Predictions", dataset, domain, state.model, window)
            expected = evaluation_patients(dataset)
            progress["phase"] = "folds"
            progress["folds_done"] = len(glob.glob(f"{directory}/*.npz"))
            progress["folds_total"] = len(expected) if expected is not None else None
            progress["current_fold"] = state.fold
        else:
            progress["phase"] = "tuning"
            progress["trial"] = state.trial
            progress["trials_total"] = Progress.tuner_trials()
            progress["inner_fold"] = state.inner_fold
            progress["inner_folds_total"] = TUNING_FOLDS
            progress["best_val_loss"] = state.best

        progress["epoch"] = state.epoch
        progress["last_val_loss"] = state.val_loss

        return progress
