import mne
import numpy as np
import pywt

from Engine.Object.Signal.Signal import Signal

WAVELET = "db4"
LEVEL = 5


class DWTSignal(Signal):
    """
    A class representing a discrete wavelet transform (DWT) signal model.

    Each segment is decomposed per channel with pywt.wavedec and the coefficients of all
    sub-bands are concatenated in the order [A5, D5, D4, D3, D2, D1], giving shape (channels, n_coefficients).

    Standard configuration from the literature (Daubechies-4, as in the related works), without parameter search.
    At 256 Hz, 5 levels split the signal into sub-bands that match the classical EEG bands:
    A5: 0-4 Hz (delta) | D5: 4-8 Hz (theta) | D4: 8-16 Hz (alpha) | D3: 16-32 Hz (beta) | D2: 32-64 Hz (gamma) |
    D1: 64-128 Hz. 5 is the maximum decomposition level for 1-second windows (pywt.dwt_max_level(256, "db4") == 5),
    so the same configuration is used for every window length.
    """

    def __init__(self, mne_object: mne.io.BaseRaw):
        super().__init__(mne_object)

    @staticmethod
    def transform(data: np.ndarray) -> np.ndarray:
        """
        DWT coefficients of every channel, concatenated as [A5, D5, D4, D3, D2, D1].
        """
        coefficients = pywt.wavedec(data, wavelet=WAVELET, level=LEVEL, axis=-1)
        return np.concatenate(coefficients, axis=-1)

    @staticmethod
    def band_lengths(n_samples: int) -> list[int]:
        """
        Number of coefficients of each sub-band [A5, D5, D4, D3, D2, D1] for a segment of n_samples (pywt.wavedec defaults).
        """
        filter_length = pywt.Wavelet(WAVELET).dec_len
        details = []
        length = n_samples

        for _ in range(LEVEL):
            length = pywt.dwt_coeff_len(length, filter_length, mode="symmetric")
            details.append(length)

        return [details[-1]] + details[::-1]

    @staticmethod
    def band_lengths_from_total(n_coefficients: int) -> list[int]:
        """
        Sub-band lengths of a concatenated coefficient vector (the segment length is not stored with the data).
        """
        for n_samples in range(n_coefficients // 2, 2 * n_coefficients):
            lengths = DWTSignal.band_lengths(n_samples)
            if sum(lengths) == n_coefficients:
                return lengths

        raise ValueError(f"No DWT decomposition produces {n_coefficients} coefficients")

    @staticmethod
    def to_grid(data: np.ndarray, chunk_size: int = 1024) -> np.ndarray:
        """
        Arrange the concatenated coefficients (segments, channels, coefficients) as a time x sub-band grid,
        (segments, steps, sub-bands, channels), the same layout as the spectrogram.

        Each sub-band is aligned in time with the finest one (D1): every coefficient is repeated over the time
        interval it covers (nearest index). No coefficient is lost, since no sub-band is longer than D1.
        Built in chunks so that a memory-mapped input is never fully copied at once.
        """
        n_segments, n_channels, n_coefficients = data.shape
        lengths = DWTSignal.band_lengths_from_total(n_coefficients)
        steps = lengths[-1]
        offsets = np.cumsum([0] + lengths[:-1])
        index = np.concatenate([offset + (np.arange(steps) * length) // steps for offset, length in zip(offsets, lengths)])

        grid = np.empty((n_segments, steps, len(lengths), n_channels), dtype=np.float32)

        for start in range(0, n_segments, chunk_size):
            chunk = np.asarray(data[start : start + chunk_size])[:, :, index]
            grid[start : start + chunk_size] = chunk.reshape(len(chunk), n_channels, len(lengths), steps).transpose(0, 3, 2, 1)

        return grid

    def generate_data(self):
        """
        Generate DWT data for all file.
        """
        self.data = DWTSignal.transform(self.mne_data.get_data())

    def generate_segmented_data(self, t_min, t_max):
        """
        Generate segmented DWT data for a specified time interval.
        """
        self.data_segmented.append(DWTSignal.transform(self.mne_data.get_data(tmin=t_min, tmax=t_max)))
