import numpy as np

from Engine.Object.Signal.SignalTypeEnum import SignalTypeEnum

LOG_SIGNALS = (SignalTypeEnum.PSDWelch, SignalTypeEnum.PSDMultitaper, SignalTypeEnum.Spectrogram)
LOG_FLOOR = 1e-30
MIN_IQR = 1e-12


class Normalizer:
    """
    Normalization of the cached (raw) segments, one recording at a time, written to a memory-mapped file.
    """

    @staticmethod
    def transform(values: np.ndarray, signal_type: SignalTypeEnum) -> np.ndarray:
        """
        log10 of power representations (PSD and spectrogram span orders of magnitude); other representations unchanged.
        """
        if signal_type in LOG_SIGNALS:
            return np.log10(np.maximum(values, LOG_FLOOR))

        return values

    @staticmethod
    def recording_statistics(windows: np.ndarray, signal_type: SignalTypeEnum) -> tuple[np.ndarray, np.ndarray]:
        """
        Median and interquartile range of each position (channel x feature) over windows evenly spaced along the
        whole recording, computed without labels. Seizures are a small fraction of a recording, so the statistics
        describe its background activity.
        """
        values = Normalizer.transform(np.asarray(windows, dtype=np.float32), signal_type)
        q25, median, q75 = np.percentile(values, [25, 50, 75], axis=0)

        return median.astype(np.float32), np.maximum(q75 - q25, MIN_IQR).astype(np.float32)

    @staticmethod
    def robust_per_recording(data: np.ndarray, files: np.ndarray, out: np.ndarray, signal_type: SignalTypeEnum, statistics: dict) -> None:
        """
        Robust z-score of each segment with the statistics of its recording: (transform(x) - median) / IQR.
        """
        for file_name in np.unique(files):
            index = np.where(files == file_name)[0]
            median, iqr = statistics[file_name]

            values = Normalizer.transform(np.asarray(data[index], dtype=np.float32), signal_type)
            out[index] = (values - median) / iqr

    @staticmethod
    def minmax_per_file(data: np.ndarray, files: np.ndarray, out: np.ndarray, signal_type: SignalTypeEnum = None, statistics: dict = None) -> None:
        """
        Min-max scaling to [0, 1] fitted separately on the segments of each recording, without labels: one scale per
        position of the last axis (frequency bin or time sample), over all segments and channels of the recording
        (as sklearn's MinMaxScaler on the segments reshaped to (-1, last axis)).
        """
        for file_name in np.unique(files):
            index = np.where(files == file_name)[0]
            values = np.asarray(data[index], dtype=np.float32)

            flat = values.reshape(-1, values.shape[-1])
            low, high = flat.min(axis=0), flat.max(axis=0)
            scale = np.where(high > low, high - low, 1.0)

            out[index] = (values - low) / scale
