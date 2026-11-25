import mne
import numpy as np
import pywt
from Object.Signal.Signal import Signal

# Standard configuration from the literature (Daubechies-4, as in the related works), without parameter search.
# At 256 Hz, 5 levels split the signal into sub-bands that match the classical EEG bands:
#   A5: 0-4 Hz (delta) | D5: 4-8 Hz (theta) | D4: 8-16 Hz (alpha) | D3: 16-32 Hz (beta)
#   D2: 32-64 Hz (gamma) | D1: 64-128 Hz
# 5 is the maximum decomposition level for 1-second windows (pywt.dwt_max_level(256, "db4") == 5),
# so the same configuration is used for every window length.
WAVELET = "db4"
LEVEL = 5


class DWTSignal(Signal):
    """
    A class representing a discrete wavelet transform (DWT) signal model.

    Each segment is decomposed per channel with pywt.wavedec and the coefficients of all
    sub-bands are concatenated in the order [A5, D5, D4, D3, D2, D1], giving shape (channels, n_coefficients).
    """

    def __init__(self, mne_object: mne.io.BaseRaw):
        super().__init__(mne_object)

    @staticmethod
    def transform(data: np.ndarray) -> np.ndarray:
        coefficients = pywt.wavedec(data, wavelet=WAVELET, level=LEVEL, axis=-1)
        return np.concatenate(coefficients, axis=-1)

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
