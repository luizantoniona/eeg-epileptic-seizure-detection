import Database.DatabaseConfiguration as DatabaseConfiguration
from PyQt5.QtWidgets import QHBoxLayout
from GUI.Component.ActionButton import ActionButton
from GUI.Component.FieldWidget import FieldWidget
from GUI.Component.StatusBadge import StatusBadge


class DatabaseWidget(FieldWidget):
    """
    Class: DatabaseWidget

    Database status and its creation.
    """

    def __init__(self):
        super().__init__("Database")
        self.status_badge = StatusBadge()
        self.configure_button = ActionButton("Configure", "primary", on_click=self.on_clicked)

        row = QHBoxLayout()
        row.addWidget(self.status_badge)
        row.addStretch()
        row.addWidget(self.configure_button)
        self.custom_layout.addLayout(row)

        self.check_is_configured()

    def on_clicked(self):
        DatabaseConfiguration.configure()
        self.check_is_configured()

    def check_is_configured(self):
        configured = DatabaseConfiguration.is_configured()
        self.configure_button.setEnabled(not configured)
        self.status_badge.set_status("configured" if configured else "not configured", "success" if configured else "warning")
