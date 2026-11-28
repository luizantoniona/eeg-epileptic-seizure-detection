import gc

import mne
import numpy as np


class Signal:
    """
    A class representing an MNE signal model.

    Attributes:
    ----------
    mne_data : mne.io.Raw
        MNE raw data object.
    data : None
        Placeholder for processed data.
    data_segmented : list
        List to store segmented data.
    label_segmented : list
        List to store labels about data segments.
    """

    def __init__(self, mne_object: mne.io.BaseRaw):
        self.mne_data: mne.io.BaseRaw = mne_object

        self.data = None
        self.data_segmented: list = []
        self.label_segmented: list = []

    def get_data(self):
        """
        Representation of the whole file (generate_data).
        """
        return self.data

    def get_data_segmented(self):
        """
        Representation of each window.
        """
        return self.data_segmented

    def get_label_segmented(self):
        """
        Label of each window.
        """
        return self.label_segmented

    def generate_data(self):
        """
        Compute the representation of the whole file.
        """
        raise NotImplementedError()

    def generate_segmented_data(self, t_min, t_max):
        """
        Compute the representation of the window [t_min, t_max] and append it to data_segmented.
        """
        raise NotImplementedError()

    def generate_segmented_data_batch(self, t_mins: list, window_length: int):
        """
        Generate segmented data for several windows [t_min, t_min + window_length], in order.
        Subclasses may override it with a vectorized computation that gives identical results.
        """
        for t_min in t_mins:
            self.generate_segmented_data(t_min, t_min + window_length)

    def raw_segments_by_length(self, t_mins: list, window_length: int) -> dict:
        """
        Raw samples of each window, cropped exactly as MNE crops Raw.compute_psd/compute_tfr(tmin, tmax),
        grouped by number of samples (windows at the end of a file can be shorter).

        Returns:
            dict: {n_samples: (positions in t_mins, array (n_windows, n_channels, n_samples))}
        """
        groups: dict = {}

        for position, t_min in enumerate(t_mins):
            start, stop = self.mne_data._tmin_tmax_to_start_stop(t_min, t_min + window_length)
            segment = self.mne_data.get_data(start=start, stop=stop)

            groups.setdefault(segment.shape[-1], ([], []))
            groups[segment.shape[-1]][0].append(position)
            groups[segment.shape[-1]][1].append(segment)

        return {n_samples: (positions, np.array(segments)) for n_samples, (positions, segments) in groups.items()}

    def store_batch(self, n_windows: int, results: list):
        """
        Append batch results to data_segmented in the original window order.

        Args:
            results: list of (positions, array) pairs, one per group of windows.
        """
        ordered = [None] * n_windows

        for positions, values in results:
            for position, value in zip(positions, values):
                ordered[position] = value

        self.data_segmented.extend(ordered)

    def delete_mne_data(self):
        """
        Delete mne_data from memory.
        """
        if self.mne_data is not None:
            self.mne_data.close()
            del self.mne_data
            gc.collect()
