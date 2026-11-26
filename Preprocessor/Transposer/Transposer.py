import numpy as np
from IA.NeuralNetworkTypeEnum import NeuralNetworkTypeEnum
from Object.Signal.SignalTypeEnum import SignalTypeEnum
from Object.Signal.TimeFrequency.DWTSignal import DWTSignal


class Transposer:
    @staticmethod
    def transpose(signal_type: SignalTypeEnum, model_type: NeuralNetworkTypeEnum, data):
        """
        Transposes the input data based on the type of signal and model being used.

        Parameters:
        - dataset_type (DatasetTypeEnum): Type of dataset being used.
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
                # (frequency bins, channels, 1): pooling collapses the channel axis and the LSTM runs over frequency.
                # With (channels, bins, 1) the channel axis would be the sequence and shrink to a single step.
                data = np.expand_dims(np.transpose(data, axes=(0, 2, 1)), axis=-1)

            elif model_type == NeuralNetworkTypeEnum.CNN:
                data = np.expand_dims(data, axis=-1)

        elif signal_type == SignalTypeEnum.Spectrogram:
            data = np.transpose(data, axes=(0, 3, 2, 1))

        elif signal_type == SignalTypeEnum.DWT:
            # (segments, channels, coefficients) -> (segments, steps, sub-bands, channels), as the spectrogram
            data = DWTSignal.to_grid(data)

        else:
            print("TRANSPOSER - Não implementado")

        return data
