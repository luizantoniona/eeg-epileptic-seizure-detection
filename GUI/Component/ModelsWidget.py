import Utils.Commons as cm
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QCheckBox
from PyQt5.QtWidgets import QFrame
from PyQt5.QtWidgets import QHBoxLayout
from PyQt5.QtWidgets import QLabel
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget


class ModelsWidget(QWidget):
    """
    Class: ModelsWidget

    One check box per architecture (all checked by default).
    """

    currentIndexChanged = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.label = QLabel("Models:")

        self.separator = QFrame()
        self.separator.setFrameShape(QFrame.HLine)
        self.separator.setFrameShadow(QFrame.Sunken)

        self.check_boxes = {}
        boxes_layout = QHBoxLayout()
        for model in ["CNN", "RNN", "CRNN"]:
            if model in [m.name for m in cm.models()]:
                check_box = QCheckBox(model)
                check_box.setChecked(True)
                check_box.stateChanged.connect(self.currentIndexChanged.emit)
                self.check_boxes[model] = check_box
                boxes_layout.addWidget(check_box)

        self.custom_layout = QVBoxLayout()
        self.custom_layout.addWidget(self.separator)
        self.custom_layout.addWidget(self.label)
        self.custom_layout.addLayout(boxes_layout)
        self.setLayout(self.custom_layout)

    def selected(self) -> list[str]:
        return [model for model, check_box in self.check_boxes.items() if check_box.isChecked()]

    def get_checked(self) -> bool:
        return bool(self.selected())
