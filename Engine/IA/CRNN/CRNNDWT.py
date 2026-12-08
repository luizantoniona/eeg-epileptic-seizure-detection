import keras
import keras_tuner as kt

from Engine.IA.CRNN.CRNNBase import CRNNBase


class CRNNDWT(CRNNBase):
    """
    CRNN Model for DWT data training.
    Input: time x sub-band grid (steps, 6, channels); convolutions over time x sub-band, then LSTM over time.
    """

    def __init__(self, input_shape, window_length: int):
        super().__init__(input_shape, window_length)

    def construct_model(self, hyper_param: kt.HyperParameters):
        """
        Build the model with the hyperparameters of the trial (or the fixed values of the final training).
        """
        self.model = keras.models.Sequential()
        self.model.add(keras.layers.InputLayer(shape=self.input_shape))

        self.model.add(super().create_convolution_layer(hyper_param, min_value=8, max_value=64, step_value=8, default_value=16, padding="same", name="conv_1"))
        self.model.add(keras.layers.MaxPooling2D((3, 3)))
        self.model.add(super().create_dropout_layer(hyper_param, min_value=0.1, max_value=0.8, step_value=0.1, default_value=0.5, name="dropout_conv_1"))

        self.model.add(super().create_convolution_layer(hyper_param, min_value=16, max_value=128, step_value=8, default_value=32, padding="same", name="conv_2"))
        self.model.add(keras.layers.MaxPooling2D((2, 2)))
        self.model.add(super().create_dropout_layer(hyper_param, min_value=0.1, max_value=0.8, step_value=0.1, default_value=0.5, name="dropout_conv_2"))

        self.model.add(keras.layers.TimeDistributed(keras.layers.Flatten()))

        self.model.add(super().create_lstm_layer(hyper_param, min_value=8, max_value=64, step_value=8, default_value=32, return_sequences=True, name="lstm_1"))
        self.model.add(super().create_dropout_layer(hyper_param, min_value=0.1, max_value=0.8, step_value=0.1, default_value=0.5, name="dropout_lstm_1"))

        self.model.add(super().create_lstm_layer(hyper_param, min_value=8, max_value=32, step_value=8, default_value=16, name="lstm_2"))
        self.model.add(super().create_dropout_layer(hyper_param, min_value=0.1, max_value=0.8, step_value=0.1, default_value=0.5, name="dropout_lstm_2"))

        super().create_dense(hyper_param=hyper_param)

    def name(self):
        """
        Return the name of the model.
        """
        return super().name()

    def signal(self):
        """
        Return the signal type of the model.
        """
        return "DWT"
