import gc

import mne
import numpy as np
from mne.time_frequency import tfr_array_multitaper

from Object.Signal.Signal import Signal


class SpectrogramSignal(Signal):
    """
    A class representing a Spectrogram signal model.
    """

    def __init__(self, mne_object: mne.io.BaseRaw):
        super().__init__(mne_object)

    def generate_data(self):
        """
        Generate Spectrogram data for all file.
        """
        spectrogram = self.mne_data.compute_tfr(method="multitaper", freqs=self.frequencies(), n_jobs=4, n_cycles=self.frequencies())

        self.data = spectrogram.get_data()
        del spectrogram
        gc.collect()

    def generate_segmented_data(self, t_min, t_max):
        """
        Generate segmented Spectrogram data for a specified time interval. n_jobs=1: files are already processed
        in parallel by the Loader, so extra workers per window only add overhead.
        """
        spectrogram = self.mne_data.compute_tfr(method="multitaper", freqs=self.frequencies(), tmin=t_min, tmax=t_max, n_jobs=1, n_cycles=(self.frequencies() / 2))

        self.data_segmented.append(spectrogram.get_data())
        del spectrogram
        gc.collect()

    def generate_segmented_data_batch(self, t_mins: list, window_length: int):
        """
        Vectorized version of generate_segmented_data for many windows: same samples and the same
        parameters as Raw.compute_tfr(method="multitaper") defaults, computed in a single call per
        window length. Results are identical.
        """
        sfreq = self.mne_data.info["sfreq"]
        freqs = self.frequencies()
        results = []

        for n_samples, (positions, segments) in self.raw_segments_by_length(t_mins, window_length).items():
            power = tfr_array_multitaper(segments, sfreq, freqs, n_cycles=freqs / 2, output="power", n_jobs=1, verbose=False)
            results.append((positions, power))

        self.store_batch(len(t_mins), results)

    def frequencies(self):
        """
        Return the frequencies of interest for EEG bands:
        Delta: 0.5 - 3.5 Hz
        Theta: 3.5 - 7.5 Hz
        Alpha: 7.5 - 12.5 Hz
        Beta: 12.5 - 30 Hz
        Gamma: 30+ Hz
        """
        return np.array([0.5, 4, 8, 12, 16, 30, 60])
