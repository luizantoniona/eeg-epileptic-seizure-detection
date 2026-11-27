from PyQt5.QtWidgets import QLabel
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget
from GUI.Style.Theme import Theme


class FieldWidget(QWidget):
    """
    Class: FieldWidget

    Base of the input fields: a caption above the field's widgets (added to custom_layout by the subclass).
    """

    def __init__(self, caption: str):
        super().__init__()
        self.label = QLabel(caption)
        Theme.set_property(self.label, "role", "caption")

        self.custom_layout = QVBoxLayout()
        self.custom_layout.setContentsMargins(0, 4, 0, 4)
        self.custom_layout.setSpacing(4)
        self.custom_layout.addWidget(self.label)
        self.setLayout(self.custom_layout)
