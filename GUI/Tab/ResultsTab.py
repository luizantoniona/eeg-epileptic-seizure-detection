import os

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QCheckBox
from PyQt5.QtWidgets import QHBoxLayout
from PyQt5.QtWidgets import QLabel
from PyQt5.QtWidgets import QSplitter
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget

import Engine.Utils.Commons as cm
import Engine.Utils.Paths as Paths
from GUI.Component.ActionButton import ActionButton
from GUI.Component.DataTable import DataTable
from GUI.Component.MetricCard import MetricCard
from GUI.Component.Section import Section
from GUI.Component.TuningPanel import TuningPanel
from GUI.Style.Theme import Theme
from GUI.Thread.TaskThread import TaskThread
from Engine.Report.ResultsSummary import ResultsSummary

DATABASE = Paths.DATABASE

CONFIGURATION_COLUMNS = ["Dataset", "Window", "Representation", "Model", "Folds", "Accuracy (%)", "Precision (%)", "Sensitivity (%)", "Specificity (%)", "F1 (%)", "AUC", "Tuning", "Fold (mean)", "Total", "Machine", "Environment"]
PATIENT_COLUMNS = ["Patient", "Segments", "TP", "TN", "FP", "FN", "Accuracy (%)", "Precision (%)", "Sensitivity (%)", "Specificity (%)", "F1 (%)", "AUC", "Epochs", "Training", "GPU peak (MB)", "Machine", "Environment"]

# Metric columns colored by value (metric names as in ResultsSummary), per table.
CONFIGURATION_METRICS = {5: "accuracy", 6: "precision", 7: "sensitivity", 8: "specificity", 9: "f1_score", 10: "auc"}
PATIENT_METRICS = {6: "accuracy", 7: "precision", 8: "sensitivity", 9: "specificity", 10: "f1_score", 11: "auc"}

# Color bands (lower limits of the middle and top bands): below -> danger, middle -> warning, top -> info (blue).
PERCENT_BANDS = (60.0, 80.0)
AUC_BANDS = (0.60, 0.80)
COLOR_SETTING = "color_metrics"


def metric_role(metric: str, value) -> str | None:
    """
    Theme role of a metric value (percentages or AUC), or None when there is no value.
    """
    if value is None:
        return None

    middle, top = AUC_BANDS if metric == "auc" else PERCENT_BANDS

    return "info" if value >= top else "warning" if value >= middle else "danger"


def mean_std(value, digits: int = 2) -> str:
    """
    "mean ± std" of a (mean, std) pair, or "-".
    """
    return "-" if value is None else f"{value[0]:.{digits}f} ± {value[1]:.{digits}f}"


def number(value, digits: int = 2) -> str:
    """
    Formatted number, or "-".
    """
    return "-" if value is None else f"{value:.{digits}f}"


def duration(seconds) -> str:
    """
    Duration in s, min or h, or "-".
    """
    if seconds is None:
        return "-"

    minutes = seconds / 60

    return f"{seconds:.0f} s" if minutes < 1 else f"{minutes:.0f} min" if minutes < 60 else f"{minutes / 60:.1f} h"


def label_of(summary: dict) -> str:
    """
    Short name of a configuration: dataset trained on, model, representation and window.
    """
    return f"{summary['dataset']} · {summary['model']} · {summary['domain']} · {summary['window']} s"


