import os

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QAbstractSpinBox
from PyQt5.QtWidgets import QCheckBox
from PyQt5.QtWidgets import QComboBox
from PyQt5.QtWidgets import QDoubleSpinBox
from PyQt5.QtWidgets import QHBoxLayout
from PyQt5.QtWidgets import QLabel
from PyQt5.QtWidgets import QListWidget
from PyQt5.QtWidgets import QListWidgetItem
from PyQt5.QtWidgets import QSpinBox
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget

import Engine.Utils.Commons as cm
import Engine.Utils.Paths as Paths
from Engine.Dataset.DatasetTypeEnum import DatasetTypeEnum
from Engine.Predictor.AlarmEvaluator import REVIEW_MARGIN_SECONDS
from GUI.Component.ActionButton import ActionButton
from GUI.Component.MetricCard import MetricCard
from GUI.Component.ProbabilityPlot import ProbabilityPlot
from GUI.Component.Section import Section
from GUI.Style.Theme import Theme
from GUI.Thread.TaskThread import TaskThread

MARGIN_SECONDS = 600
THRESHOLD = 0.5
PLOT_TITLE = "Seizure probability (seizures shaded, alarms in the top band)"


class PredictionsTab(QWidget):
    """
    Continuous prediction of a recording, as an online detector (same as `cli.py predict`): choose a dataset and a
    recording, one or more trained configurations (more than one = ensemble, mean probability of windows ending at
    the same second), the threshold and the smoothing rule (alarm when k of the last n windows are positive). The
    plot shows the probability over time, the annotated seizures and the alarms; the cards show the detected seizures,
    the median latency, the false alarms per hour and the time to review (alarms with their context, the part of the
    recording an expert would read). Predictions are saved in data/Continuous/ and reused, so the
    threshold and the smoothing can be changed without predicting again.
    """

    def __init__(self):
        super().__init__()
        self.task: TaskThread | None = None
        self.summaries: list = []
        self.summary = None
        self.prediction = None
        self.models_text = ""

        self.dataset_combo = QComboBox()
        self.dataset_combo.addItems([dataset.name for dataset in DatasetTypeEnum if dataset != DatasetTypeEnum.NONE])
        self.dataset_combo.currentTextChanged.connect(self.load_recordings)
        self.file_combo = QComboBox()
        self.around_seizures = QCheckBox(f"Only around the seizures (±{MARGIN_SECONDS // 60} min)")
        self.around_seizures.setToolTip("Faster: predicts only from 10 minutes before to 10 minutes after each seizure")

        self.configuration_list = QListWidget()
        self.configuration_list.setMinimumHeight(220)

        self.threshold_spin = QDoubleSpinBox()
        self.threshold_spin.setRange(0.05, 0.95)
        self.threshold_spin.setSingleStep(0.05)
        self.threshold_spin.setValue(THRESHOLD)
        self.k_spin = QSpinBox()
        self.k_spin.setRange(1, 30)
        self.n_spin = QSpinBox()
        self.n_spin.setRange(1, 30)
        # n is never below k: raising k raises n
        self.k_spin.valueChanged.connect(self.n_spin.setMinimum)
        for spin in (self.threshold_spin, self.k_spin, self.n_spin):
            spin.setButtonSymbols(QAbstractSpinBox.NoButtons)
            spin.setToolTip("Type a value, or use the arrow keys or the mouse wheel")
            spin.valueChanged.connect(self.show_alarms)

        rule = QHBoxLayout()
        rule.addWidget(self.caption("Threshold"))
        rule.addWidget(self.threshold_spin)
        rule.addWidget(self.caption("k"))
        rule.addWidget(self.k_spin)
        rule.addWidget(self.caption("of n"))
        rule.addWidget(self.n_spin)

        self.predict_button = ActionButton("Predict", "primary", tooltip="Predict the recording with the checked configurations (ensemble when more than one)", on_click=self.on_predict)
        self.message_label = QLabel()
        self.message_label.setWordWrap(True)
        Theme.set_property(self.message_label, "role", "muted")

        controls = Section("Recording")
        controls.add(self.caption("Dataset")).add(self.dataset_combo)
        controls.add(self.caption("Recording")).add(self.file_combo)
        controls.add(self.around_seizures)
        controls.add(self.caption("Configurations (check several for an ensemble)")).add(self.configuration_list, 1)
        controls.add(rule)
        controls.add(self.predict_button)
        controls.add(self.message_label)
        controls.setMinimumWidth(320)

        self.seizures_card = MetricCard("Detected seizures")
        self.latency_card = MetricCard("Median latency")
        self.alarms_card = MetricCard("False alarms per hour")
        self.review_card = MetricCard("Time to review")
        self.review_card.setToolTip(f"Time an expert would read if only the alarms were inspected, with {REVIEW_MARGIN_SECONDS} s of context before and after each alarm window")

        cards = QHBoxLayout()
        cards.setSpacing(12)
        for card in (self.seizures_card, self.latency_card, self.alarms_card, self.review_card):
            cards.addWidget(card, 1)

        self.plot = ProbabilityPlot()
        self.plot_box = Section(PLOT_TITLE).add(self.plot)
        right = QVBoxLayout()
        right.setSpacing(12)
        right.addLayout(cards)
        right.addWidget(self.plot_box, 1)

        layout = QHBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)
        layout.addWidget(controls)
        layout.addLayout(right, 1)
        self.setLayout(layout)

        self.load_configurations()
        self.load_recordings()

    @staticmethod
    def caption(text: str) -> QLabel:
        """
        Small caption above or beside a field.
        """
        label = QLabel(text)
        Theme.set_property(label, "role", "caption")

        return label

    def load_configurations(self):
        """
        List every configuration with trained models (of any dataset), unchecked.
        """
        self.configuration_list.clear()

        for dataset in cm.dataset_names():
            for model in cm.models():
                for signal in cm.signals():
                    for window in cm.windows():
                        folder = Paths.configuration_dir("Models", dataset, signal.name, model.name, window)
                        if not os.path.isdir(folder) or not any(name.endswith(".keras") for name in os.listdir(folder)):
                            continue

                        item = QListWidgetItem(f"{dataset} · {model.name} · {signal.name} · {window} s")
                        item.setToolTip(f"Models trained on {dataset}")
                        item.setData(Qt.UserRole, (signal.name, model.name, window, dataset))
                        item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                        item.setCheckState(Qt.Unchecked)
                        self.configuration_list.addItem(item)

    def load_recordings(self):
        """
        List the recordings with seizures of the selected dataset.
        """
        from Engine.Dataset.DatasetTypeEnum import dataset_enum_by_name
        from Engine.Preprocessor.Loader.Loader import Loader

        self.file_combo.clear()
        try:
            self.summaries = Loader.load_anomalous_summaries(dataset_enum_by_name(self.dataset_combo.currentText()))
        except Exception as error:
            self.summaries = []
            self.message_label.setText(f"no recordings ({error}); configure the dataset first")

        for summary in self.summaries:
            self.file_combo.addItem(f"{summary.file_name} ({summary.duration() / 3600:.1f} h, {len(summary.start_occurrence)} seizures)")

    def checked_configurations(self) -> list[tuple]:
        """
        (representation, model, window, dataset trained on) of every checked configuration.
        """
        items = [self.configuration_list.item(row) for row in range(self.configuration_list.count())]

        return [item.data(Qt.UserRole) for item in items if item.checkState() == Qt.Checked]

    def on_predict(self):
        """
        Predict the selected recording in a background thread (saved predictions are reused).
        """
        configurations = self.checked_configurations()
        if not configurations or not self.summaries:
            self.message_label.setText("check at least one configuration and choose a recording")
            return

        summary = self.summaries[self.file_combo.currentIndex()]
        margin = MARGIN_SECONDS if self.around_seizures.isChecked() else 0

        def predict() -> str:
            from Engine.IA.NeuralNetworkTypeEnum import neural_network_enum_by_name
            from Engine.Object.Signal.SignalTypeEnum import signal_enum_by_name
            from Engine.Predictor.Ensemble import Ensemble
            from Engine.Predictor.Predictor import Predictor

            members = {}
            for signal, model, window, trained_on in configurations:
                predictor = Predictor(signal_enum_by_name(signal), neural_network_enum_by_name(model), window, trained_on)
                models = [os.path.basename(path)[:-6] for path in predictor.model_paths_for(summary)]
                members[predictor.name()] = predictor.predict(summary, margin)
                predictor.release()

            self.summary = summary
            self.prediction = Ensemble.combine(members) if len(members) > 1 else next(iter(members.values()))
            trained_on = sorted({configuration[3] for configuration in configurations})
            self.models_text = (f"fold {models[0]} (test patient)" if len(models) == 1 else f"mean of {len(models)} fold models") + (f" × {len(members)} configurations" if len(members) > 1 else "") + f", trained on {' + '.join(trained_on)}"

            return f"{summary.file_name}: {len(self.prediction.ends)} windows predicted"

        self.task = TaskThread(predict)
        self.task.done.connect(self.on_predict_done)
        self.predict_button.setEnabled(False)
        self.message_label.setText(f"predicting {summary.file_name}... (minutes for a long recording; saved predictions load in seconds)")
        self.task.start()

    def on_predict_done(self, message: str):
        """
        Show the alarms of the new prediction.
        """
        self.predict_button.setEnabled(True)
        self.message_label.setText(message)
        self.show_alarms()

    def show_alarms(self):
        """
        Alarms of the current prediction with the current threshold and smoothing: plot and cards.
        """
        if self.prediction is None or (self.task is not None and self.task.isRunning()):
            return

        from Engine.Predictor.AlarmEvaluator import AlarmEvaluator

        threshold, k, n = self.threshold_spin.value(), self.k_spin.value(), self.n_spin.value()
        alarm = AlarmEvaluator.alarms(self.prediction, threshold, k, n)
        result = AlarmEvaluator.evaluate(self.summary, self.prediction, threshold, k, n)
        total = AlarmEvaluator.summarize([result])

        seizures = list(zip(self.summary.start_occurrence, self.summary.end_occurrence))
        self.plot.plot(self.prediction.ends, self.prediction.probability(), alarm, seizures, threshold)

        latencies = ", ".join(f"{latency:.0f} s" for latency in result["latencies"])
        self.seizures_card.set_value(f"{result['detected']} / {result['seizures']}", f"latencies: {latencies}" if latencies else "")
        self.latency_card.set_value("-" if total["latency_median"] is None else f"{total['latency_median']:.0f} s", "end of the first alarm window − onset")
        self.alarms_card.set_value(self.rate(total["false_alarms_per_hour"]), f"near the seizures {self.rate(total['false_alarms_per_hour_near'])} · far {self.rate(total['false_alarms_per_hour_far'])}")
        self.review_card.set_value(f"{100 * total['fraction_to_review']:.0f} %", f"{60 * total['hours_to_review']:.1f} of {60 * total['hours']:.1f} min (alarms ± {REVIEW_MARGIN_SECONDS} s)")
        self.plot_box.setTitle(f"{PLOT_TITLE}: {self.prediction.file_name}, {self.models_text}")

    @staticmethod
    def rate(value) -> str:
        """
        Rate with one decimal, or -.
        """
        return "-" if value is None else f"{value:.1f}"

    @staticmethod
    def snapshot():
        """
        Nothing to read periodically.
        """
        return None

    def show_snapshot(self, snapshot):
        """
        Nothing to show periodically.
        """
        pass

    def repaint_theme(self):
        """
        Draw the plot again with the colors of the new theme.
        """
        self.plot.repaint_theme()
