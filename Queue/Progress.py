import glob
import os
import re
import Utils.Commons as cm

TRAINER_FILE = "Trainer/Trainer.py"
TUNING_FOLDS = 4
EXPECTED_FOLDS = {1: 18, 2: 18, 5: 18, 10: 17}
TAIL_BYTES = 4 * 2**20  # logs grow to hundreds of MB (progress bars): read the end first
TRAINING_MARK = "##### TRAINING (LOPOCV) "
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")


class Progress:
    """
    Class: Progress

    Progress of a training run read from its log (the most recent run in the file): current model, tuning trial and
    inner fold, or LOPOCV folds done, last epoch and errors.
    """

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
        with open(log_path, "rb") as f:
            if tail_bytes is not None:
                f.seek(max(0, os.path.getsize(log_path) - tail_bytes))
            return f.read().decode(errors="replace").replace("\r", "\n")

    @staticmethod
    def last_run(log_path: str) -> str:
        """
        Text of the most recent run in the log (the queue appends every run to the same file). Only the end of the
        file is read when it already contains the start of the current model.
        """
        text = Progress.read_text(log_path, TAIL_BYTES)
        if TRAINING_MARK not in text and os.path.getsize(log_path) > TAIL_BYTES:
            text = Progress.read_text(log_path)
        start = text.rfind("##### PREPROCESSING")
        return text[start:] if start >= 0 else text

    @staticmethod
    def key_lines(log_path: str, count: int = 60) -> list[str]:
        """
        Last lines of the log without the progress-bar updates (epochs, trials, folds, results and errors).
        """
        if not os.path.exists(log_path):
            return []
        keep = ("#####", "=====", "Epoch ", "Trial", "TUNING", "FOLD", "BEST", "Best", "Traceback", "Error", "patients", "USING")
        selected = []
        for line in Progress.read_text(log_path, TAIL_BYTES).split("\n"):
            line = ANSI_ESCAPE.sub("", line).strip()
            # progress-bar updates contain "step - " and no val_loss; the end-of-epoch line has val_loss
            if "val_loss:" in line or (any(word in line for word in keep) and "step - " not in line):
                selected.append(line)
        return selected[-count:]

    @staticmethod
    def read(log_path: str, domain: str, window: int, models: list[str]) -> dict:
        progress = {"phase": "starting", "model": None, "position": None, "errors": []}
        if not os.path.exists(log_path):
            return progress
        text = Progress.last_run(log_path)
        progress["errors"] = [line for line in text.split("\n") if "Traceback" in line or "FAILED" in line][-5:]
        if "##### PREPROCESSING" in text:
            progress["phase"] = "preprocessing"

        trainings = list(re.finditer(re.escape(TRAINING_MARK) + r"(\w+) ", text))
        if not trainings:
            return progress
        model = trainings[-1].group(1)
        section = text[trainings[-1].start() :]
        progress["model"] = model
        progress["position"] = f"{models.index(model) + 1}/{len(models)}" if model in models else None

        folds = re.findall(r"===== FOLD \(test patient\) (\w+) =====", section)
        if folds:
            directory = cm.output_dir("Predictions", cm.datasets().name, domain, model, window)
            progress["phase"] = "folds"
            progress["folds_done"] = len(glob.glob(f"{directory}/*.npz"))
            progress["folds_total"] = EXPECTED_FOLDS.get(window)
            progress["current_fold"] = folds[-1]
        else:
            trials = re.findall(r"Running Trial #(\d+)", section)
            best = re.findall(r"Best val_loss So Far: ([0-9.]+)", section)
            last_trial = section[section.rfind("Running Trial #") :] if trials else ""
            progress["phase"] = "tuning"
            progress["trial"] = int(trials[-1]) if trials else None
            progress["trials_total"] = Progress.tuner_trials()
            progress["inner_fold"] = last_trial.count("TUNING FOLD (validation patient)") + 1
            progress["inner_folds_total"] = TUNING_FOLDS
            progress["best_val_loss"] = float(best[-1]) if best else None

        epochs = re.findall(r"Epoch (\d+/\d+)", section)
        losses = re.findall(r"val_loss: ([0-9.]+)", section)
        progress["epoch"] = epochs[-1] if epochs else None
        progress["last_val_loss"] = float(losses[-1]) if losses else None
        return progress
