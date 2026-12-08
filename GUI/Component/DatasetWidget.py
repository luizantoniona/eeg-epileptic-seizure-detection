from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QHBoxLayout

import Engine.Database.DatabaseConfiguration as DatabaseConfiguration
import Engine.Dataset.DatasetConfigure as DatasetConfigure
from Engine.Database.DatabaseSummary import DatabaseSummary
from Engine.Dataset.DatasetTypeEnum import DatasetTypeEnum
from GUI.Component.ActionButton import ActionButton
from GUI.Component.FieldWidget import FieldWidget
from GUI.Component.StatusBadge import StatusBadge
from GUI.Thread.DatasetConfigurationThread import DatasetConfigurationThread


class DatasetWidget(FieldWidget):
    """
    Status of one dataset and its configuration (download of the files with seizures), run in a background thread.
    The button is enabled only when the database exists, the dataset is not configured and no other configuration
    is running.
    """

    started = pyqtSignal()
    finished = pyqtSignal()

    def __init__(self, dataset_type: DatasetTypeEnum):
        super().__init__("Files with seizures")
        self.dataset_type = dataset_type
        self.configuration_thread: DatasetConfigurationThread | None = None
        self.locked = False

        self.status_badge = StatusBadge()
        self.configure_button = ActionButton("Configure", "primary", tooltip="Download the files with seizures and register them in the database", on_click=self.configure_dataset)

        row = QHBoxLayout()
        row.addWidget(self.status_badge)
        row.addStretch()
        row.addWidget(self.configure_button)
        self.custom_layout.addLayout(row)

        self.refresh()

    def refresh(self):
        """
        Show whether the dataset is configured and enable the button only when it can be configured.
        """
        if self.busy():
            return

        if not DatabaseConfiguration.is_configured():
            self.status_badge.set_status("database not configured", "muted")
            self.configure_button.setEnabled(False)
            return

        configured = DatasetConfigure.is_configured(dataset_type=self.dataset_type)
        seizure_files = len(DatabaseSummary().summaries_with_anomaly(dataset_name=self.dataset_type.name))

        if configured:
            self.status_badge.set_status(f"configured · {seizure_files} files", "success")
        else:
            self.status_badge.set_status("not configured", "warning")

        self.configure_button.setEnabled(not configured and not self.locked)

    def set_locked(self, locked: bool):
        """
        Disable the button while another dataset is being configured.
        """
        self.locked = locked
        self.refresh()

    def configure_dataset(self):
        """
        Configure the dataset in a background thread.
        """
        self.configuration_thread = DatasetConfigurationThread(self.dataset_type.name)
        self.configuration_thread.finished.connect(self.on_configuration_finished)

        self.configure_button.setEnabled(False)
        self.status_badge.set_status("configuring...", "info")
        self.configuration_thread.start()
        self.started.emit()

    def on_configuration_finished(self):
        """
        Show the new status.
        """
        print(f"CONFIGURATION FINISHED: {self.dataset_type.name}")
        self.refresh()
        self.finished.emit()

    def busy(self) -> bool:
        """
        True while the configuration is running.
        """
        return self.configuration_thread is not None and self.configuration_thread.isRunning()
