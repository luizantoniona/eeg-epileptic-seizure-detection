from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QLabel
from PyQt5.QtWidgets import QMessageBox
from PyQt5.QtWidgets import QTabWidget
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget
from GUI.Tab.DatasetTab import DatasetTab
from GUI.Tab.ProgressTab import ProgressTab
from GUI.Tab.QueueTab import QueueTab

TITLE = "EEG Epileptic Seizure Detection"
REFRESH_MS = 5000


class MainWindow(QWidget):
    """
    Class: MainWindow

    Tabs: Dataset (configuration), Queue (experiment queue) and Progress (training in progress).
    The visible tab is refreshed every REFRESH_MS from the files in data/ (the GUI never runs the training itself,
    so closing it does not stop the queue).
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle(TITLE)
        self.setGeometry(100, 100, 1200, 800)

        self.dataset_tab = DatasetTab()
        self.queue_tab = QueueTab()
        self.progress_tab = ProgressTab()

        self.tabs = QTabWidget()
        self.tabs.addTab(self.dataset_tab, "Dataset")
        self.tabs.addTab(self.queue_tab, "Queue")
        self.tabs.addTab(self.progress_tab, "Progress")
        self.tabs.currentChanged.connect(self.refresh)

        self.author_label = QLabel('<a href="https://github.com/luizantoniona">Author: Luiz Antonio Nicolau Anghinoni</a>')
        self.author_label.setOpenExternalLinks(True)

        layout = QVBoxLayout()
        layout.addWidget(self.tabs)
        layout.addWidget(self.author_label)
        self.setLayout(layout)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(REFRESH_MS)

    def refresh(self):
        try:
            self.tabs.currentWidget().refresh()
        except Exception as error:
            # A state file being replaced or a process ending between two reads: show it and try again next time.
            self.setWindowTitle(f"{TITLE} (refresh error: {error})")
        else:
            self.setWindowTitle(TITLE)

    def closeEvent(self, a0):
        if self.dataset_tab.busy():
            if QMessageBox.question(self, "Close", "The dataset configuration is running and will be interrupted. Close anyway?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                a0.ignore()
                return
        for tab in (self.queue_tab, self.progress_tab):
            if tab.busy():
                tab.task.wait()
        a0.accept()  # type: ignore
