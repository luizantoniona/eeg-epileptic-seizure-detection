import gc

import mne
import numpy as np
from mne.time_frequency import tfr_array_multitaper

from Engine.Object.Signal.Signal import Signal

# Windows per tfr_array_multitaper call (bounds the memory of long windows).
CHUNK_WINDOWS = 64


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
        Generate segmented Spectrogram data for a specified time interval.
        """
        self.generate_segmented_data_batch([t_min], t_max - t_min)

    def generate_segmented_data_batch(self, t_mins: list, window_length: int):
        """
        Spectrogram of each window [t_min, t_min + window_length], in order, with the parameters of
        Raw.compute_tfr(method="multitaper") defaults. Every window has exactly window_length * sfreq samples (as in
        TimeSignal), so all windows share the same time axis, including the last window of the file. Computed in
        chunks of CHUNK_WINDOWS and stored as float32 (the precision of the cache).
        """
        sfreq = self.mne_data.info["sfreq"]
        freqs = self.frequencies()
        n_samples = int(round(window_length * sfreq))

        for chunk in range(0, len(t_mins), CHUNK_WINDOWS):
            starts = [int(round(t_min * sfreq)) for t_min in t_mins[chunk : chunk + CHUNK_WINDOWS]]
            segments = np.array([self.mne_data.get_data(start=start, stop=start + n_samples) for start in starts])

            power = tfr_array_multitaper(segments, sfreq, freqs, n_cycles=freqs / 2, output="power", n_jobs=1, verbose=False)
            self.data_segmented.extend(power.astype(np.float32))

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
