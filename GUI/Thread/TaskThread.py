from PyQt5.QtCore import pyqtSignal
from PyQt5.QtCore import QThread


class TaskThread(QThread):
    """
    Class: TaskThread

    Runs a short blocking action (e.g. stopping a training process, which waits up to 30 s) without freezing the
    window. Emits the action's message, or the error text.
    """

    done = pyqtSignal(str)

    def __init__(self, action):
        super().__init__()
        self.action = action

    def run(self):
        try:
            self.done.emit(str(self.action()))
        except Exception as error:
            self.done.emit(f"error: {error}")
