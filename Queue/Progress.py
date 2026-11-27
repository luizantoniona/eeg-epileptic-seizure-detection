import glob
import os
import re
import Utils.Commons as cm

TRAINER_FILE = "Trainer/Trainer.py"
TUNING_FOLDS = 4
EXPECTED_FOLDS = {1: 18, 2: 18, 5: 18, 10: 17}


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
    def last_run(log_path: str) -> str:
        with open(log_path, errors="replace") as f:
            text = f.read().replace("\r", "\n")
        start = text.rfind("##### PREPROCESSING")
        return text[start:] if start >= 0 else text

    @staticmethod
    def read(log_path: str, domain: str, window: int, models: list[str]) -> dict:
        progress = {"phase": "starting", "model": None, "position": None, "errors": []}
        if not os.path.exists(log_path):
            return progress
        text = Progress.last_run(log_path)
        progress["errors"] = [line for line in text.split("\n") if "Traceback" in line or "FAILED" in line][-5:]
        if "##### PREPROCESSING" in text:
            progress["phase"] = "preprocessing"

        trainings = list(re.finditer(r"##### TRAINING \(LOPOCV\) (\w+) ", text))
        if not trainings:
            return progress
        model = trainings[-1].group(1)
        section = text[trainings[-1].start() :]
        progress["model"] = model
        progress["position"] = f"{models.index(model) + 1}/{len(models)}" if model in models else None

        folds = re.findall(r"===== FOLD \(test patient\) (\w+) =====", section)
        if folds:
            directory = cm.lopo_dir("Predictions", cm.datasets().name, domain, model, window)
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
