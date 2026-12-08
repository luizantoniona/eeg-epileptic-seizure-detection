import gc

import mne
from mne.time_frequency import psd_array_welch

from Engine.Object.Signal.Signal import Signal


class PSDWelchSignal(Signal):
    """
    A class representing a Power Spectral Density signal model.
    """

    def __init__(self, mne_object: mne.io.BaseRaw):
        super().__init__(mne_object)

    def generate_data(self):
        """
        Generate PSD data for all file.
        """
        psd = self.mne_data.compute_psd(method="welch", n_jobs=4)

        self.data = psd.get_data()
        del psd
        gc.collect()

    def generate_segmented_data(self, t_min, t_max):
        """
        Generate segmented PSD data for a specified time interval. n_jobs=1: files are already processed in
        parallel by the Loader, so extra workers per window only add overhead.
        """
        psd = self.mne_data.compute_psd(method="welch", tmin=t_min, tmax=t_max, n_jobs=1)

        self.data_segmented.append(psd.get_data())
        del psd
        gc.collect()

    def generate_segmented_data_batch(self, t_mins: list, window_length: int):
        """
        Vectorized version of generate_segmented_data for many windows: same samples and the same
        parameters as Raw.compute_psd(method="welch") defaults (n_fft = min(2048, n_samples), Hamming,
        no overlap), computed in a single call per window length. Results are identical.
        """
        sfreq = self.mne_data.info["sfreq"]
        results = []

        for n_samples, (positions, segments) in self.raw_segments_by_length(t_mins, window_length).items():
            psds, _ = psd_array_welch(segments, sfreq, n_fft=min(2048, n_samples), n_jobs=1, verbose=False)
            results.append((positions, psds))

        self.store_batch(len(t_mins), results)
