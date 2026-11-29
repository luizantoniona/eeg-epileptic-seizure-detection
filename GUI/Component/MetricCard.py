from PyQt5.QtWidgets import QFrame
from PyQt5.QtWidgets import QLabel
from PyQt5.QtWidgets import QVBoxLayout

from GUI.Style.Theme import Theme


class MetricCard(QFrame):
    """
    Card with a caption, a large value and an optional detail line (e.g. "Best AUC", "0.815", "RNN · Multitaper · 1 s").
    """

    def __init__(self, caption: str):
        super().__init__()
        Theme.set_property(self, "role", "card")

        self.caption_label = QLabel(caption)
        Theme.set_property(self.caption_label, "role", "caption")
        self.value_label = QLabel("-")
        Theme.set_property(self.value_label, "role", "metric")
        self.detail_label = QLabel("")
        Theme.set_property(self.detail_label, "role", "muted")

        layout = QVBoxLayout()
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(2)
        layout.addWidget(self.caption_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.detail_label)
        self.setLayout(layout)

    def set_value(self, value: str, detail: str = ""):
        """
        Change the value and the detail line.
        """
        self.value_label.setText(value)
        self.detail_label.setText(detail)
