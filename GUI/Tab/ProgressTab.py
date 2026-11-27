from PyQt5.QtGui import QFont
from PyQt5.QtGui import QTextCursor
from PyQt5.QtWidgets import QFormLayout
from PyQt5.QtWidgets import QGroupBox
from PyQt5.QtWidgets import QHBoxLayout
from PyQt5.QtWidgets import QLabel
from PyQt5.QtWidgets import QListWidget
from PyQt5.QtWidgets import QPlainTextEdit
from PyQt5.QtWidgets import QProgressBar
from PyQt5.QtWidgets import QPushButton
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget
from GUI.Component.ConfirmDialog import ConfirmDialog
from GUI.Thread.TaskThread import TaskThread
from Queue.Process import Process
from Queue.Progress import Progress
from Queue.Queue import Queue
from Queue.QueueRunner import QueueRunner

LOG_LINES = 80


class ProgressTab(QWidget):
    """
    Class: ProgressTab

    Training in progress (same as `cli.py status`): item, model, tuning trial / LOPOCV fold, epoch, errors and the
    last lines of the log, plus training processes started outside the queue (which can be stopped from here).
    """

    def __init__(self):
        super().__init__()
        self.task: TaskThread | None = None

        self.runner_label = QLabel()
        self.item_label = QLabel()
        self.process_label = QLabel()
        self.model_label = QLabel()
        self.phase_label = QLabel()
        self.epoch_label = QLabel()
        self.log_label = QLabel()
        self.main_bar = QProgressBar()
        self.inner_bar = QProgressBar()

        form = QFormLayout()
        form.addRow("Runner:", self.runner_label)
        form.addRow("Item:", self.item_label)
        form.addRow("Process:", self.process_label)
        form.addRow("Model:", self.model_label)
        form.addRow("Phase:", self.phase_label)
        form.addRow("", self.main_bar)
        form.addRow("", self.inner_bar)
        form.addRow("Epoch:", self.epoch_label)
        form.addRow("Log:", self.log_label)
        running_box = QGroupBox("Running")
        running_box.setLayout(form)

        self.errors_label = QLabel()
        self.errors_label.setStyleSheet("color: #c0392b;")
        self.errors_label.setWordWrap(True)

        self.external_list = QListWidget()
        self.external_list.setMaximumHeight(70)
        self.external_list.itemSelectionChanged.connect(self.update_buttons)
        self.stop_external_button = QPushButton("Stop selected process")
        self.stop_external_button.clicked.connect(self.on_stop_external)
        external_layout = QHBoxLayout()
        external_layout.addWidget(self.external_list, 1)
        external_layout.addWidget(self.stop_external_button)
        self.external_box = QGroupBox("Training processes outside the queue")
        self.external_box.setLayout(external_layout)

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setFont(QFont("Monospace", 9))
        self.message_label = QLabel()

        layout = QVBoxLayout()
        layout.addWidget(running_box)
        layout.addWidget(self.errors_label)
        layout.addWidget(self.external_box)
        layout.addWidget(QLabel(f"Last lines of the log (epochs, trials, folds; up to {LOG_LINES}):"))
        layout.addWidget(self.log_view, 1)
        layout.addWidget(self.message_label)
        self.setLayout(layout)
        self.refresh()

    @staticmethod
    def set_bar(bar: QProgressBar, value, total, text: str):
        bar.setVisible(True)
        bar.setMaximum(total or 1)
        bar.setValue(min(value or 0, total or 1))
        bar.setFormat(text)

    def clear_running(self):
        for label in (self.item_label, self.process_label, self.model_label, self.phase_label, self.epoch_label, self.log_label):
            label.setText("-")
        self.main_bar.setVisible(False)
        self.inner_bar.setVisible(False)
        self.errors_label.setVisible(False)

    def refresh(self):
        QueueRunner.recover()
        runner = QueueRunner.info()
        self.runner_label.setText(f"active (pid {runner['pid']}, since {runner['started']})" if runner else "stopped")

        item = Queue.running()
        if item is None:
            self.clear_running()
            self.item_label.setText("no queue item running")
            self.log_view.setPlainText("")
        else:
            self.show_item(item)
        self.show_external(item.pid if item else None)
        self.update_buttons()

    def show_item(self, item):
        alive = Process.is_same(item.pid, item.process_start, item.host)
        self.item_label.setText(f"{item.id} · {item.domain} · {item.window} s · models: {' '.join(item.models)}")
        self.process_label.setText(f"pid {item.pid} on {item.host}, running for {Process.elapsed_text(item.process_start) if alive else '?'}")
        self.log_label.setText(item.log or "-")

        progress = Progress.read(item.log, item.domain, item.window, item.models) if item.log else {"phase": "starting", "model": None, "errors": []}
        self.model_label.setText(f"{progress['model']} ({progress['position']})" if progress["model"] else "-")
        if progress["phase"] == "tuning":
            best = f"{progress['best_val_loss']:.4f}" if progress["best_val_loss"] is not None else "-"
            self.phase_label.setText(f"tuning — best val_loss so far: {best}")
            # bars count completed trials / inner folds; the text shows the one in progress
            self.set_bar(self.main_bar, (progress["trial"] or 1) - 1, progress["trials_total"], f"trial {progress['trial'] or '?'}/{progress['trials_total'] or '?'}")
            self.set_bar(self.inner_bar, progress["inner_fold"] - 1, progress["inner_folds_total"], f"inner fold {progress['inner_fold']}/{progress['inner_folds_total']}")
        elif progress["phase"] == "folds":
            self.phase_label.setText(f"LOPOCV folds — current test patient: {progress['current_fold']}")
            self.set_bar(self.main_bar, progress["folds_done"], progress["folds_total"], f"{progress['folds_done']}/{progress['folds_total']} folds done")
            self.inner_bar.setVisible(False)
        else:
            self.phase_label.setText(progress["phase"])
            self.main_bar.setVisible(False)
            self.inner_bar.setVisible(False)

        if progress.get("epoch"):
            loss = f"{progress['last_val_loss']:.4f}" if progress["last_val_loss"] is not None else "-"
            self.epoch_label.setText(f"{progress['epoch']} (last val_loss: {loss})")
        else:
            self.epoch_label.setText("-")

        self.errors_label.setVisible(bool(progress["errors"]))
        self.errors_label.setText("Errors in the log:\n" + "\n".join(progress["errors"]))

        # keep following the end of the log unless the user scrolled up
        scrollbar = self.log_view.verticalScrollBar()
        follow = self.log_view.toPlainText() == "" or scrollbar.value() >= scrollbar.maximum() - 2
        self.log_view.setPlainText("\n".join(Progress.key_lines(item.log, LOG_LINES)) if item.log else "")
        if follow:
            self.log_view.moveCursor(QTextCursor.End)
            scrollbar.setValue(scrollbar.maximum())

    def show_external(self, queue_pid: int | None):
        selected = self.selected_external()
        external = [pid for pid in Process.training_processes() if pid != queue_pid]
        self.external_box.setVisible(bool(external))
        self.external_list.blockSignals(True)
        self.external_list.clear()
        for pid in external:
            self.external_list.addItem(f"{pid}  {Process.cmdline(pid)}")
            if pid == selected:
                self.external_list.setCurrentRow(self.external_list.count() - 1)
        self.external_list.blockSignals(False)

    def selected_external(self) -> int | None:
        item = self.external_list.currentItem()
        return int(item.text().split()[0]) if item else None

    def update_buttons(self):
        busy = self.task is not None and self.task.isRunning()
        self.stop_external_button.setEnabled(not busy and self.selected_external() is not None)

    def on_stop_external(self):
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
        self.message_label.setText(message)
        self.refresh()

    def busy(self) -> bool:
        return self.task is not None and self.task.isRunning()
