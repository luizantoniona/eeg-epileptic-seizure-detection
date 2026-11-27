import sys
from PyQt5.QtWidgets import QHBoxLayout
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget
from GUI.Component.DatabaseWidget import DatabaseWidget
from GUI.Component.DatasetWidget import DatasetWidget
from GUI.Component.InfoPanelWidget import InfoPanelWidget


class DatasetTab(QWidget):
    """
    Class: DatasetTab

    Database and dataset configuration (same as `cli.py configure`): shows whether each one is configured and
    downloads / creates what is missing. Messages of the configuration are shown in the panel.
    """

    def __init__(self):
        super().__init__()
        self.database_widget = DatabaseWidget()
        self.dataset_widget = DatasetWidget()
        self.info_panel = InfoPanelWidget()
        sys.stdout = self.info_panel
        self.dataset_widget.combo_box.setCurrentIndex(1)  # CHBMIT, the only dataset: show its status right away

        selection_layout = QVBoxLayout()
        selection_layout.addWidget(self.database_widget)
        selection_layout.addWidget(self.dataset_widget)
        selection_layout.addStretch()

        layout = QHBoxLayout()
        layout.addLayout(selection_layout, 1)
        layout.addWidget(self.info_panel, 2)
        self.setLayout(layout)

    def refresh(self):
        pass

    def busy(self) -> bool:
        thread = getattr(self.dataset_widget, "configuration_thread", None)
        return thread is not None and thread.isRunning()
