from PyQt5.QtGui import QTextCursor
from PyQt5.QtWidgets import QFormLayout
from PyQt5.QtWidgets import QHBoxLayout
from PyQt5.QtWidgets import QLabel
from PyQt5.QtWidgets import QListWidget
from PyQt5.QtWidgets import QPlainTextEdit
from PyQt5.QtWidgets import QProgressBar
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget

from GUI.Component.ActionButton import ActionButton
from GUI.Component.ConfirmDialog import ConfirmDialog
from GUI.Component.Section import Section
from GUI.Component.StatusBadge import StatusBadge
from GUI.Style.Theme import Theme
from GUI.Thread.TaskThread import TaskThread
from Engine.Queue.Process import Process
from Engine.Queue.Progress import Progress
from Engine.Queue.Queue import Queue
from Engine.Queue.QueueRunner import QueueRunner

LOG_LINES = 100


class ProgressTab(QWidget):
    """
    Training in progress (same as `cli.py status`): item, model, tuning trial / test fold, epoch, errors and the
    last lines of the log, plus training processes started outside the queue (which can be stopped from here).
    The progress bars count completed trials / folds / epochs; their text shows the one in progress.
    """

    def __init__(self):
        super().__init__()
        self.task: TaskThread | None = None

        self.runner_badge = StatusBadge()
        self.runner_label = QLabel()
        Theme.set_property(self.runner_label, "role", "muted")
        self.phase_badge = StatusBadge()
        self.item_label = QLabel()
        Theme.set_property(self.item_label, "role", "title")
        self.process_label = QLabel()
        self.model_label = QLabel()
        self.phase_label = QLabel()
        self.epoch_label = QLabel()
        self.log_label = QLabel()
        self.main_bar = QProgressBar()
        self.inner_bar = QProgressBar()
        self.epoch_bar = QProgressBar()
        Theme.set_property(self.epoch_bar, "role", "thin")

        header = QHBoxLayout()
        header.addWidget(self.item_label, 1)
        header.addWidget(self.phase_badge)

        runner_row = QHBoxLayout()
        runner_row.setSpacing(10)
        runner_row.addWidget(self.runner_badge)
        runner_row.addWidget(self.runner_label, 1)

        form = QFormLayout()
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(6)
        form.addRow(ProgressTab.caption("Runner"), runner_row)
        form.addRow(ProgressTab.caption("Process"), self.process_label)
        form.addRow(ProgressTab.caption("Model"), self.model_label)
        form.addRow(ProgressTab.caption("Phase"), self.phase_label)
        form.addRow("", self.main_bar)
        form.addRow("", self.inner_bar)
        form.addRow(ProgressTab.caption("Epoch"), self.epoch_label)
        form.addRow("", self.epoch_bar)
        form.addRow(ProgressTab.caption("Log"), self.log_label)
        running_box = Section("Running").add(header).add(form)

        self.errors_label = QLabel()
        Theme.set_property(self.errors_label, "role", "error")
        self.errors_label.setWordWrap(True)

        self.external_list = QListWidget()
        self.external_list.setMaximumHeight(70)
        self.external_list.itemSelectionChanged.connect(self.update_buttons)
        self.stop_external_button = ActionButton("Stop selected process", "danger", on_click=self.on_stop_external)
        self.external_box = Section("Training processes outside the queue", horizontal=True).add(self.external_list, 1).add(self.stop_external_button)

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setFont(Theme.mono_font())
        log_box = Section(f"Last lines of the log (epochs, trials, folds; up to {LOG_LINES})").add(self.log_view)
        self.message_label = QLabel()
        Theme.set_property(self.message_label, "role", "muted")

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)
        layout.addWidget(running_box)
        layout.addWidget(self.errors_label)
        layout.addWidget(self.external_box)
        layout.addWidget(log_box, 1)
        layout.addWidget(self.message_label)
        self.setLayout(layout)

        self.show_snapshot({"runner": None, "item": None, "external": []})

    @staticmethod
    def caption(text: str) -> QLabel:
        """
        Caption label of the form.
        """
        label = QLabel(text)
        Theme.set_property(label, "role", "caption")

        return label

    @staticmethod
    def set_bar(bar: QProgressBar, value, total, text: str):
        """
        Show a progress bar with value out of total and a text.
        """
        bar.setVisible(True)
        bar.setMaximum(total or 1)
        bar.setValue(min(value or 0, total or 1))
        bar.setFormat(text)

    def clear_running(self):
        """
        Empty the fields of the running item.
        """
        for label in (self.process_label, self.model_label, self.phase_label, self.epoch_label, self.log_label):
            label.setText("-")

        for bar in (self.main_bar, self.inner_bar, self.epoch_bar):
            bar.setVisible(False)

        self.errors_label.setVisible(False)

    @staticmethod
    def snapshot() -> dict:
        """
        Runner, running item (with its progress and log lines) and training processes outside the queue.
        """
        QueueRunner.recover()
        item = Queue.running()
        snapshot = {"runner": QueueRunner.info(), "item": item}

        if item is not None:
            alive = Process.is_same(item.pid, item.process_start, item.host)
            snapshot["elapsed"] = Process.elapsed_text(item.process_start) if alive else "?"
            snapshot["progress"] = Progress.read(item.log, item.domain, item.window, item.models, item.dataset) if item.log else {"phase": "starting", "model": None, "errors": []}
            snapshot["log_lines"] = Progress.key_lines(item.log, LOG_LINES) if item.log else []

        snapshot["external"] = [(pid, Process.cmdline(pid)) for pid in Process.training_processes() if item is None or pid != item.pid]

        return snapshot

    def refresh(self):
        """
        Read and show the state now (in the GUI thread).
        """
        self.show_snapshot(ProgressTab.snapshot())

    def show_snapshot(self, snapshot: dict):
        """
        Show a snapshot read by snapshot().
        """
        runner = snapshot["runner"]
        self.runner_badge.set_status("active" if runner else "stopped", "success" if runner else "muted")
        self.runner_label.setText(f"pid {runner['pid']}, since {runner['started']}" if runner else "")

        if snapshot["item"] is None:
            self.clear_running()
            self.item_label.setText("No queue item running")
            self.phase_badge.set_status("idle", "muted")
            self.log_view.setPlainText("")
        else:
            self.show_item(snapshot)

        self.show_external(snapshot["external"])
        self.update_buttons()

    def show_item(self, snapshot: dict):
        """
        Progress of the running item: phase, trial or fold, epoch, errors and log. The log keeps following its end
        unless the user scrolled up.
        """
        item, progress = snapshot["item"], snapshot["progress"]
        self.item_label.setText(f"#{item.id}  {item.dataset} · {item.domain} · {item.window} s · {' '.join(item.models)}")
        self.process_label.setText(f"pid {item.pid} on {item.host}, running for {snapshot['elapsed']}")
        self.log_label.setText(item.log or "-")
        self.model_label.setText(f"{progress['model']} ({progress['position']})" if progress["model"] else "-")

        if progress["phase"] == "tuning":
            self.phase_badge.set_status("tuning", "info")
            best = f"{progress['best_val_loss']:.4f}" if progress["best_val_loss"] is not None else "-"
            self.phase_label.setText(f"tuning — best val_loss so far: {best}")
            self.set_bar(self.main_bar, (progress["trial"] or 1) - 1, progress["trials_total"], f"trial {progress['trial'] or '?'}/{progress['trials_total'] or '?'}")
            self.set_bar(self.inner_bar, progress["inner_fold"] - 1, progress["inner_folds_total"], f"inner fold {progress['inner_fold']}/{progress['inner_folds_total']}")

        elif progress["phase"] == "folds":
            self.phase_badge.set_status("folds", "info")
            self.phase_label.setText(f"folds — current test patient: {progress['current_fold']}")
            self.set_bar(self.main_bar, progress["folds_done"], progress["folds_total"], f"{progress['folds_done']}/{progress['folds_total']} folds done")
            self.inner_bar.setVisible(False)

        else:
            self.phase_badge.set_status(progress["phase"], "muted")
            self.phase_label.setText(progress["phase"])
            self.main_bar.setVisible(False)
            self.inner_bar.setVisible(False)

        if progress.get("epoch"):
            loss = f"{progress['last_val_loss']:.4f}" if progress["last_val_loss"] is not None else "-"
            self.epoch_label.setText(f"last val_loss: {loss}")
            epoch, epochs = (int(value) for value in progress["epoch"].split("/"))
            self.set_bar(self.epoch_bar, epoch - 1, epochs, f"epoch {epoch}/{epochs}")
        else:
            self.epoch_label.setText("-")
            self.epoch_bar.setVisible(False)

        self.errors_label.setVisible(bool(progress["errors"]))
        self.errors_label.setText("Errors in the log:\n" + "\n".join(progress["errors"]))
        if progress["errors"]:
            self.phase_badge.set_status("errors in the log", "danger")

        scrollbar = self.log_view.verticalScrollBar()
        follow = self.log_view.toPlainText() == "" or scrollbar.value() >= scrollbar.maximum() - 2
        text = "\n".join(snapshot["log_lines"])

        if text != self.log_view.toPlainText():
            self.log_view.setPlainText(text)

            if follow:
                self.log_view.moveCursor(QTextCursor.End)
                scrollbar.setValue(scrollbar.maximum())

    def show_external(self, external: list[tuple[int, str]]):
        """
        List the training processes outside the queue, keeping the selection.
        """
        selected = self.selected_external()
        self.external_box.setVisible(bool(external))

        self.external_list.blockSignals(True)
        self.external_list.clear()

        for pid, cmdline in external:
            self.external_list.addItem(f"{pid}  {cmdline}")
            if pid == selected:
                self.external_list.setCurrentRow(self.external_list.count() - 1)

        self.external_list.blockSignals(False)

    def selected_external(self) -> int | None:
        """
        pid of the selected external process, or None.
        """
        item = self.external_list.currentItem()

        return int(item.text().split()[0]) if item else None

    def update_buttons(self):
        """
        Enable the stop button only with a selection and no action running.
        """
        busy = self.task is not None and self.task.isRunning()
        self.stop_external_button.setEnabled(not busy and self.selected_external() is not None)

    def on_stop_external(self):
        """
        Stop the selected external process (after confirmation) in a background thread.
        """
        pid = self.selected_external()
        if pid is None:
            return

        if not ConfirmDialog.ask(self, "Stop process", f"Stop training process {pid}?\n\n{Process.cmdline(pid)}"):
            return

        self.task = TaskThread(lambda: QueueRunner.stop_external(pid))
        self.task.done.connect(self.on_task_done)
        self.message_label.setText(f"stopping {pid} (up to 30 s)...")
        self.task.start()
        self.update_buttons()

    def on_task_done(self, message: str):
        """
        Show the result of the stop and refresh.
        """
        self.message_label.setText(message)
        self.refresh()
