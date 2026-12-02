from PyQt5.QtWidgets import QFormLayout
from PyQt5.QtWidgets import QLabel
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget

from GUI.Component.DataTable import DataTable
from GUI.Style.Theme import Theme

SUMMARY_FIELDS = ["Patients", "Search", "Trials", "Time", "Machine", "Environment", "GPU"]


class TuningPanel(QWidget):
    """
    Hyperparameter tuning of one configuration (best_hyperparameters.json): summary (tuning patients, search, time,
    machine), the selected hyperparameters and the segments of each tuning fold.
    """

    def __init__(self):
        super().__init__()
        self.values = {}

        form = QFormLayout()
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(2)

        for field in SUMMARY_FIELDS:
            caption = QLabel(field)
            Theme.set_property(caption, "role", "caption")
            value = QLabel("-")
            value.setWordWrap(True)
            self.values[field] = value
            form.addRow(caption, value)

        self.hyperparameter_table = DataTable(["Hyperparameter", "Value"], left_columns=(0,), selectable=False)
        self.fold_table = DataTable(["Validation patient", "Train", "Validation"], left_columns=(0,), selectable=False)

        for table in (self.hyperparameter_table, self.fold_table):
            table.verticalHeader().setDefaultSectionSize(24)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addLayout(form)
        layout.addWidget(self.hyperparameter_table, 1)
        layout.addWidget(self.fold_table)
        self.setLayout(layout)

    def set_tuning(self, tuning: dict | None, tuning_time: str = "-"):
        """
        tuning: content of best_hyperparameters.json, or None (no tuning saved / nothing selected). The fold table
        takes only the height of its rows; the hyperparameters get the rest.
        """
        tuning = tuning or {}
        machine = tuning.get("machine") or {}
        search = tuning.get("tuning_search") or {}
        trials = f"{search['trials']} ({search.get('initial_random_trials', '?')} random)" if search.get("trials") else "-"

        texts = {
            "Patients": ", ".join(tuning.get("tuning_patients", [])) or "-",
            "Search": search.get("method", "-"),
            "Trials": trials,
            "Time": tuning_time if tuning else "-",
            "Machine": machine.get("host", "-"),
            "Environment": machine.get("environment") or "",
            "GPU": machine.get("gpu", "-"),
        }

        for field, text in texts.items():
            self.values[field].setText(str(text))

        hyperparameters = tuning.get("hyperparameters") or {}
        self.hyperparameter_table.set_rows([[name, TuningPanel.format_value(value)] for name, value in hyperparameters.items()])

        folds = tuning.get("tuning_folds") or {}
        self.fold_table.set_rows([[patient, fold["train_segments"], fold["validation_segments"]] for patient, fold in folds.items()])

        rows_height = sum(self.fold_table.rowHeight(row) for row in range(self.fold_table.rowCount()))
        self.fold_table.setFixedHeight(self.fold_table.horizontalHeader().height() + rows_height + 2 * self.fold_table.frameWidth() + 2)

    @staticmethod
    def format_value(value) -> str:
        """
        Small floats (e.g. the learning rate) in scientific notation.
        """
        return f"{value:.2e}" if isinstance(value, float) and 0 < value < 0.01 else str(value)
