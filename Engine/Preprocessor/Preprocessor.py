import gc
import os

import mne
import numpy as np

import Engine.Dataset.Dataset as Dataset
import Engine.Utils.Paths as Paths
from Engine.Dataset.DatasetTypeEnum import DatasetTypeEnum
from Engine.IA.NeuralNetworkTypeEnum import NeuralNetworkTypeEnum
from Engine.Object.Signal.SignalTypeEnum import SignalTypeEnum
from Engine.Object.Summary import Summary
from Engine.Preprocessor.Balancer.Balancer import Balancer
from Engine.Preprocessor.Loader.Loader import Loader
from Engine.Preprocessor.Normalizer.Normalizer import Normalizer
from Engine.Preprocessor.Transposer.Transposer import Transposer

CACHE_DIR = Paths.CACHE

NORMALIZATION = "robust_per_recording"
NORMALIZATIONS = {
    "robust_per_recording": Normalizer.robust_per_recording,
    "minmax_per_file": Normalizer.minmax_per_file,
}


class Preprocessor:
    """
    End-to-end preprocessing: window selection (Segmenter), representation, balancing, normalization and
    transposition for the model. Labels are 1 = seizure (positive class) and 0 = normal (interictal).

    Cache (data/Cache/{dataset}/{signal}/{window}/):
    - data.npy: raw representation; labels.npy; groups.npy (subject of each segment); files.npy (recording);
    - stats.npz: normalization statistics of each recording (median and IQR per channel x feature, label-free);
    - {normalization}.npy: normalized data, derived from data.npy (one file per method, so changing the
      normalization does not recompute the representations).
    Delete the folder whenever the segmentation or the representation code changes.
    """

    @staticmethod
    def preprocess(dataset_type: DatasetTypeEnum, signal_type: SignalTypeEnum, model_type: NeuralNetworkTypeEnum, window_length: int):
        """
        Normalized data transposed for the model.

        Returns:
            tuple: Processed data, labels (1 = seizure) and patient groups (one per segment).
        """
        data, labels, groups = Preprocessor.load(dataset_type=dataset_type, signal_type=signal_type, window_length=window_length)

        data = Transposer.transpose(signal_type=signal_type, model_type=model_type, data=data)
        print("DATA SHAPE:", data.shape)

        return data, labels, groups

    @staticmethod
    def load(dataset_type: DatasetTypeEnum, signal_type: SignalTypeEnum, window_length: int):
        """
        Normalized data (memory-mapped), labels and groups, computed once per (signal type, window) and reused by
        every architecture (only Transposer.transpose depends on the model).
        """
        cache_dir = f"{CACHE_DIR}/{dataset_type.name}/{signal_type.name}/{window_length}"
        complete = os.path.exists(f"{cache_dir}/groups.npy")

        if complete and not os.path.exists(f"{cache_dir}/stats.npz"):
            raise RuntimeError(f"{cache_dir} was created by an older preprocessing (no stats.npz): delete it")

        if not complete:
            Preprocessor.compute_raw_cache(dataset_type, signal_type, window_length, cache_dir)

        normalized_path = f"{cache_dir}/{NORMALIZATION}.npy"
        if not os.path.exists(normalized_path):
            Preprocessor.normalize_cache(cache_dir, normalized_path, signal_type)

        print(f"LOADING PREPROCESSED DATA FROM CACHE: {normalized_path}")
        data = np.load(normalized_path, mmap_mode="r")
        labels = np.load(f"{cache_dir}/labels.npy")
        groups = np.load(f"{cache_dir}/groups.npy")

        return data, labels, groups

    @staticmethod
    def compute_raw_cache(dataset_type: DatasetTypeEnum, signal_type: SignalTypeEnum, window_length: int, cache_dir: str):
        """
        Segment every seizure file, balance per patient and save the raw cache. groups.npy is saved last and marks
        the cache as complete.
        """
        mne.utils.set_log_level("CRITICAL")

        summaries = Loader.load_anomalous_summaries(dataset_type=dataset_type)
        summaries = Loader.load_segmented_data(summaries, signal_type=signal_type, window_length=window_length)

        data, labels, groups, files, statistics = Preprocessor.prepare(summaries=summaries)
        del summaries
        gc.collect()

        selected = Balancer.balanced_indices(labels, groups)
        print("PATIENTS:", len(np.unique(groups[selected])), "| SEGMENTS:", len(selected))

        os.makedirs(cache_dir, exist_ok=True)

        np.save(f"{cache_dir}/data.npy", data[selected])
        del data
        gc.collect()

        Preprocessor.save_statistics(f"{cache_dir}/stats.npz", statistics)
        np.save(f"{cache_dir}/labels.npy", labels[selected])
        np.save(f"{cache_dir}/files.npy", files[selected])
        np.save(f"{cache_dir}/groups.npy", groups[selected])

    @staticmethod
    def normalize_cache(cache_dir: str, normalized_path: str, signal_type: SignalTypeEnum):
        """
        Normalize the raw cache into {normalization}.npy, written as .part first so an interrupted run never
        leaves an incomplete file that looks valid.
        """
        raw = np.load(f"{cache_dir}/data.npy", mmap_mode="r")
        files = np.load(f"{cache_dir}/files.npy")
        statistics = Preprocessor.load_statistics(f"{cache_dir}/stats.npz")

        partial_path = normalized_path + ".part.npy"
        out = np.lib.format.open_memmap(partial_path, mode="w+", dtype=np.float32, shape=raw.shape)

        NORMALIZATIONS[NORMALIZATION](raw, files, out, signal_type, statistics)

        out.flush()
        del out
        os.replace(partial_path, normalized_path)

    @staticmethod
    def save_statistics(path: str, statistics: dict):
        """
        Save {recording: (median, IQR)} as stacked arrays.
        """
        names = sorted(statistics)

        np.savez(
            path,
            files=np.array(names),
            median=np.stack([statistics[name][0] for name in names]),
            iqr=np.stack([statistics[name][1] for name in names]),
        )

    @staticmethod
    def load_statistics(path: str) -> dict:
        """
        {recording: (median, IQR)} saved by save_statistics.
        """
        saved = np.load(path)

        return {str(name): (median, iqr) for name, median, iqr in zip(saved["files"], saved["median"], saved["iqr"])}

    @staticmethod
    def prepare(summaries: list[Summary]):
        """
        Concatenate the segments of every summary. Data is float32: Keras casts inputs to float32 anyway, so
        training is unchanged while memory is halved.

        Returns:
            tuple: segments (float32), labels (1 = seizure), subject of each segment, recording of each segment and
            the normalization statistics of each recording.
        """
        data = np.concatenate([np.asarray(summary.signal.get_data_segmented(), dtype=np.float32) for summary in summaries])
        labels = np.concatenate([summary.signal.get_label_segmented() for summary in summaries]).astype(np.int32)

        groups = np.concatenate([[Dataset.subject_of(summary.dataset_name, summary.record_name)] * len(summary.window_starts) for summary in summaries])
        files = np.concatenate([[summary.file_name] * len(summary.window_starts) for summary in summaries])

        statistics = {summary.file_name: summary.statistics for summary in summaries}

        return data, labels, groups, files, statistics

    @staticmethod
    def preprocess_with_file_name(dataset_type: DatasetTypeEnum, signal_type: SignalTypeEnum, model_type: NeuralNetworkTypeEnum, window_length: int, overlap_shift_size: int, file_name: str = ""):
        """
        Every window of a single file, normalized and transposed (no balancing), for error analysis.

        Returns:
            tuple: Processed data, labels (1 = seizure) and patient groups.
        """
        mne.utils.set_log_level("CRITICAL")

        summaries = Loader.load_summary(dataset_type=dataset_type, file_name=file_name)
        summaries = Loader.load_segmented_data(summaries, signal_type=signal_type, window_length=window_length, overlap_shift_size=overlap_shift_size, full_file=True)

        data, labels, groups, files, statistics = Preprocessor.prepare(summaries=summaries)
        del summaries
        gc.collect()

        normalized = np.empty_like(data)
        NORMALIZATIONS[NORMALIZATION](data, files, normalized, signal_type, statistics)

        data = Transposer.transpose(signal_type=signal_type, model_type=model_type, data=normalized)

        return data, labels, groups
