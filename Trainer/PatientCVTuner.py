import gc
import time

import keras
import keras_tuner as kt
import numpy as np


class PatientCVTuner(kt.BayesianOptimization):
    """
    Bayesian optimization whose trial score is the median, over the leave-one-patient-out folds of the tuning
    patients, of the best validation loss of each fold (each fold trained with early stopping on its validation
    patient). The median keeps a single atypical patient, whose loss stays high for any hyperparameters, from
    driving the choice towards conservative models (predictions near 0.5), which a plain mean allows.
    """

    def run_trial(self, trial, data, labels, folds, epochs, batch_size, callbacks=None):
        """
        Train one model per tuning fold and return the trial metrics (median over the folds) and the trial duration
        (trial_seconds, saved in trial.json so the tuning time adds up when a search is resumed on another machine).

        Args:
            folds: dict mapping each validation patient to (train_index, val_index) into data/labels.
            callbacks: Keras callbacks used in every fold (EarlyStopping resets its state at the start of each fit).
        """
        start = time.perf_counter()
        per_fold = {"val_loss": [], "val_accuracy": [], "accuracy": [], "best_epoch": []}
        results = {}

        for patient, (train_index, val_index) in folds.items():
            model = self.hypermodel.build(trial.hyperparameters)
            history = model.fit(
                data[train_index],
                labels[train_index],
                validation_data=(data[val_index], labels[val_index]),
                epochs=epochs,
                batch_size=batch_size,
                callbacks=callbacks,
            ).history

            best = int(np.argmin(history["val_loss"]))
            per_fold["val_loss"].append(history["val_loss"][best])
            per_fold["val_accuracy"].append(history["val_accuracy"][best])
            per_fold["accuracy"].append(history["accuracy"][best])
            per_fold["best_epoch"].append(best + 1)

            results[f"val_loss_{patient}"] = float(history["val_loss"][best])
            print(f"TUNING FOLD (validation patient) {patient}: val_loss {history['val_loss'][best]:.4f} | val_accuracy {history['val_accuracy'][best]:.4f} | best epoch {best + 1}")

            del model
            keras.backend.clear_session()
            gc.collect()

        results.update({name: float(np.median(values)) for name, values in per_fold.items()})
        results["trial_seconds"] = time.perf_counter() - start

        return results
