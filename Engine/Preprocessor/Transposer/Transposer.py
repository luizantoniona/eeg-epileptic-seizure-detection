import numpy as np

from Engine.IA.NeuralNetworkTypeEnum import NeuralNetworkTypeEnum
from Engine.Object.Signal.SignalTypeEnum import SignalTypeEnum
from Engine.Object.Signal.TimeFrequency.DWTSignal import DWTSignal


class Transposer:
    """
    Arranges the segments in the input layout expected by each architecture and representation.
    """

    @staticmethod
    def transpose(signal_type: SignalTypeEnum, model_type: NeuralNetworkTypeEnum, data):
        """
        Transposes the input data based on the type of signal and model being used.

        - Time: (segments, samples, channels), plus a channel axis for CNN/CRNN.
        - PSD: (segments, channels, bins, 1) for CNN; (segments, bins, channels, 1) for CRNN, so pooling collapses the
          channel axis and the LSTM runs over frequency (with channels first the sequence would shrink to one step);
          unchanged (segments, channels, bins) for RNN.
        - Spectrogram: (segments, times, frequencies, channels).
        - DWT: (segments, steps, sub-bands, channels), as the spectrogram (DWTSignal.to_grid).

        Parameters:
        - signal_type (SignalTypeEnum): Type of signal being processed.
        - model_type (NeuralNetworkTypeEnum): Type of neural network model being used.
        - data: Data to be transposed (typically a NumPy array or similar structure).
        """
        if signal_type == SignalTypeEnum.Time:
            data = np.transpose(data, axes=(0, 2, 1))

            if model_type != NeuralNetworkTypeEnum.RNN:
                data = np.expand_dims(data, axis=-1)

        elif signal_type == SignalTypeEnum.PSDWelch or signal_type == SignalTypeEnum.PSDMultitaper:
            if model_type == NeuralNetworkTypeEnum.CRNN:
                data = np.expand_dims(np.transpose(data, axes=(0, 2, 1)), axis=-1)

            elif model_type == NeuralNetworkTypeEnum.CNN:
                data = np.expand_dims(data, axis=-1)

        elif signal_type == SignalTypeEnum.Spectrogram:
            data = np.transpose(data, axes=(0, 3, 2, 1))

        elif signal_type == SignalTypeEnum.DWT:
            data = DWTSignal.to_grid(data)

        else:
            print("TRANSPOSER - Não implementado")

        return data
