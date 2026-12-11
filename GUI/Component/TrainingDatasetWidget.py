from PyQt5.QtWidgets import QComboBox

import Engine.Utils.Commons as cm
from GUI.Component.FieldWidget import FieldWidget


class TrainingDatasetWidget(FieldWidget):
    """
    Choice of the dataset to train on (the experiments' dataset is selected by default).
    """

    def __init__(self):
        super().__init__("Dataset")
        self.combo_box = QComboBox()
        self.combo_box.addItems(cm.dataset_names())
        self.combo_box.setCurrentText(cm.datasets().name)
        self.custom_layout.addWidget(self.combo_box)

    def dataset(self) -> str:
        """
        Name of the selected dataset.
        """
        return self.combo_box.currentText()