class ResultsTab(QWidget):
    """
    Results of the finished folds: overview cards, one row per configuration (mean ± standard deviation across test
    patients, tuning and training times), and the metrics of each test patient and the selected hyperparameters of the
    selected configuration. "Collect" rebuilds the metrics table from the saved predictions (same as `cli.py collect`)
    and "Report" writes the results as CSV files (same as `cli.py report`).
    The tables are reloaded only when the database changes, so the selection and scroll are kept. Incomplete
    configurations are shown in gray; mean ± std cells take the color of the mean.
    """

    def __init__(self):
        super().__init__()
        self.task: TaskThread | None = None
        self.loaded_mtime: float | None = -1.0
        self.all_summaries: list[dict] = []
        self.summaries: list[dict] = []
        self.total_configurations = len(cm.signals()) * len(cm.windows()) * len(cm.models())

        self.done_card = MetricCard("Complete configurations")
        self.accuracy_card = MetricCard("Best accuracy")
        self.auc_card = MetricCard("Best AUC")
        self.time_card = MetricCard("Compute time")

        cards = QHBoxLayout()
        cards.setSpacing(12)
        for card in (self.done_card, self.accuracy_card, self.auc_card, self.time_card):
            cards.addWidget(card, 1)

        self.collect_button = ActionButton("Collect", "primary", tooltip="Rebuild the per-patient metrics table from data/Predictions (cli.py collect)", on_click=self.on_collect)
        self.report_button = ActionButton("Report", tooltip="Write the results as CSV files in data/Report (cli.py report)", on_click=self.on_report)
        self.reload_button = ActionButton("Reload", on_click=self.load)
        self.complete_only = QCheckBox("Only complete configurations")
        self.complete_only.stateChanged.connect(self.fill)
        self.color_metrics = QCheckBox("Color metrics")
        self.color_metrics.setToolTip(f"Blue / amber / red: % ≥ {PERCENT_BANDS[1]:.0f} / ≥ {PERCENT_BANDS[0]:.0f} / below; AUC ≥ {AUC_BANDS[1]:.2f} / ≥ {AUC_BANDS[0]:.2f} / below")
        self.color_metrics.setChecked(Theme.settings().value(COLOR_SETTING, True, type=bool))
        self.color_metrics.stateChanged.connect(self.on_color_metrics)
        self.message_label = QLabel()
        Theme.set_property(self.message_label, "role", "muted")

        toolbar = QHBoxLayout()
        toolbar.addWidget(self.message_label, 1)
        toolbar.addWidget(self.color_metrics)
        toolbar.addWidget(self.complete_only)
        toolbar.addWidget(self.reload_button)
        toolbar.addWidget(self.report_button)
        toolbar.addWidget(self.collect_button)

        self.configuration_table = DataTable(CONFIGURATION_COLUMNS, left_columns=(0, 2, 3, 14, 15))
        self.configuration_table.itemSelectionChanged.connect(self.on_selection)
        configurations_box = Section("Configurations (mean ± standard deviation across test patients)").add(toolbar).add(self.configuration_table, 1)

        self.patient_table = DataTable(PATIENT_COLUMNS, left_columns=(0, 15, 16), selectable=False)
        self.patients_box = Section("Test patients").add(self.patient_table)

        self.tuning_panel = TuningPanel()
        tuning_box = Section("Tuning").add(self.tuning_panel)

        details = QSplitter(Qt.Horizontal)
        details.addWidget(self.patients_box)
        details.addWidget(tuning_box)
        details.setStretchFactor(0, 3)
        details.setStretchFactor(1, 1)
        tuning_box.setMinimumWidth(340)
        self.configuration_table.setMinimumHeight(170)

        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(configurations_box)
        splitter.addWidget(details)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)
        layout.addLayout(cards)
        layout.addWidget(splitter, 1)
        self.setLayout(layout)

    def snapshot(self, force: bool = False) -> dict | None:
        """
        Summaries of every configuration, or None when the database did not change since the last ones shown
        (loaded_mtime starts at -1: nothing loaded yet; None means there is no database).
        """
        mtime = os.path.getmtime(DATABASE) if os.path.exists(DATABASE) else None

        if not force and mtime == self.loaded_mtime:
            return None

        return {"mtime": mtime, "summaries": ResultsSummary.configurations() if mtime is not None else []}

    def show_snapshot(self, snapshot: dict | None):
        """
        Show new summaries (None: nothing changed).
        """
        if snapshot is None:
            return

        self.loaded_mtime = snapshot["mtime"]
        self.all_summaries = snapshot["summaries"]
        self.fill()

    def load(self):
        """
        Read and show the summaries now, even if the database did not change.
        """
        self.show_snapshot(self.snapshot(force=True))

    def fill(self):
        """
        Fill the overview and the configuration table.
        """
        all_summaries = self.all_summaries
        self.summaries = [summary for summary in all_summaries if summary["complete"]] if self.complete_only.isChecked() else all_summaries
        self.show_overview(all_summaries)

        rows, keys, muted = [], [], []

        for summary in self.summaries:
            folds = f"{summary['folds']}/{summary['expected_folds']}" if summary["expected_folds"] else str(summary["folds"])
            rows.append(
                [
                    summary["dataset"],
                    f"{summary['window']} s",
                    summary["domain"],
                    summary["model"],
                    folds,
                    mean_std(summary["accuracy"]),
                    mean_std(summary["precision"]),
                    mean_std(summary["sensitivity"]),
                    mean_std(summary["specificity"]),
                    mean_std(summary["f1_score"]),
                    mean_std(summary["auc"], 3),
                    duration(summary["tuning_seconds"]),
                    duration(summary["fold_seconds"]),
                    duration(summary["total_seconds"]),
                    summary["hosts"],
                    summary["environments"],
                ]
            )
            keys.append((summary["dataset"], summary["domain"], summary["model"], summary["window"]))
            muted.append(not summary["complete"])

        colors = [self.metric_colors(CONFIGURATION_METRICS, {metric: summary[metric][0] if summary[metric] else None for metric in CONFIGURATION_METRICS.values()}) for summary in self.summaries]
        self.configuration_table.set_rows(rows, keys=keys, colors=colors, muted=muted)

        incomplete = sum(muted)
        self.message_label.setText(f"{len(self.summaries)} configurations with results" + (f" ({incomplete} incomplete, in gray)" if incomplete else ""))
        self.on_selection()

    def show_overview(self, summaries: list[dict]):
        """
        Cards: complete configurations (60 per dataset with results), best accuracy, best AUC and total compute time.
        """
        complete = [summary for summary in summaries if summary["complete"]]
        datasets = {summary["dataset"] for summary in summaries} or {cm.datasets().name}
        self.done_card.set_value(f"{len(complete)} / {self.total_configurations * len(datasets)}",f"{len(summaries) - len(complete)} in progress" if len(summaries) > len(complete) else "")

        best_accuracy = max(complete, key=lambda summary: summary["accuracy"][0], default=None)
        self.accuracy_card.set_value(f"{best_accuracy['accuracy'][0]:.2f} %" if best_accuracy else "-", label_of(best_accuracy) if best_accuracy else "")

        with_auc = [summary for summary in complete if summary["auc"]]
        best_auc = max(with_auc, key=lambda summary: summary["auc"][0], default=None)
        self.auc_card.set_value(f"{best_auc['auc'][0]:.3f}" if best_auc else "-", label_of(best_auc) if best_auc else "")

        total = sum(summary["total_seconds"] or 0 for summary in summaries)
        self.time_card.set_value(duration(total) if total else "-", "tuning + folds, all configurations")

    def selected_summary(self) -> dict | None:
        """
        Summary of the selected configuration, or None.
        """
        key = self.configuration_table.selected_key()

        return next((summary for summary in self.summaries if (summary["dataset"], summary["domain"], summary["model"], summary["window"]) == key), None)

    def on_selection(self):
        """
        Show the test patients and the tuning of the selected configuration.
        """
        summary = self.selected_summary()

        if summary is None:
            self.patients_box.setTitle("Test patients (select a configuration)")
            self.patient_table.set_rows([])
            self.tuning_panel.set_tuning(None)
            return

        key = (summary["dataset"], summary["domain"], summary["model"], summary["window"])
        patients = ResultsSummary.patients(*key)
        self.patients_box.setTitle(f"Test patients: {label_of(summary)} ({len(patients)} folds)")

        rows, colors = [], []

        for patient in patients:
            rows.append(
                [
                    patient["patient"],
                    patient["segments"],
                    patient["true_positives"],
                    patient["true_negatives"],
                    patient["false_positives"],
                    patient["false_negatives"],
                    number(patient["accuracy"]),
                    number(patient["precision"]),
                    number(patient["sensitivity"]),
                    number(patient["specificity"]),
                    number(patient["f1_score"]),
                    number(patient["auc"], 3),
                    "-" if patient["epochs"] is None else patient["epochs"],
                    duration(patient["training_seconds"]),
                    "-" if patient["gpu_peak_memory_mb"] is None else patient["gpu_peak_memory_mb"],
                    patient["host"] or "-",
                    patient["environment"] or "",
                ]
            )
            colors.append(self.metric_colors(PATIENT_METRICS, patient))

        self.patient_table.set_rows(rows, colors=colors)

        tuning = ResultsSummary.tuning(*key)
        self.tuning_panel.set_tuning(tuning, duration(tuning.get("tuning_seconds")) if tuning else "-")

    def metric_colors(self, columns: dict, values: dict) -> dict:
        """
        Column -> theme role of each metric value (empty when "Color metrics" is off).
        """
        if not self.color_metrics.isChecked():
            return {}

        roles = {column: metric_role(metric, values.get(metric)) for column, metric in columns.items()}

        return {column: role for column, role in roles.items() if role}

    def on_color_metrics(self):
        """
        Save the "Color metrics" choice and fill the table again.
        """
        Theme.settings().setValue(COLOR_SETTING, self.color_metrics.isChecked())
        self.fill()

    def repaint_theme(self):
        """
        Fill the tables again with the colors of the new theme.
        """
        self.configuration_table.repaint_theme()
        self.patient_table.repaint_theme()

    def on_collect(self):
        """
        Rebuild the metrics table from the saved predictions in a background thread.
        """
        from Engine.Metric.MetricsCollector import MetricsCollector

        self.task = TaskThread(lambda: f"{MetricsCollector.collect()} folds written to metrics_patient_info")
        self.task.done.connect(self.on_collect_done)
        self.collect_button.setEnabled(False)
        self.message_label.setText("collecting...")
        self.task.start()

    def on_collect_done(self, message: str):
        """
        Reload the summaries and show how many folds were written.
        """
        self.collect_button.setEnabled(True)
        self.load()
        self.message_label.setText(f"{message} | {self.message_label.text()}")

    def on_report(self):
        """
        Write the CSV report in a background thread.
        """
        from Engine.Report.Report import OUTPUT
        from Engine.Report.Report import Report

        self.task = TaskThread(lambda: f"{len(Report.run())} files written to {OUTPUT}/{cm.datasets().name}")
        self.task.done.connect(self.on_report_done)
        self.report_button.setEnabled(False)
        self.message_label.setText("writing the report...")
        self.task.start()

    def on_report_done(self, message: str):
        """
        Show where the report was written.
        """
        self.report_button.setEnabled(True)
        self.message_label.setText(message)
