"""
Module: ConvolutionalRecurrentNNFactory
"""

from Engine.IA.CRNN.CRNNBase import CRNNBase
from Engine.IA.CRNN.CRNNDWT import CRNNDWT
from Engine.IA.CRNN.CRNNPSD import CRNNPSD
from Engine.IA.CRNN.CRNNSpectrogram import CRNNSpectrogram
from Engine.IA.CRNN.CRNNTime import CRNNTime
from Engine.Object.Signal.SignalTypeEnum import SignalTypeEnum


def model_by_signal_type(signal_type: SignalTypeEnum, input_shape, window_length: int) -> CRNNBase:
    """
    CRNN model for the representation.
    """
    match signal_type:
        case SignalTypeEnum.Time:
            return CRNNTime(input_shape=input_shape, window_length=window_length)

        case SignalTypeEnum.PSDWelch:
            return CRNNPSD(input_shape=input_shape, window_length=window_length)

        case SignalTypeEnum.PSDMultitaper:
            return CRNNPSD(input_shape=input_shape, window_length=window_length)

        case SignalTypeEnum.Spectrogram:
            return CRNNSpectrogram(input_shape=input_shape, window_length=window_length)

        case SignalTypeEnum.DWT:
            return CRNNDWT(input_shape=input_shape, window_length=window_length)

        case _:
            return CRNNBase(input_shape=input_shape, window_length=window_length)
