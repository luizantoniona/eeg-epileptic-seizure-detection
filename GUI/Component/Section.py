from PyQt5.QtWidgets import QGroupBox
from PyQt5.QtWidgets import QHBoxLayout
from PyQt5.QtWidgets import QLayout
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget


class Section(QGroupBox):
    """
    Class: Section

    Titled panel (card) that holds a group of widgets, vertically by default.
    """

    def __init__(self, title: str, horizontal: bool = False, spacing: int = 8):
        super().__init__(title)
        self.content = QHBoxLayout() if horizontal else QVBoxLayout()
        self.content.setSpacing(spacing)
        self.setLayout(self.content)

    def add(self, item: QWidget | QLayout, stretch: int = 0) -> "Section":
        if isinstance(item, QLayout):
            self.content.addLayout(item, stretch)
        else:
            self.content.addWidget(item, stretch)
        return self

    def add_stretch(self) -> "Section":
        self.content.addStretch()
        return self
