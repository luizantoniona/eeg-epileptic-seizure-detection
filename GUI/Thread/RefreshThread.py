from PyQt5.QtCore import pyqtSignal
from PyQt5.QtCore import QThread


class RefreshThread(QThread):
    """
    Reads a tab's state from disk (logs, queue, database) outside the GUI thread, so the window keeps responding.
    Emits the snapshot, or the error.
    """

    done = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, snapshot):
        super().__init__()
        self.snapshot = snapshot

    def run(self):
        """
        Read the snapshot and emit it (or the error).
        """
        try:
            self.done.emit(self.snapshot())
        except Exception as error:
            self.failed.emit(str(error))
