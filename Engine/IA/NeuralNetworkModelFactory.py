"""
Module: NeuralNetworkModelFactory
"""

import Engine.IA.CNN.ConvolutionalNNFactory as ConvolutionalNNFactory
import Engine.IA.CRNN.ConvolutionalRecurrentNNFactory as ConvolutionalRecurrentNNFactory
import Engine.IA.RNN.RecurrentNNFactory as RecurrentNNFactory
from Engine.IA.NeuralNetworkTypeEnum import NeuralNetworkTypeEnum
from Engine.IA.NNBase import NNBase
from Engine.Object.Signal.SignalTypeEnum import SignalTypeEnum


def model_by_type(model_type: NeuralNetworkTypeEnum, signal_type: SignalTypeEnum, input_shape, window_length: int) -> NNBase:
    """
    Model of the architecture for the representation.
    """
    match model_type:
        case NeuralNetworkTypeEnum.RNN:
            return RecurrentNNFactory.model_by_signal_type(signal_type=signal_type, input_shape=input_shape, window_length=window_length)

        case NeuralNetworkTypeEnum.CNN:
            return ConvolutionalNNFactory.model_by_signal_type(signal_type=signal_type, input_shape=input_shape, window_length=window_length)

        case NeuralNetworkTypeEnum.CRNN:
            return ConvolutionalRecurrentNNFactory.model_by_signal_type(signal_type=signal_type, input_shape=input_shape, window_length=window_length)

        case _:
            return NNBase(input_shape=input_shape, window_length=window_length)
