from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QComboBox

import Engine.Utils.Commons as cm
from GUI.Component.FieldWidget import FieldWidget


class DomainWidget(FieldWidget):
    """
    Choice of the representation (signal type).
    """

    currentIndexChanged = pyqtSignal()

    def __init__(self):
        super().__init__("Representation")
        self.checked: bool = False
        self.domain: str = ""

        self.combo_box = QComboBox()
        self.combo_box.currentIndexChanged.connect(self.on_selected)
        self.combo_box.addItems(["Select representation"] + [signal.name for signal in cm.signals()])
        self.custom_layout.addWidget(self.combo_box)

    def get_checked(self):
        """
        True when a representation is selected.
        """
        return self.checked

    def on_selected(self):
        """
        Store the selected representation and notify the change.
        """
        if self.combo_box.currentIndex() > 0:
            self.checked = True
            self.domain = self.combo_box.currentText()

        else:
            self.checked = False

        self.currentIndexChanged.emit()
