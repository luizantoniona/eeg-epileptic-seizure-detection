import keras
import numpy as np


class TrainingDropMonitor(keras.callbacks.Callback):
    """
    Custom callback that keeps the weights of the best epoch of the monitored metric (restored at the end of
    training) and stops training if the metric worsens by more than a specified delta.

    mode="max" for metrics where higher is better (e.g. val_accuracy), "min" where lower is better (e.g. val_loss).
    """

    def __init__(self, monitor="val_accuracy", min_delta=0.2, patience=1, mode="max"):
        super(TrainingDropMonitor, self).__init__()
        self.monitor = monitor
        self.min_delta = min_delta
        self.patience = patience
        self.sign = 1 if mode == "max" else -1
        self.previous = None
        self.best_weights = None
        self.best = -np.inf
        self.best_epoch = None
        self.wait = 0

    def on_epoch_end(self, epoch, logs=None):
        """
        Keep the weights when the metric improves; stop after `patience` sharp worsenings.
        """
        current = logs.get(self.monitor)
        if current is None:
            return

        score = self.sign * current

        if score > self.best:
            self.best = score
            self.best_weights = self.model.get_weights()
            self.best_epoch = epoch + 1
            self.wait = 0

        if self.previous is None:
            self.previous = score
            return

        if score < self.previous - self.min_delta:
            self.wait += 1
            print(f"Warning: {self.monitor} worsened by more than {self.min_delta} on epoch {epoch + 1}")

            if self.wait >= self.patience:
                self.model.stop_training = True
                self.model.set_weights(self.best_weights)
                print(f"Stopping training early. {self.monitor} worsened significantly. Restoring best weights from epoch {self.best_epoch}.")
        else:
            self.wait = 0

        self.previous = score

    def on_train_end(self, logs=None):
        """
        Restore the weights of the best epoch.
        """
        if self.best_weights is not None:
            self.model.set_weights(self.best_weights)
            print(f"Restored model to best weights from training (epoch {self.best_epoch}).")
