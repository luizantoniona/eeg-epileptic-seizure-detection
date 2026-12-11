import glob
import os

import numpy as np

import Engine.Dataset.Dataset as Dataset
import Engine.Object.Signal.SignalFactory as SignalFactory
import Engine.Utils.Commons as cm
import Engine.Utils.Paths as Paths
from Engine.IA.NeuralNetworkTypeEnum import NeuralNetworkTypeEnum
from Engine.Object.Signal.SignalTypeEnum import SignalTypeEnum
from Engine.Object.Summary import Summary
from Engine.Predictor.Prediction import Prediction
from Engine.Preprocessor.Normalizer.Normalizer import Normalizer
from Engine.Preprocessor.Segmenter.Segmenter import Segmenter
from Engine.Preprocessor.Transposer.Transposer import Transposer

CHUNK_BYTES = 1e9
FIRST_CHUNK_WINDOWS = 64
BATCH_SIZE = 256
MIN_BATCH_SIZE = 8


class Predictor:
    """
    Continuous prediction of a recording with the fold models of one configuration (trained on CHBMIT by default):
    one window ending every second,
    preprocessed as in training (representation, robust z-score with the statistics of the recording's evenly spaced
    windows, transposition). The file is processed in chunks, so the long windows fit in RAM.

    Each fold model was trained without its test patient, so a recording of a test patient is predicted only by the
    model of its own fold; recordings of other patients or datasets (tuning patients, external databases) by the
    mean of all fold models. Predictions are saved in data/Continuous/ and reused.
    """

    def __init__(self, signal_type: SignalTypeEnum, model_type: NeuralNetworkTypeEnum, window_length: int, trained_on: str | None = None):
        self.signal_type = signal_type
        self.model_type = model_type
        self.window_length = window_length
        self.trained_on = trained_on or cm.datasets().name
        self.batch_size = BATCH_SIZE

        folder = Paths.configuration_dir("Models", self.trained_on, signal_type.name, model_type.name, window_length)
        self.model_paths = sorted(glob.glob(f"{folder}/*.keras"))
        self.models = {}

        if not self.model_paths:
            raise FileNotFoundError(f"No trained models in {folder}")

    def name(self) -> str:
        """
        Name of the configuration, e.g. PSDMultitaper CNN 1s (prefixed by the training dataset when it is not the
        default one).
        """
        prefix = f"{self.trained_on} " if self.trained_on != cm.datasets().name else ""

        return f"{prefix}{self.signal_type.name} {self.model_type.name} {self.window_length}s"

    def model_paths_for(self, summary: Summary) -> list[str]:
        """
        Models allowed to predict a recording: the fold of its patient when it was a test patient, otherwise all.
        """
        subject = Dataset.subject_of(summary.dataset_name, summary.record_name)
        own = [path for path in self.model_paths if os.path.basename(path) == f"{subject}.keras"]

        return own if summary.dataset_name == self.trained_on and own else self.model_paths

    def model(self, path: str):
        """
        Keras model of a fold, loaded once.
        """
        if path not in self.models:
            import keras

            self.models[path] = keras.models.load_model(path, compile=False)

        return self.models[path]

    def release(self):
        """
        Free the loaded models (before predicting with another configuration, so the GPU holds one at a time).
        """
        if self.models:
            import keras

            self.models = {}
            keras.backend.clear_session()

    def output_path(self, summary: Summary, margin: int) -> str:
        """
        File of the saved prediction of a recording (whole file, or the peri-ictal intervals of the given margin;
        models trained on a dataset other than the default one are marked in the name).
        """
        folder = Paths.configuration_dir("Continuous", summary.dataset_name, self.signal_type.name, self.model_type.name, self.window_length)
        suffix = (f"_margin{margin}" if margin else "") + (f"_trained{self.trained_on}" if self.trained_on != cm.datasets().name else "")

        return f"{folder}/{summary.file_name}{suffix}.npz"

    def window_starts(self, summary: Summary, margin: int = 0) -> np.ndarray:
        """
        Starts of the windows to predict: every second of the file, or only from margin seconds before each seizure
        to margin seconds after its end (intervals clipped to the file and merged when they overlap).
        """
        duration = int(summary.duration())
        last = duration - self.window_length

        if not margin:
            return np.arange(0, last + 1)

        intervals = sorted((max(0, start - margin), min(duration, end + margin)) for start, end in zip(summary.start_occurrence, summary.end_occurrence))
        if not intervals:
            return np.array([], dtype=int)

        merged = [list(intervals[0])]
        for start, end in intervals[1:]:
            if start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])

        return np.concatenate([np.arange(start, min(end - self.window_length, last) + 1) for start, end in merged])

    def predict(self, summary: Summary, margin: int = 0, use_saved: bool = True) -> Prediction:
        """
        Prediction of a recording, read from data/Continuous/ when already computed.
        """
        path = self.output_path(summary, margin)
        if use_saved and os.path.exists(path):
            return Prediction.load(path)

        paths = self.model_paths_for(summary)
        starts = self.window_starts(summary, margin)
        probabilities = np.zeros((len(paths), len(starts)), dtype=np.float32)

        signal = SignalFactory.signal_by_type(self.signal_type, summary.read_edf())
        signal.generate_segmented_data_batch(Segmenter.statistics_window_starts(summary, self.window_length), self.window_length)
        median, iqr = Normalizer.recording_statistics(np.array(signal.data_segmented), self.signal_type)
        signal.data_segmented = []

        chunk = FIRST_CHUNK_WINDOWS
        position = 0
        while position < len(starts):
            signal.generate_segmented_data_batch(starts[position:position + chunk].tolist(), self.window_length)
            values = np.asarray(signal.data_segmented, dtype=np.float32)
            signal.data_segmented = []

            x = np.ascontiguousarray(Transposer.transpose(self.signal_type, self.model_type, (Normalizer.transform(values, self.signal_type) - median) / iqr))
            for row, model_path in enumerate(paths):
                probabilities[row, position:position + len(x)] = self.predict_batches(self.model(model_path), x)

            position += len(x)
            chunk = max(FIRST_CHUNK_WINDOWS, int(CHUNK_BYTES / values[0].nbytes))

        signal.delete_mne_data()

        prediction = Prediction(summary.file_name, self.window_length, starts + self.window_length, probabilities, [os.path.basename(path)[:-6] for path in paths])
        prediction.save(path)

        return prediction

    def predict_batches(self, model, x: np.ndarray) -> np.ndarray:
        """
        Probabilities of a chunk, one batch at a time (model.predict would copy the whole chunk to the GPU); the batch
        is halved while the GPU runs out of memory (the outputs do not depend on it).
        """
        while True:
            try:
                return np.concatenate([np.asarray(model.predict_on_batch(x[start:start + self.batch_size])).ravel() for start in range(0, len(x), self.batch_size)])
            except Exception as error:
                if self.batch_size <= MIN_BATCH_SIZE:
                    raise

                self.batch_size //= 2
                print(f"PREDICT failed ({type(error).__name__}), batch size {self.batch_size}")
