from PyQt5.QtCore import Qt
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QHBoxLayout
from PyQt5.QtWidgets import QLabel
from PyQt5.QtWidgets import QTabWidget
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget

from GUI.Component.ActionButton import ActionButton
from GUI.Component.ConfirmDialog import ConfirmDialog
from GUI.Style.Theme import Theme
from GUI.Tab.DatasetTab import DatasetTab
from GUI.Tab.PredictionsTab import PredictionsTab
from GUI.Tab.ProgressTab import ProgressTab
from GUI.Tab.QueueTab import QueueTab
from GUI.Tab.ResultsTab import ResultsTab
from GUI.Thread.RefreshThread import RefreshThread

TITLE = "EEG Epileptic Seizure Detection"
REFRESH_MS = 5000


class MainWindow(QWidget):
    """
    Tabs: Dataset (configuration), Queue (experiment queue), Progress (training in progress), Results (finished folds)
    and Predictions (continuous prediction of a recording).
    Every REFRESH_MS, and when the tab changes, the visible tab's state is read from data/ in a background thread
    (snapshot) and then shown; the GUI never runs the training itself, so closing it does not stop the queue.
    The footer switches between the light and dark themes. Tab titles are never elided.
    """

    def __init__(self):
        super().__init__()
        self.setObjectName("MainWindow")
        self.setWindowTitle(TITLE)
        self.setGeometry(100, 100, 1280, 820)
        self.refresh_thread: RefreshThread | None = None
        self.refresh_pending = False

        self.dataset_tab = DatasetTab()
        self.queue_tab = QueueTab()
        self.progress_tab = ProgressTab()
        self.results_tab = ResultsTab()
        self.predictions_tab = PredictionsTab()

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setElideMode(Qt.ElideNone)
        self.tabs.addTab(self.dataset_tab, "Dataset")
        self.tabs.addTab(self.queue_tab, "Queue")
        self.tabs.addTab(self.progress_tab, "Progress")
        self.tabs.addTab(self.results_tab, "Results")
        self.tabs.addTab(self.predictions_tab, "Predictions")
        self.tabs.currentChanged.connect(self.refresh)

        self.author_label = QLabel('<a href="https://github.com/luizantoniona">Author: Luiz Antonio Nicolau Anghinoni</a>')
        self.author_label.setOpenExternalLinks(True)
        self.theme_button = ActionButton("", "flat", on_click=self.on_toggle_theme)
        self.update_theme_button()

        footer = QHBoxLayout()
        footer.setContentsMargins(12, 0, 12, 0)
        footer.addWidget(self.author_label, 1)
        footer.addWidget(self.theme_button)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 8)
        layout.addWidget(self.tabs)
        layout.addLayout(footer)
        self.setLayout(layout)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(REFRESH_MS)
        self.refresh()

    def refresh(self):
        """
        Read the visible tab's state in a background thread. If a read is still running (e.g. the tab changed during
        it), read again as soon as it ends.
        """
        if self.refresh_thread is not None and self.refresh_thread.isRunning():
            self.refresh_pending = True
            return

        self.refresh_pending = False
        tab = self.tabs.currentWidget()

        self.refresh_thread = RefreshThread(tab.snapshot)
        self.refresh_thread.done.connect(lambda snapshot, tab=tab: self.on_snapshot(tab, snapshot))
        self.refresh_thread.failed.connect(self.on_refresh_error)
        self.refresh_thread.finished.connect(self.on_refresh_finished)
        self.refresh_thread.start()

    def on_snapshot(self, tab, snapshot):
        """
        Show the snapshot if its tab is still the visible one.
        """
        if tab is self.tabs.currentWidget():
            tab.show_snapshot(snapshot)

        self.setWindowTitle(TITLE)

    def on_refresh_error(self, error: str):
        """
        Show a read error in the title (e.g. a state file being replaced or a process ending between two reads); the
        next refresh tries again.
        """
        self.setWindowTitle(f"{TITLE} (refresh error: {error})")

    def on_refresh_finished(self):
        """
        Run the refresh requested while the previous one was running.
        """
        if self.refresh_pending:
            self.refresh()

    def update_theme_button(self):
        """
        Label of the theme button: the theme it switches to.
        """
        self.theme_button.setText("Dark theme" if Theme.current == "light" else "Light theme")

    def on_toggle_theme(self):
        """
        Switch the theme and fill the tables again, since cell colors are set per item.
        """
        Theme.toggle()
        self.update_theme_button()

        for tab in (self.queue_tab, self.results_tab, self.predictions_tab):
            tab.repaint_theme()

    def closeEvent(self, a0):
        """
        Ask before interrupting a dataset configuration and wait for the background threads.
        """
        if self.dataset_tab.busy():
            if not ConfirmDialog.ask(self, "Close", "The dataset configuration is running and will be interrupted. Close anyway?"):
                a0.ignore()
                return

        for thread in [self.refresh_thread] + [tab.task for tab in (self.queue_tab, self.progress_tab, self.results_tab, self.predictions_tab)]:
            if thread is not None and thread.isRunning():
                thread.wait()

        a0.accept()  # type: ignore
