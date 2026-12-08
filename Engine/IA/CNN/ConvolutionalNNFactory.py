"""
Module: ConvolutionalNNFactory
"""

from Engine.IA.CNN.CNNBase import CNNBase
from Engine.IA.CNN.CNNDWT import CNNDWT
from Engine.IA.CNN.CNNPSD import CNNPSD
from Engine.IA.CNN.CNNSpectrogram import CNNSpectrogram
from Engine.IA.CNN.CNNTime import CNNTime
from Engine.Object.Signal.SignalTypeEnum import SignalTypeEnum


def model_by_signal_type(signal_type: SignalTypeEnum, input_shape, window_length: int) -> CNNBase:
    """
    CNN model for the representation.
    """
    match signal_type:
        case SignalTypeEnum.Time:
            return CNNTime(input_shape=input_shape, window_length=window_length)

        case SignalTypeEnum.PSDWelch:
            return CNNPSD(input_shape=input_shape, window_length=window_length)

        case SignalTypeEnum.PSDMultitaper:
            return CNNPSD(input_shape=input_shape, window_length=window_length)

        case SignalTypeEnum.Spectrogram:
            return CNNSpectrogram(input_shape=input_shape, window_length=window_length)

        case SignalTypeEnum.DWT:
            return CNNDWT(input_shape=input_shape, window_length=window_length)

        case _:
            return CNNBase(input_shape=input_shape, window_length=window_length)
