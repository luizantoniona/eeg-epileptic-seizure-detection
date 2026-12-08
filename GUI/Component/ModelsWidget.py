from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QCheckBox
from PyQt5.QtWidgets import QHBoxLayout

import Engine.Utils.Commons as cm
from GUI.Component.FieldWidget import FieldWidget


class ModelsWidget(FieldWidget):
    """
    One check box per architecture (all checked by default).
    """

    currentIndexChanged = pyqtSignal()

    def __init__(self):
        super().__init__("Models")

        self.check_boxes = {}
        boxes_layout = QHBoxLayout()

        for model in ["CNN", "RNN", "CRNN"]:
            if model in [m.name for m in cm.models()]:
                check_box = QCheckBox(model)
                check_box.setChecked(True)
                check_box.stateChanged.connect(self.currentIndexChanged.emit)
                self.check_boxes[model] = check_box
                boxes_layout.addWidget(check_box)

        boxes_layout.addStretch()
        self.custom_layout.addLayout(boxes_layout)

    def selected(self) -> list[str]:
        """
        Names of the checked architectures.
        """
        return [model for model, check_box in self.check_boxes.items() if check_box.isChecked()]

    def get_checked(self) -> bool:
        """
        True when at least one architecture is checked.
        """
        return bool(self.selected())
