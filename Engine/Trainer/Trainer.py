"""
Module: Trainer

Patient-independent evaluation with leave-one-patient-out cross-validation (LOPOCV).

1) Tuning patients: 6 patients selected once by a deterministic rule (Engine/Trainer/TuningPatients.py, identical for
   every configuration) and used EXCLUSIVELY for hyperparameter tuning (Keras Tuner, Bayesian optimization:
   15 random trials, then 10 trials proposed by the Gaussian process). Each trial is evaluated with
   leave-one-patient-out over the tuning patients and scored by the median, over the folds, of the best validation
   loss of each fold. Tuning runs once per configuration.
2) LOPOCV on the remaining patients. For each patient P:
    - test set: all segments of patient P (never seen during tuning or training);
    - the other evaluation patients are split BY PATIENT into training and validation patients;
    - the final model (best hyperparameters of step 1) is trained on the training patients; the validation
      patients are used for early stopping and to keep the weights of the epoch with the lowest validation loss;
    - metrics are computed on patient P and stored (one row per test patient).

Since all segments of a patient (including overlapping windows of the same seizure) are kept in a single
partition, overlapping windows can never be shared between tuning, training, validation and test sets.
"""

import gc
import json
import os
import platform
import time

import keras
import keras_tuner as kt
import numpy as np
import tensorflow as tf
from sklearn.model_selection import GroupShuffleSplit

import Engine.IA.NeuralNetworkModelFactory as NNModelFactory
import Engine.Utils.Commons as cm
from Engine.Dataset.DatasetTypeEnum import DatasetTypeEnum
from Engine.IA.NeuralNetworkTypeEnum import NeuralNetworkTypeEnum
from Engine.IA.NNBase import NNBase
from Engine.Metric.Metric import Metric
from Engine.Object.Signal.SignalTypeEnum import SignalTypeEnum
from Engine.Trainer.PatientCVTuner import PatientCVTuner
from Engine.Trainer.TuningPatients import tuning_patients

# Version of the experimental protocol (segmentation, normalization, tuning patients, search space, selection).
# Saved hyperparameters and folds of another version are never reused.
PROTOCOL_VERSION = "3"

NR_EPOCHS = 100
BATCH_SIZE = 16

TUNER_MAX_TRIALS = 25
TUNER_INITIAL_POINTS = 15
TUNER_EPOCHS = 50
TUNER_PROJECT = "tuning_bo"

# Early stopping on validation loss (validation PATIENTS), same patience in tuning and final training.
EARLY_STOPPING_PATIENCE = 10

# Fraction of the training patients used as validation patients (in tuning and in each LOPOCV fold).
VALIDATION_PATIENT_FRACTION = 0.2

RANDOM_SEED = 42

# Shown in the training log (and by `status` and the GUI) when TensorFlow does not see a GPU.
NO_GPU_WARNING = "WARNING: NO GPU - TensorFlow does not see a GPU, training runs on the CPU (much slower; see the README)"


