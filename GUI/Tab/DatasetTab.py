import sys

from PyQt5.QtWidgets import QHBoxLayout
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget

from GUI.Component.DatabaseWidget import DatabaseWidget
from GUI.Component.DatasetWidget import DatasetWidget
from GUI.Component.InfoPanelWidget import InfoPanelWidget
from GUI.Component.Section import Section


class DatasetTab(QWidget):
    """
    Database and dataset configuration (same as `cli.py configure`): shows whether each one is configured and
    downloads / creates what is missing. Messages of the configuration are shown in the panel. CHBMIT, the only
    dataset, is selected at start, so its status is shown right away.
    """

    def __init__(self):
        super().__init__()
        self.database_widget = DatabaseWidget()
        self.dataset_widget = DatasetWidget()
        self.info_panel = InfoPanelWidget()
        sys.stdout = self.info_panel
        self.dataset_widget.combo_box.setCurrentIndex(1)

        configuration = Section("Configuration").add(self.database_widget).add(self.dataset_widget)
        messages = Section("Messages").add(self.info_panel)

        selection_layout = QVBoxLayout()
        selection_layout.addWidget(configuration)
        selection_layout.addStretch()

        layout = QHBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)
        layout.addLayout(selection_layout, 1)
        layout.addWidget(messages, 2)
        self.setLayout(layout)

    @staticmethod
    def snapshot():
        """
        Nothing to read periodically.
        """
        return None

    def show_snapshot(self, snapshot):
        """
        Nothing to show periodically.
        """
        pass

    def busy(self) -> bool:
        """
        True while the dataset configuration is running.
        """
        return self.dataset_widget.busy()
