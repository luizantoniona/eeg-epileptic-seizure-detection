import sys

from PyQt5.QtWidgets import QHBoxLayout
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget

from Engine.Dataset.DatasetTypeEnum import DatasetTypeEnum
from GUI.Component.DatabaseWidget import DatabaseWidget
from GUI.Component.DatasetWidget import DatasetWidget
from GUI.Component.InfoPanelWidget import InfoPanelWidget
from GUI.Component.Section import Section


class DatasetTab(QWidget):
    """
    Database and dataset configuration (same as `cli.py configure`): one panel for the database and one per
    dataset, each with its status and a Configure button enabled only when there is something to configure.
    Messages of the configuration are shown in the panel.
    """

    def __init__(self):
        super().__init__()
        self.info_panel = InfoPanelWidget()
        sys.stdout = self.info_panel

        self.database_widget = DatabaseWidget()
        self.database_widget.configured.connect(self.refresh_datasets)
        self.dataset_widgets = [DatasetWidget(dataset_type) for dataset_type in DatasetTypeEnum if dataset_type != DatasetTypeEnum.NONE]

        selection_layout = QVBoxLayout()
        selection_layout.addWidget(Section("Database").add(self.database_widget))

        for widget in self.dataset_widgets:
            widget.started.connect(self.lock_datasets)
            widget.finished.connect(self.unlock_datasets)
            selection_layout.addWidget(Section(widget.dataset_type.name).add(widget))

        selection_layout.addStretch()

        layout = QHBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)
        layout.addLayout(selection_layout, 1)
        layout.addWidget(Section("Messages").add(self.info_panel), 2)
        self.setLayout(layout)

    def refresh_datasets(self):
        """
        Show the status of every dataset again (e.g. after the database is created).
        """
        for widget in self.dataset_widgets:
            widget.refresh()

    def lock_datasets(self):
        """
        Only one dataset is configured at a time.
        """
        for widget in self.dataset_widgets:
            widget.set_locked(True)

    def unlock_datasets(self):
        """
        Enable the other datasets again when a configuration ends.
        """
        for widget in self.dataset_widgets:
            widget.set_locked(False)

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
        True while a dataset configuration is running.
        """
        return any(widget.busy() for widget in self.dataset_widgets)
