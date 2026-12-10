"""
Module: RecurrentNNFactory
"""

from Engine.IA.RNN.RNNBase import RNNBase
from Engine.IA.RNN.RNNDWT import RNNDWT
from Engine.IA.RNN.RNNPSD import RNNPSD
from Engine.IA.RNN.RNNSpectrogram import RNNSpectrogram
from Engine.IA.RNN.RNNTime import RNNTime
from Engine.Object.Signal.SignalTypeEnum import SignalTypeEnum


def model_by_signal_type(signal_type: SignalTypeEnum, input_shape, window_length: int) -> RNNBase:
    """
    RNN model for the representation.
    """
    match signal_type:
        case SignalTypeEnum.Time:
            return RNNTime(input_shape=input_shape, window_length=window_length)

        case SignalTypeEnum.PSDWelch:
            return RNNPSD(input_shape=input_shape, window_length=window_length)

        case SignalTypeEnum.PSDMultitaper:
            return RNNPSD(input_shape=input_shape, window_length=window_length)

        case SignalTypeEnum.Spectrogram:
            return RNNSpectrogram(input_shape=input_shape, window_length=window_length)

        case SignalTypeEnum.DWT:
            return RNNDWT(input_shape=input_shape, window_length=window_length)

        case _:
            return RNNBase(input_shape=input_shape, window_length=window_length)
