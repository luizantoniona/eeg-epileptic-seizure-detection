from PyQt5.QtWidgets import QComboBox
from PyQt5.QtWidgets import QHBoxLayout

import Dataset.DatasetConfigure as DatasetConfigure
from Dataset.DatasetTypeEnum import dataset_enum_by_name
from GUI.Component.ActionButton import ActionButton
from GUI.Component.FieldWidget import FieldWidget
from GUI.Component.StatusBadge import StatusBadge
from GUI.Thread.DatasetConfigurationThread import DatasetConfigurationThread


class DatasetWidget(FieldWidget):
    """
    Dataset status and its configuration (download of the files with seizures), run in a background thread.
    """

    def __init__(self):
        super().__init__("Dataset")
        self.configuration_thread: DatasetConfigurationThread | None = None
        self.status_badge = StatusBadge("select a dataset", "muted")
        self.configure_button = ActionButton("Configure", "primary", tooltip="Download the files with seizures and fill the database", on_click=self.configure_dataset)
        self.configure_button.setEnabled(False)

        self.combo_box = QComboBox()
        self.combo_box.currentIndexChanged.connect(self.on_selected)
        self.combo_box.addItems(["Select dataset", "CHBMIT"])

        row = QHBoxLayout()
        row.addWidget(self.status_badge)
        row.addStretch()
        row.addWidget(self.configure_button)
        self.custom_layout.addWidget(self.combo_box)
        self.custom_layout.addLayout(row)

    def on_selected(self):
        """
        Show whether the selected dataset is configured.
        """
        dataset_name = self.combo_box.currentText()

        if self.combo_box.currentIndex() == 0:
            self.status_badge.set_status("select a dataset", "muted")
            self.configure_button.setEnabled(False)
            return

        configured = DatasetConfigure.is_configured(dataset_type=dataset_enum_by_name(dataset_name))
        self.status_badge.set_status("configured" if configured else "not configured", "success" if configured else "warning")
        self.configure_button.setEnabled(not configured)
        print(f"{'CONFIGURED' if configured else 'NOT CONFIGURED'}: {dataset_name}")

    def configure_dataset(self):
        """
        Configure the selected dataset in a background thread.
        """
        self.configuration_thread = DatasetConfigurationThread(self.combo_box.currentText())
        self.configuration_thread.finished.connect(self.on_configuration_finished)

        self.configure_button.setEnabled(False)
        self.combo_box.setEnabled(False)
        self.status_badge.set_status("configuring...", "info")
        self.configuration_thread.start()

    def on_configuration_finished(self):
        """
        Enable the selection again and show the new status.
        """
        print("CONFIGURATION FINISHED")
        self.combo_box.setEnabled(True)
        self.on_selected()

    def busy(self) -> bool:
        """
        True while the configuration is running.
        """
        return self.configuration_thread is not None and self.configuration_thread.isRunning()
