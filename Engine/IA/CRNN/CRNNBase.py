import keras
import keras_tuner as kt

from Engine.IA.NNBase import NNBase


class CRNNBase(NNBase):
    """
    CRNN Base Model
    """

    def __init__(self, input_shape, window_length: int):
        super().__init__(input_shape, window_length)
        self.convolution_counter: int = 0
        self.lstm_count: int = 0
        self.gru_count: int = 0

    def name(self):
        """
        Return the name of the model.
        """
        return "CRNN"

    def create_dropout_layer(self, hyper_param: kt.HyperParameters, min_value: float, max_value: float, step_value: float, default_value: float, name: str = None):
        """
        Dropout layer whose rate is a hyperparameter (see NNBase.create_dropout_layer).
        """
        return super().create_dropout_layer(hyper_param, min_value, max_value, step_value, default_value, name=name)

    def create_convolution_layer(self, hyper_param: kt.HyperParameters, min_value: int, max_value: int, step_value: int, default_value: int, padding: str = "valid", name: str = None):
        """
        Conv2D 3x3 (ReLU) whose number of filters is a hyperparameter; `name` identifies it (default: conv_<count>).
        """
        name = name or f"conv_{self.convolution_counter}"
        convolution_layer = keras.layers.Conv2D(hyper_param.Int(name=name, min_value=min_value, max_value=max_value, step=step_value, default=default_value), kernel_size=(3, 3), activation="relu", padding=padding)
        self.convolution_counter = self.convolution_counter + 1
        return convolution_layer

    def create_lstm_layer(self, hyper_param: kt.HyperParameters, min_value: int, max_value: int, step_value: int, default_value: int, return_sequences: bool = False, name: str = None):
        """
        LSTM layer whose number of units is a hyperparameter; `name` identifies it (default: lstm_<count>).
        """
        name = name or f"lstm_{self.lstm_count}"
        lstm_layer = keras.layers.LSTM(
            units=hyper_param.Int(name=name, min_value=min_value, max_value=max_value, step=step_value, default=default_value),
            return_sequences=return_sequences,
        )
        self.lstm_count = self.lstm_count + 1
        return lstm_layer

    def create_gru_layer(self, hyper_param: kt.HyperParameters, min_value: int, max_value: int, step_value: int, default_value: int, return_sequences: bool = False, name: str = None):
        """
        GRU layer whose number of units is a hyperparameter; `name` identifies it (default: gru_<count>).
        """
        name = name or f"gru_{self.gru_count}"
        gru_layer = keras.layers.GRU(
            units=hyper_param.Int(name=name, min_value=min_value, max_value=max_value, step=step_value, default=default_value),
            return_sequences=return_sequences,
        )
        self.gru_count += 1
        return gru_layer

    def create_dense(self, hyper_param: kt.HyperParameters):
        """
        Dense block: Dense -> Dropout -> Dense -> Dropout -> Dense(1, sigmoid).
        """
        self.model.add(super().create_dense_layer(hyper_param, min_value=32, max_value=256, step_value=8, default_value=128, name="dense_1"))
        self.model.add(super().create_dropout_layer(hyper_param, min_value=0.1, max_value=0.8, step_value=0.1, default_value=0.5, name="dropout_dense_1"))

        self.model.add(super().create_dense_layer(hyper_param, min_value=16, max_value=128, step_value=8, default_value=64, name="dense_2"))
        self.model.add(super().create_dropout_layer(hyper_param, min_value=0.1, max_value=0.8, step_value=0.1, default_value=0.5, name="dropout_dense_2"))

        self.model.add(keras.layers.Dense(1, activation="sigmoid"))
