import keras
import keras_tuner as kt
import matplotlib.pyplot as plt
import numpy as np

from Engine.IA.TrainingDropMonitor import TrainingDropMonitor


class NNBase:
    """
    Neural Network Basic Model methods
    """

    def __init__(self, input_shape, window_length: int):
        self.input_shape = input_shape
        self.window_length = window_length
        self.model: keras.Model
        self.dense_count: int = 0
        self.dropout_count: int = 0
        self.callbacks = []
        self.predictions: np.ndarray

    def construct_model(self, hyper_param: kt.HyperParameters):
        """
        Build self.model with the hyperparameters of the trial (or the fixed values of the final training).
        """
        raise NotImplementedError()

    def name(self):
        """
        Return the name of the architecture.
        """
        raise NotImplementedError()

    def signal(self):
        """
        Return the signal type of the model.
        """
        raise NotImplementedError()

    def create_dense_layer(self, hyper_param: kt.HyperParameters, min_value: int, max_value: int, step_value: int, default_value: int, name: str = None):
        """
        Dense layer (ReLU) whose number of units is a hyperparameter; `name` identifies it (default: dense_<count>).
        """
        name = name or f"dense_{self.dense_count}"
        dense_layer = keras.layers.Dense(hyper_param.Int(name=name, min_value=min_value, max_value=max_value, step=step_value, default=default_value), activation="relu")
        self.dense_count = self.dense_count + 1
        return dense_layer

    def create_dropout_layer(self, hyper_param: kt.HyperParameters, min_value: float, max_value: float, step_value: float, default_value: float, name: str = None):
        """
        Dropout layer whose rate is a hyperparameter; `name` identifies it (default: dropout_<count>).
        """
        name = name or f"dropout_{self.dropout_count}"
        dropout_layer = keras.layers.Dropout(hyper_param.Float(name=name, min_value=min_value, max_value=max_value, step=step_value, default=default_value))
        self.dropout_count = self.dropout_count + 1
        return dropout_layer

    def compile(self, hyper_param: kt.HyperParameters):
        """
        Compile with Adam (learning rate as a hyperparameter) and binary cross-entropy.
        """
        optimizer = keras.optimizers.Adam(hyper_param.Float(name="learning_rate", min_value=1e-5, max_value=1e-3, sampling="log", default=1e-3))
        self.model.compile(optimizer=optimizer, loss="binary_crossentropy", metrics=["accuracy"])

    def fit(self, train_data, train_labels, num_epochs, batch_size, val_data, val_labels, extra_callbacks=None):
        """
        Train the model with the provided training data and labels.
        """
        self.add_callbacks()
        if extra_callbacks:
            self.callbacks.extend(extra_callbacks)

        self.history = self.model.fit(
            train_data,
            train_labels,
            epochs=num_epochs,
            batch_size=batch_size,
            validation_data=(val_data, val_labels),
            callbacks=self.callbacks,
        )

    def add_callbacks(self, monitor="val_loss", mode="min", patience=5, min_delta=0.2):
        """
        Add callbacks for training.
        - TrainingDropMonitor: keeps the weights of the epoch with the best `monitor` (lowest validation loss by
          default) and stops training when it worsens by more than `min_delta` for `patience` epochs.

        Parameters:
        - monitor: The metric to monitor, default is 'val_loss'.
        - mode: 'min' when lower is better (loss), 'max' when higher is better (accuracy).
        - patience: The number of sharp worsenings tolerated before stopping.
        - min_delta: The worsening that counts as sharp.
        """
        if not hasattr(self, "callbacks") or self.callbacks is None:
            self.callbacks = []

        drop_monitor = TrainingDropMonitor(monitor=monitor, min_delta=min_delta, patience=patience, mode=mode)

        self.callbacks.extend([drop_monitor])

    def summary(self):
        """
        Print the summary of the model.
        """
        self.model.summary()

    def plot_train_val(self):
        """
        Plot training and validation accuracy over epochs.
        """
        plt.title(self.name() + " " + self.signal() + " " + str(self.window_length))
        plt.plot(self.history.history["accuracy"], label="accuracy")
        plt.plot(self.history.history["val_accuracy"], label="val_accuracy")
        plt.xlabel("Epoch")
        plt.xlim(left=0)
        plt.ylabel("Accuracy")
        plt.ylim([0.5, 1])
        plt.legend(loc="lower right")

    def predict_classes(self, X_test):
        """
        Predict seizure probabilities (stored in self.probabilities) and binary classes (self.predictions, 1 = seizure).
        """
        self.probabilities = self.model.predict(X_test).ravel()
        self.predictions = (self.probabilities > 0.5).astype(np.int32)

    def predict(self, X_test):
        """
        Make predictions on the test data.
        """
        predictions = self.model.predict(X_test)
        self.predictions = predictions

    def print_predictions(self, y_test):
        """
        Print predicted and real labels for the test set.
        """
        for i in range(len(y_test)):
            print("PREDICTION: " + str(self.predictions[i]) + " | " + "REAL: " + str(y_test[i]))

    def save_model(self, filepath: str):
        """
        Save the model to the specified filepath.
        """
        self.model.save(filepath)

    def load_model(self, filepath: str):
        """
        Load the model from the specified filepath.
        """
        self.model = keras.models.load_model(filepath)
