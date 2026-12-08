from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QComboBox

import Engine.Utils.Commons as cm
from GUI.Component.FieldWidget import FieldWidget


class WindowSizeWidget(FieldWidget):
    """
    Choice of the window length.
    """

    currentIndexChanged = pyqtSignal()

    def __init__(self):
        super().__init__("Window size")
        self.checked: bool = False
        self.window_size: int = 0

        self.combo_box = QComboBox()
        self.combo_box.currentIndexChanged.connect(self.on_selected)
        self.combo_box.addItems(["Select window size"] + [f"{window} s" for window in cm.windows()])
        self.custom_layout.addWidget(self.combo_box)

    def get_checked(self):
        """
        True when a window length is selected.
        """
        return self.checked

    def on_selected(self):
        """
        Store the selected window length and notify the change.
        """
        if self.combo_box.currentIndex() > 0:
            self.checked = True
            self.window_size = cm.windows()[self.combo_box.currentIndex() - 1]

        else:
            self.checked = False

        self.currentIndexChanged.emit()
