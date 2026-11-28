"""
Module: ConvolutionalRecurrentNNFactory
"""

from IA.CRNN.CRNNBase import CRNNBase
from IA.CRNN.CRNNDWT import CRNNDWT
from IA.CRNN.CRNNPSD import CRNNPSD
from IA.CRNN.CRNNSpectogram import CRNNSpectrogram
from IA.CRNN.CRNNTime import CRNNTime
from Object.Signal.SignalTypeEnum import SignalTypeEnum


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
