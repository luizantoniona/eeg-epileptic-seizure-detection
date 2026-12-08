from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QHBoxLayout

import Engine.Database.DatabaseConfiguration as DatabaseConfiguration
from GUI.Component.ActionButton import ActionButton
from GUI.Component.FieldWidget import FieldWidget
from GUI.Component.StatusBadge import StatusBadge


class DatabaseWidget(FieldWidget):
    """
    Database status and its creation (configured is emitted after it is created).
    """

    configured = pyqtSignal()

    def __init__(self):
        super().__init__("Tables (eeg_data.db)")
        self.status_badge = StatusBadge()
        self.configure_button = ActionButton("Configure", "primary", on_click=self.on_clicked)

        row = QHBoxLayout()
        row.addWidget(self.status_badge)
        row.addStretch()
        row.addWidget(self.configure_button)
        self.custom_layout.addLayout(row)

        self.check_is_configured()

    def on_clicked(self):
        """
        Create the database.
        """
        DatabaseConfiguration.configure()
        self.check_is_configured()
        self.configured.emit()

    def check_is_configured(self):
        """
        Show whether the database exists (the button is enabled only when it does not).
        """
        configured = DatabaseConfiguration.is_configured()

        self.configure_button.setEnabled(not configured)
        self.status_badge.set_status("configured" if configured else "not configured", "success" if configured else "warning")