class Trainer:
    """
    Hyperparameter tuning and LOPOCV training of one configuration (dataset, representation, model, window).
    """

    @staticmethod
    def tuning_patients(dataset_type: DatasetTypeEnum) -> list:
        """
        Patients reserved for tuning (rule in Engine/Trainer/TuningPatients.py; same patients for every configuration).
        """
        return tuning_patients(dataset_type)

    @staticmethod
    def train(dataset_type: DatasetTypeEnum, model_type: NeuralNetworkTypeEnum, signal_type: SignalTypeEnum, window_length: int, data, labels, groups, test_patients=None, tune_only=False):
        """
        Tune once on the reserved tuning patients, then run leave-one-patient-out cross-validation on the other patients.

        Args:
            data, labels, groups: arrays aligned by segment; labels 1 = seizure; groups = patient id per segment.
            test_patients: optional subset of evaluation patients to run as test folds (default: all evaluation patients).
                           Folds already completed (predictions file present) are skipped, so a long run can be resumed
                           and the folds of one configuration can be split across machines.
            tune_only: only run (or load) the hyperparameter tuning, without training any fold.
        """
        if Trainer.machine_info()["gpu"] is None:
            print(NO_GPU_WARNING)

        tuning = Trainer.tuning_patients(dataset_type)
        evaluation_patients = sorted(p for p in np.unique(groups) if p not in tuning)
        print(f"TUNING patients ({len(tuning)}): {tuning}")
        print(f"LOPOCV patients ({len(evaluation_patients)}): {evaluation_patients}")

        tuning_mask = np.isin(groups, tuning)
        evaluation_index = np.where(~tuning_mask)[0]

        best_hps = Trainer.tune_once(dataset_type, model_type, signal_type, window_length, data, labels, groups, np.where(tuning_mask)[0])
        if tune_only:
            return

        for test_patient in evaluation_patients:
            if test_patients is not None and test_patient not in test_patients:
                continue

            if Trainer.fold_done(dataset_type, model_type, signal_type, window_length, test_patient):
                print(f"FOLD {test_patient}: already done, skipping")
                continue

            print(f"===== FOLD (test patient) {test_patient} =====")
            keras.utils.set_random_seed(RANDOM_SEED)

            try:
                Trainer.run_fold(dataset_type, model_type, signal_type, window_length, data, labels, groups, evaluation_index, test_patient, best_hps)

            except Exception as e:
                print(f"FOLD {test_patient} FAILED: {e}")

            finally:
                Trainer.clear_memory()

    @staticmethod
    def run_fold(dataset_type, model_type, signal_type, window_length, data, labels, groups, evaluation_index, test_patient, best_hps):
        """
        Train on the training patients of the fold, select by the validation patients and evaluate the test patient.
        """
        test_index = evaluation_index[groups[evaluation_index] == test_patient]
        development_index = evaluation_index[groups[evaluation_index] != test_patient]
        train_index, val_index = Trainer.split_validation_patients(groups, development_index)

        print(f"TRAIN patients: {sorted(np.unique(groups[train_index]))}")
        print(f"VAL patients:   {sorted(np.unique(groups[val_index]))}")
        print(f"TEST patient:   {test_patient} ({len(test_index)} segments)")

        X_train, y_train = data[train_index], labels[train_index]
        X_val, y_val = data[val_index], labels[val_index]
        X_test, y_test = data[test_index], labels[test_index]

        neural_network_model = Trainer.build_and_compile_model(model_type, signal_type, window_length, X_train[0].shape, best_hps)

        Trainer.reset_gpu_peak_memory()
        start = time.perf_counter()
        neural_network_model.fit(X_train, y_train, num_epochs=NR_EPOCHS, batch_size=BATCH_SIZE, val_data=X_val, val_labels=y_val, extra_callbacks=Trainer.early_stopping(EARLY_STOPPING_PATIENCE))
        training_seconds = time.perf_counter() - start
        gpu_peak_memory_mb = Trainer.gpu_peak_memory_mb()

        start = time.perf_counter()
        neural_network_model.predict_classes(X_test)
        inference_seconds = time.perf_counter() - start

        history = neural_network_model.history.history
        run_info = {
            "protocol_version": PROTOCOL_VERSION,
            "test_patient": str(test_patient),
            "train_patients": sorted(str(p) for p in np.unique(groups[train_index])),
            "validation_patients": sorted(str(p) for p in np.unique(groups[val_index])),
            "train_segments": int(len(train_index)),
            "validation_segments": int(len(val_index)),
            "test_segments": int(len(test_index)),
            "trainable_parameters": int(neural_network_model.model.count_params()),
            "epochs_trained": int(len(history["loss"])),
            "best_epoch": int(np.argmin(history["val_loss"])) + 1,
            "training_seconds": round(training_seconds, 3),
            "gpu_peak_memory_mb": gpu_peak_memory_mb,
            "inference_seconds_test_set": round(inference_seconds, 3),
            "inference_ms_per_window_batch": round(1000 * inference_seconds / len(test_index), 4),
            "inference_ms_single_window": Trainer.single_window_latency_ms(neural_network_model, X_test),
            "machine": Trainer.machine_info(),
        }

        Trainer.evaluate_metrics(y_test, dataset_type, model_type, signal_type, window_length, neural_network_model, test_patient, run_info)

    @staticmethod
    def reset_gpu_peak_memory():
        """
        Reset TensorFlow's peak GPU memory counter (no-op without GPU).
        """
        try:
            tf.config.experimental.reset_memory_stats("GPU:0")
        except Exception:
            pass

    @staticmethod
    def gpu_peak_memory_mb():
        """
        Peak GPU memory allocated by TensorFlow since the last reset (None when running without GPU).
        """
        try:
            return round(tf.config.experimental.get_memory_info("GPU:0")["peak"] / 2**20, 1)
        except Exception:
            return None

    @staticmethod
    def single_window_latency_ms(neural_network_model: NNBase, X_test, repetitions: int = 20):
        """
        Median time (ms) to classify a single window, as in an online detector (after a warm-up call).
        """
        window = X_test[:1]
        neural_network_model.model(window, training=False)

        times = []
        for _ in range(repetitions):
            start = time.perf_counter()
            neural_network_model.model(window, training=False)
            times.append(time.perf_counter() - start)

        return round(1000 * float(np.median(times)), 4)

    @staticmethod
    def split_validation_patients(groups, development_index):
        """
        Split the non-test segments into training and validation sets by patient.
        """
        splitter = GroupShuffleSplit(n_splits=1, test_size=VALIDATION_PATIENT_FRACTION, random_state=RANDOM_SEED)
        train_pos, val_pos = next(splitter.split(development_index, groups=groups[development_index]))

        return development_index[train_pos], development_index[val_pos]

    @staticmethod
    def early_stopping(patience):
        """
        Only stops training. The best weights (lowest validation loss) are restored by TrainingDropMonitor at train end.
        """
        if patience is None:
            return []

        return [keras.callbacks.EarlyStopping(monitor="val_loss", patience=patience, restore_best_weights=False)]

    @staticmethod
    def tune_once(dataset_type: DatasetTypeEnum, model_type: NeuralNetworkTypeEnum, signal_type: SignalTypeEnum, window_length: int, data, labels, groups, tuning_index):
        """
        Hyperparameter search on the reserved tuning patients only, each trial scored by leave-one-patient-out over
        those patients (see PatientCVTuner). Runs once per configuration: when best_hyperparameters.json already
        exists (e.g. copied from the machine that ran the tuning), it is loaded instead, so folds run on different
        machines use the same hyperparameters. An interrupted search is resumed from the tuner directory, on this or
        another machine: tuning_seconds is the sum of the durations of the completed trials (the interrupted trial,
        redone from scratch, is not counted), tuning_session_seconds the wall time of the session that finished it.
        """
        hps_file = f"{Trainer.fold_dir('Hyperparameters', dataset_type, model_type, signal_type, window_length)}/best_hyperparameters.json"

        if os.path.exists(hps_file):
            with open(hps_file) as f:
                saved = json.load(f)

            Trainer.check_protocol(saved, hps_file)
            print(f"USING SAVED HYPERPARAMETERS: {hps_file}")

            return Trainer.hyperparameters_from_values(saved["hyperparameters"])

        folds = {}
        for patient in sorted(np.unique(groups[tuning_index])):
            is_validation = groups[tuning_index] == patient
            folds[str(patient)] = (tuning_index[~is_validation], tuning_index[is_validation])
            print(f"TUNING fold {patient}: {int((~is_validation).sum())} training / {int(is_validation.sum())} validation segments")

        keras.utils.set_random_seed(RANDOM_SEED)
        start = time.perf_counter()
        best_hps = Trainer.optimize_hyperparameters(dataset_type, model_type, signal_type, window_length, data, labels, folds, TUNER_PROJECT)
        session_seconds = time.perf_counter() - start
        trial_seconds = Trainer.trial_seconds(f"{Trainer.fold_dir('Tuner', dataset_type, model_type, signal_type, window_length)}/{TUNER_PROJECT}")

        os.makedirs(os.path.dirname(hps_file), exist_ok=True)
        with open(hps_file, "w") as f:
            json.dump(
                {
                    "protocol_version": PROTOCOL_VERSION,
                    "tuning_patients": sorted(str(p) for p in np.unique(groups[tuning_index])),
                    "tuning_scheme": "leave-one-patient-out over the tuning patients; score = median over the folds of the best validation loss",
                    "tuning_search": {"method": "Bayesian optimization (Gaussian process)", "trials": TUNER_MAX_TRIALS, "initial_random_trials": TUNER_INITIAL_POINTS, "seed": RANDOM_SEED},
                    "tuning_folds": {patient: {"train_segments": int(len(train)), "validation_segments": int(len(val))} for patient, (train, val) in folds.items()},
                    "tuning_seconds": round(sum(trial_seconds), 3),
                    "tuning_trials_timed": len(trial_seconds),
                    "tuning_session_seconds": round(session_seconds, 3),
                    "machine": Trainer.machine_info(),
                    "hyperparameters": best_hps.values,
                },
                f,
                indent=2,
            )

        Trainer.clear_memory()

        return best_hps

    @staticmethod
    def check_protocol(saved: dict, path: str):
        """
        Refuse results produced by another version of the protocol (they would be silently reused when resuming).
        """
        version = saved.get("protocol_version")
        if version != PROTOCOL_VERSION:
            raise RuntimeError(f"{path} is from protocol version {version}, current is {PROTOCOL_VERSION}: archive the old results first")

    @staticmethod
    def trial_seconds(tuner_dir: str) -> list:
        """
        Durations of the completed trials of a search (trial_seconds in each trial.json), whatever machine ran them.
        Trials without a recorded duration are left out (tuning_trials_timed then falls below the number of trials).
        """
        seconds = []
        for name in sorted(os.listdir(tuner_dir)):
            path = f"{tuner_dir}/{name}/trial.json"
            if not name.startswith("trial_") or not os.path.exists(path):
                continue

            with open(path) as f:
                trial = json.load(f)

            metric = trial.get("metrics", {}).get("metrics", {}).get("trial_seconds")
            if trial.get("status") == "COMPLETED" and metric:
                seconds.append(float(metric["observations"][0]["value"][0]))

        return seconds

    @staticmethod
    def hyperparameters_from_values(values: dict) -> kt.HyperParameters:
        """
        HyperParameters object with fixed values (as saved in best_hyperparameters.json).
        """
        hyper_parameters = kt.HyperParameters()
        for name, value in values.items():
            hyper_parameters.Fixed(name, value)

        return hyper_parameters

    @staticmethod
    def machine_info() -> dict:
        """
        Host and GPU that produced a result: times are only comparable within the same hardware.
        """
        gpu = None
        try:
            devices = tf.config.list_physical_devices("GPU")
            if devices:
                gpu = tf.config.experimental.get_device_details(devices[0]).get("device_name")
        except Exception:
            pass

        return {"host": platform.node(), "gpu": gpu}

    @staticmethod
    def optimize_hyperparameters(dataset_type: DatasetTypeEnum, model_type: NeuralNetworkTypeEnum, signal_type: SignalTypeEnum, window_length: int, data, labels, folds: dict, fold_name: str):
        """
        Bayesian hyperparameter search (Keras Tuner): TUNER_INITIAL_POINTS random trials, then trials proposed by the
        Gaussian process, up to TUNER_MAX_TRIALS. folds maps each validation patient to (train_index, val_index).
        The number of random trials is set explicitly: the Keras Tuner default (3 x the number of hyperparameters)
        would exceed TUNER_MAX_TRIALS and turn the whole search into random sampling. The objective is val_loss:
        it is continuous and still ranks trials when every candidate's accuracy is near chance.
        """

        def build(hp):
            neural_network_model = NNModelFactory.model_by_type(model_type, signal_type, data[0].shape, window_length)
            neural_network_model.construct_model(hp)
            neural_network_model.compile(hp)
            return neural_network_model.model

        tuner = PatientCVTuner(
            build,
            objective=kt.Objective("val_loss", direction="min"),
            max_trials=TUNER_MAX_TRIALS,
            num_initial_points=TUNER_INITIAL_POINTS,
            max_consecutive_failed_trials=2,
            seed=RANDOM_SEED,
            directory=Trainer.fold_dir("Tuner", dataset_type, model_type, signal_type, window_length),
            project_name=fold_name,
        )

        success: bool = False
        max_attempts: int = 3
        attempts: int = 0

        while not success and attempts < max_attempts:
            try:
                tuner.search(data, labels, folds=folds, epochs=TUNER_EPOCHS, batch_size=BATCH_SIZE, callbacks=Trainer.early_stopping(EARLY_STOPPING_PATIENCE))
                success = True

            except Exception as e:
                Trainer.clear_memory()
                attempts += 1
                if attempts >= max_attempts:
                    raise e

        best_hps = tuner.get_best_hyperparameters()[0]
        print(f"BEST HYPERPARAMETERS ({fold_name}): {best_hps.values}")

        return best_hps

    @staticmethod
    def build_and_compile_model(model_type: NeuralNetworkTypeEnum, signal_type: SignalTypeEnum, window_length: int, input_shape, best_hps):
        """
        Model of the given type built and compiled with fixed hyperparameters.
        """
        neural_network_model = NNModelFactory.model_by_type(model_type, signal_type, input_shape, window_length)
        neural_network_model.construct_model(best_hps)
        neural_network_model.compile(best_hps)
        neural_network_model.summary()

        return neural_network_model

    @staticmethod
    def fold_dir(kind: str, dataset_type: DatasetTypeEnum, model_type: NeuralNetworkTypeEnum, signal_type: SignalTypeEnum, window_length: int) -> str:
        """
        Output folder of a configuration (Tuner, Hyperparameters, Predictions or Models).
        """
        return cm.output_dir(kind, dataset_type.name, signal_type.name, model_type.name, window_length)

    @staticmethod
    def fold_done(dataset_type, model_type, signal_type, window_length, test_patient) -> bool:
        """
        Whether the fold was completed (predictions saved) under the current protocol.
        """
        predictions_dir = Trainer.fold_dir("Predictions", dataset_type, model_type, signal_type, window_length)
        if not os.path.exists(f"{predictions_dir}/{test_patient}.npz"):
            return False

        info_path = f"{predictions_dir}/{test_patient}.json"
        with open(info_path) as f:
            Trainer.check_protocol(json.load(f), info_path)

        return True

    @staticmethod
    def save_model(dataset_type: DatasetTypeEnum, model_type: NeuralNetworkTypeEnum, signal_type: SignalTypeEnum, window_length: int, test_patient: str, neural_network_model: NNBase):
        """
        Save the trained model of the fold.
        """
        model_dir = Trainer.fold_dir("Models", dataset_type, model_type, signal_type, window_length)
        os.makedirs(model_dir, exist_ok=True)
        neural_network_model.save_model(filepath=f"{model_dir}/{test_patient}.keras")

    @staticmethod
    def save_predictions(dataset_type: DatasetTypeEnum, model_type: NeuralNetworkTypeEnum, signal_type: SignalTypeEnum, window_length: int, test_patient: str, y_true, neural_network_model: NNBase):
        """
        Save out-of-fold predictions of the test patient (used for pooled ROC curves and error analysis).
        """
        predictions_dir = Trainer.fold_dir("Predictions", dataset_type, model_type, signal_type, window_length)
        os.makedirs(predictions_dir, exist_ok=True)

        np.savez(
            f"{predictions_dir}/{test_patient}.npz",
            y_true=np.asarray(y_true),
            y_prob=neural_network_model.probabilities,
            y_pred=neural_network_model.predictions,
        )

    @staticmethod
    def save_run_info(dataset_type: DatasetTypeEnum, model_type: NeuralNetworkTypeEnum, signal_type: SignalTypeEnum, window_length: int, test_patient: str, run_info: dict):
        """
        Save the fold's computational info (times, epochs, GPU memory, parameters, segments) next to its predictions.
        """
        predictions_dir = Trainer.fold_dir("Predictions", dataset_type, model_type, signal_type, window_length)
        os.makedirs(predictions_dir, exist_ok=True)

        with open(f"{predictions_dir}/{test_patient}.json", "w") as f:
            json.dump(run_info, f, indent=2)

    @staticmethod
    def evaluate_metrics(y_test, dataset_type: DatasetTypeEnum, model_type: NeuralNetworkTypeEnum, signal_type: SignalTypeEnum, window_length: int, neural_network_model: NNBase, test_patient: str, run_info: dict):
        """
        Store the metrics of the test patient, then the model, the run info and, last, the predictions (whose
        presence marks the fold as completed).
        """
        metric = Metric(
            y_test,
            neural_network_model.predictions,
            dataset_name=dataset_type.name,
            model_name=model_type.name,
            model_data_domain=signal_type.name,
            model_window_length=window_length,
            probabilities=neural_network_model.probabilities,
            test_patient=test_patient,
        )
        metric.all_metrics()
        metric.metrics_to_database()

        Trainer.save_model(dataset_type, model_type, signal_type, window_length, test_patient, neural_network_model)
        Trainer.save_run_info(dataset_type, model_type, signal_type, window_length, test_patient, run_info)
        Trainer.save_predictions(dataset_type, model_type, signal_type, window_length, test_patient, y_test, neural_network_model)

    @staticmethod
    def clear_memory():
        """
        Release the Keras session and Python garbage between folds.
        """
        keras.backend.clear_session()
        gc.collect()
        time.sleep(1)
