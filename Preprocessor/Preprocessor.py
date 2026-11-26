import gc
import os
import mne
import numpy as np
from Object.Summary import Summary
from IA.NeuralNetworkTypeEnum import NeuralNetworkTypeEnum
from Dataset.DatasetTypeEnum import DatasetTypeEnum
from Object.Signal.SignalTypeEnum import SignalTypeEnum
from Preprocessor.Balancer.Balancer import Balancer
from Preprocessor.Loader.Loader import Loader
from Preprocessor.Normalizer.Normalizer import Normalizer
from Preprocessor.Transposer.Transposer import Transposer

NORMAL_LABEL = "normal"

CACHE_DIR = "data/Cache"

# In CHB-MIT, case chb21 was recorded from the same subject as chb01 (1.5 years later).
# Both records must belong to the same group, otherwise the patient-wise split leaks data.
SAME_SUBJECT_RECORDS = {"chb21": "chb01"}


def patient_id(record_name: str) -> str:
    """
    Return the subject identifier for a record, merging records of the same subject.
    """
    return SAME_SUBJECT_RECORDS.get(record_name, record_name)


class Preprocessor:
    """
    The Preprocessor class provides static methods to handle the end-to-end data preprocessing pipeline,
    including data loading, normalization, balancing, and transposition.

    Labels are encoded explicitly as 1 = seizure (positive class) and 0 = normal.
    """

    @staticmethod
    def preprocess(dataset_type: DatasetTypeEnum, signal_type: SignalTypeEnum, model_type: NeuralNetworkTypeEnum, window_length: int):
        """
        Preprocess the data by loading, normalizing, balancing, and transposing it.

        Args:
            dataset_type (DatasetTypeEnum): Type of dataset to load.
            signal_type (SignalTypeEnum): Type of signal to load.
            model_type (NeuralNetworkTypeEnum): Type of neural network model to use for data adaptation.
            window_length (int): Length of the window used for segmenting the data.

        Returns:
            tuple: Processed data, labels (1 = seizure) and patient groups (one per segment).
        """
        data, labels, groups = Preprocessor.load(dataset_type=dataset_type, signal_type=signal_type, window_length=window_length)

        data = Transposer.transpose(signal_type=signal_type, model_type=model_type, data=data)
        print("DATA SHAPE:", data.shape)

        return data, labels, groups

    @staticmethod
    def load(dataset_type: DatasetTypeEnum, signal_type: SignalTypeEnum, window_length: int, use_cache: bool = True):
        """
        Load, segment, normalize and balance the data. This part does not depend on the neural network,
        so it can be computed once per (signal type, window) and reused for every architecture by applying
        only Transposer.transpose for each model.

        With use_cache, the result is saved in data/Cache/{dataset}/{signal}/{window}/ and reloaded on the next
        calls (data memory-mapped, so only the indexed parts are read into RAM). Delete the cache folder whenever
        the preprocessing code or the dataset changes.

        Returns:
            tuple: Data (segments, channels, ...), labels (1 = seizure) and patient groups (one per segment).
        """
        cache_dir = f"{CACHE_DIR}/{dataset_type.name}/{signal_type.name}/{window_length}"

        if use_cache and os.path.exists(f"{cache_dir}/groups.npy"):
            print(f"LOADING PREPROCESSED DATA FROM CACHE: {cache_dir}")
            data = np.load(f"{cache_dir}/data.npy", mmap_mode="r")
            labels = np.load(f"{cache_dir}/labels.npy")
            groups = np.load(f"{cache_dir}/groups.npy")
            return data, labels, groups

        data, labels, groups = Preprocessor._compute(dataset_type, signal_type, window_length)

        if use_cache:
            os.makedirs(cache_dir, exist_ok=True)
            np.save(f"{cache_dir}/data.npy", data)
            np.save(f"{cache_dir}/labels.npy", labels)
            np.save(f"{cache_dir}/groups.npy", groups)  # saved last: marks the cache as complete

        return data, labels, groups

    @staticmethod
    def _compute(dataset_type: DatasetTypeEnum, signal_type: SignalTypeEnum, window_length: int):
        mne.utils.set_log_level("CRITICAL")

        summaries = Loader.load_anomalous_summaries(dataset_type=dataset_type)

        Loader.load_segmented_data(summaries, signal_type=signal_type, window_length=window_length)

        Normalizer.normalize(summaries=summaries)

        data, labels, groups = Preprocessor.prepare(summaries=summaries)

        del summaries
        gc.collect()

        data, labels, groups = Balancer.balance(data=data, labels=labels, groups=groups)
        print("PATIENTS:", len(np.unique(groups)))

        return data, labels, groups

    @staticmethod
    def prepare(summaries: list[Summary]):
        """
        Prepares data by concatenating segmented data, labels and patient groups from the provided summaries.

        Args:
            summaries (list[Summary]): List of Summary objects containing data segments and labels.

        Returns:
            tuple: Segmented data (ndarray), binary labels (ndarray, 1 = seizure) and patient groups (ndarray).
        """
        # float32: Keras casts inputs to float32 anyway, so training is unchanged while memory is halved
        all_segmented_data = np.concatenate([np.asarray(summary.signal.get_data_segmented(), dtype=np.float32) for summary in summaries])
        all_segmented_label = np.concatenate([summary.signal.get_label_segmented() for summary in summaries])
        all_groups = np.concatenate([[patient_id(summary.record_name)] * len(summary.signal.get_label_segmented()) for summary in summaries])

        all_segmented_label = (all_segmented_label != NORMAL_LABEL).astype(np.int32)

        return all_segmented_data, all_segmented_label, all_groups

    @staticmethod
    def preprocess_with_size(dataset_type: DatasetTypeEnum, signal_type: SignalTypeEnum, model_type: NeuralNetworkTypeEnum, window_length: int, nr_files: int = 0):
        """
        Preprocess the data by loading, normalizing, balancing, and transposing it.

        Args:
            dataset_type (DatasetTypeEnum): Type of dataset to load.
            signal_type (SignalTypeEnum): Type of signal to load.
            model_type (NeuralNetworkTypeEnum): Type of neural network model to use for data adaptation.
            window_length (int): Length of the window used for segmenting the data.
            nr_files (int): Number of files to preprocess.

        Returns:
            tuple: Processed data, labels (1 = seizure) and patient groups.
        """

        mne.utils.set_log_level("CRITICAL")

        summaries = Loader.load_anomalous_summaries(dataset_type=dataset_type)[0:nr_files]

        Loader.load_segmented_data(summaries, signal_type=signal_type, window_length=window_length)

        Normalizer.normalize(summaries=summaries)

        data, labels, groups = Preprocessor.prepare(summaries=summaries)

        del summaries
        gc.collect()

        data, labels, groups = Balancer.balance(data=data, labels=labels, groups=groups)

        data = Transposer.transpose(signal_type=signal_type, model_type=model_type, data=data)

        return data, labels, groups

    @staticmethod
    def preprocess_with_file_name(dataset_type: DatasetTypeEnum, signal_type: SignalTypeEnum, model_type: NeuralNetworkTypeEnum, window_length: int, overlap_shift_size: int, file_name: str = ""):
        """
        Preprocess a single file by loading, normalizing and transposing it (no balancing).

        Args:
            dataset_type (DatasetTypeEnum): Type of dataset to load.
            signal_type (SignalTypeEnum): Type of signal to load.
            model_type (NeuralNetworkTypeEnum): Type of neural network model to use for data adaptation.
            window_length (int): Length of the window used for segmenting the data.
            file_name (str): Name of the file to preprocess.

        Returns:
            tuple: Processed data, labels (1 = seizure) and patient groups.
        """

        mne.utils.set_log_level("CRITICAL")

        summaries = Loader.load_summary(dataset_type=dataset_type, file_name=file_name)

        Loader.load_segmented_data(summaries, signal_type=signal_type, window_length=window_length, overlap_shift_size=overlap_shift_size)

        Normalizer.normalize(summaries=summaries)

        data, labels, groups = Preprocessor.prepare(summaries=summaries)

        del summaries
        gc.collect()

        data = Transposer.transpose(signal_type=signal_type, model_type=model_type, data=data)

        return data, labels, groups
