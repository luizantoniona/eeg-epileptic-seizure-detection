import mne
import numpy as np

import Engine.Dataset.Dataset as Dataset
import Engine.Utils.Paths as Paths
import Engine.Object.Signal.SignalFactory as SignalFactory
from Engine.Object.Signal.Signal import Signal
from Engine.Object.Signal.SignalTypeEnum import SignalTypeEnum


class Summary:
    """
    A class representing a summary of data.

    Attributes:
    - dataset_name (str): Name of the dataset.
    - record_name (str): Name of the record.
    - file_name (str): Name of the data file.
    - start_time (str): Start time of the data.
    - end_time (str): End time of the data.
    - nr_occurrence (int): Number of occurrence of the disease in the data.
    - start_occurrence (list): List of start times of disease occurrence.
    - end_occurrence (list): List of end times of disease occurrence.
    - nr_channels (int): Number of data channels.
    - ds_channels (list): List of data channels.
    - disease_type (str): Type of the disease.
    - signal: An instance of signal model (Signal).
    """

    def __init__(self, dataset_name: str, record_name: str, file_name: str, start_time, end_time, nr_occurrence: int, start_occurrence, end_occurrence, nr_channels, ds_channels, disease_type: str):
        self.dataset_name = dataset_name
        self.record_name = record_name
        self.file_name = file_name
        self.start_time = start_time
        self.end_time = end_time
        self.nr_occurrence = nr_occurrence
        self.start_occurrence = start_occurrence
        self.end_occurrence = end_occurrence
        self.nr_channels = nr_channels
        self.ds_channels = ds_channels
        self.disease_type = disease_type
        self.signal: Signal

    def __str__(self):
        return f"{self.record_name}:({self.file_name})"

    def fullpath(self):
        """
        Return the full path of the data file.
        """
        return f"{Paths.dataset_dir(self.dataset_name)}/{self.record_name}/{self.file_name}"

    def get_nr_occurrence(self):
        """
        Return the number of seizures in the file.
        """
        return self.nr_occurrence

    def duration(self):
        """
        Return the duration of the data in seconds.
        """
        duration = self.end_time - self.start_time
        return duration.total_seconds()

    def start_time_of_ocurrence(self, nr_seizure=0):
        """
        Return the start time of a specific seizure (0-based index).
        """
        if nr_seizure >= self.nr_occurrence:
            return 0
        else:
            return self.start_occurrence[nr_seizure]

    def end_time_of_ocurrence(self, nr_seizure=0):
        """
        Return the end time of a specific seizure (0-based index).
        """
        if nr_seizure >= self.nr_occurrence:
            return 0
        else:
            return self.end_occurrence[nr_seizure]

    def has_anomaly_in_interval(self, tmin, tmax) -> str:
        """
        Label of the window [tmin, tmax]: the disease type if it overlaps any seizure, including windows that contain
        a whole seizure shorter than the window (e.g. 10 s windows); "normal" otherwise.
        """
        has_anomaly = "normal"

        for i in range(self.nr_occurrence):
            if tmin < self.end_time_of_ocurrence(i) and tmax > self.start_time_of_ocurrence(i):
                has_anomaly = self.disease_type

        return has_anomaly

    def generate_segmented_data(self, signal_type: SignalTypeEnum, window_length: int):
        """
        Compute the representation of the windows chosen by the Segmenter (self.window_starts, labels in
        self.window_labels, 1 = seizure) and of its statistics windows (self.statistics_windows). All windows of
        the file are computed together (vectorized when the signal type supports it).
        """
        self.signal: Signal = SignalFactory.signal_by_type(signal_type, self.read_edf())
        self.signal.generate_segmented_data_batch(self.window_starts + self.statistics_starts, window_length)

        n_windows = len(self.window_starts)
        values = np.array(self.signal.data_segmented)

        self.signal.data_segmented = values[:n_windows]
        self.signal.label_segmented = np.array(self.window_labels, dtype=np.int32)
        self.statistics_windows = values[n_windows:]
        self.signal.delete_mne_data()

    def read_edf(self):
        """
        Read the EDF file with the channels of the dataset, in a fixed order, and the seizures as annotations.
        """
        mne_model = Dataset.read_raw(self.dataset_name, self.fullpath())

        if self.nr_occurrence > 0:
            start_times = []
            duration = []
            event_name = []

            for ocurrence_index in range(self.nr_occurrence):
                start_times.append(self.start_occurrence[ocurrence_index])
                duration.append(self.end_occurrence[ocurrence_index] - self.start_occurrence[ocurrence_index])
                event_name.append("Anomaly - " + str(ocurrence_index))

            mne_model.set_annotations(mne.Annotations(np.array(start_times), np.array(duration), np.array(event_name)))

        return mne_model
