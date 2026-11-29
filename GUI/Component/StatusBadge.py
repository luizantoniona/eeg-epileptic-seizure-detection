from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QLabel

from GUI.Style.Theme import Theme

# Queue item status -> badge kind (also used for the table cells).
STATUS_KINDS = {
    "running": "info",
    "pending": "muted",
    "done": "success",
    "interrupted": "warning",
    "failed": "danger",
}


class StatusBadge(QLabel):
    """
    Small colored label for a state: kind "success", "warning", "danger", "info" or "muted".
    """

    def __init__(self, text: str = "", kind: str = "muted"):
        super().__init__()
        self.setAlignment(Qt.AlignCenter)
        self.set_status(text, kind)

    def set_status(self, text: str, kind: str):
        """
        Change the text and the kind (the style is re-applied only when the kind changes).
        """
        self.setText(text)

        if self.property("kind") != kind:
            Theme.set_property(self, "kind", kind)

    @staticmethod
    def kind_of(status: str) -> str:
        """
        Badge kind of a queue item status.
        """
        return STATUS_KINDS.get(status, "muted")
