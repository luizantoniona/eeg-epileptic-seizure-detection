from PyQt5.QtWidgets import QCheckBox
from PyQt5.QtWidgets import QHBoxLayout
from PyQt5.QtWidgets import QLabel
from PyQt5.QtWidgets import QPlainTextEdit
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget

from GUI.Component.ActionButton import ActionButton
from GUI.Component.ConfirmDialog import ConfirmDialog
from GUI.Component.DataTable import DataTable
from GUI.Component.DomainWidget import DomainWidget
from GUI.Component.ModelsWidget import ModelsWidget
from GUI.Component.Section import Section
from GUI.Component.StatusBadge import StatusBadge
from GUI.Component.TrainingDatasetWidget import TrainingDatasetWidget
from GUI.Component.WindowSizeWidget import WindowSizeWidget
from GUI.Style.Theme import Theme
from GUI.Thread.TaskThread import TaskThread
from Engine.Queue.Queue import Queue
from Engine.Queue.QueueItem import RUNNABLE
from Engine.Queue.QueueRunner import QueueRunner

COLUMNS = ["ID", "Dataset", "Representation", "Window", "Models", "Status", "Added", "Started", "Finished"]
STATUS_COLUMN = 5


class QueueTab(QWidget):
    """
    Experiment queue (same as `cli.py queue`): add a configuration (dataset, representation, window, architectures), move or remove items, start the runner, stop or skip the
    current item (with confirmation). The training runs in the runner's background process, never in the GUI.
    Items are split in two tables, to run (running first, then in queue order) and done, with one selection across both.
    """

    def __init__(self):
        super().__init__()
        self.task: TaskThread | None = None
        self.items: list = []
        self.runner: dict | None = None

        self.dataset_widget = TrainingDatasetWidget()
        self.domain_widget = DomainWidget()
        self.window_widget = WindowSizeWidget()
        self.models_widget = ModelsWidget()
        self.start_after_add = QCheckBox("Start the runner after adding")
        self.start_after_add.setChecked(True)
        self.add_button = ActionButton("Add to queue", "primary", on_click=self.on_add)

        for widget in (self.domain_widget, self.window_widget, self.models_widget):
            widget.currentIndexChanged.connect(self.update_buttons)

        add_box = Section("Add configuration")
        for widget in (self.dataset_widget, self.domain_widget, self.window_widget, self.models_widget, self.start_after_add, self.add_button):
            add_box.add(widget)
        add_box.add_stretch()
        add_box.setFixedWidth(280)

        self.runner_badge = StatusBadge()
        self.runner_label = QLabel()
        Theme.set_property(self.runner_label, "role", "muted")
        self.start_button = ActionButton("Start runner", "primary", on_click=self.on_start)
        self.stop_after_button = ActionButton("Stop after current", tooltip="Finish the current item and do not take the next one", on_click=self.on_stop_after_current)
        self.stop_button = ActionButton("Stop", "danger", tooltip="Stop the current item and the runner (the item resumes later)", on_click=lambda: self.on_stop("stop"))
        self.skip_button = ActionButton("Skip", "danger", tooltip="Interrupt the current item and move it to the end of the queue", on_click=lambda: self.on_stop("skip"))
        self.up_button = ActionButton("Move up", tooltip="Move the selected item one place up in the queue", on_click=lambda: self.on_move(-1))
        self.down_button = ActionButton("Move down", tooltip="Move the selected item one place down in the queue", on_click=lambda: self.on_move(1))
        self.remove_button = ActionButton("Remove selected", "danger", on_click=self.on_remove)

        runner_box = Section("Runner", horizontal=True)
        runner_box.add(self.runner_badge).add(self.runner_label, 1)
        for button in (self.start_button, self.stop_after_button, self.stop_button, self.skip_button):
            runner_box.add(button)

        self.table = DataTable(COLUMNS, left_columns=(1, 2, 4))
        self.done_table = DataTable(COLUMNS, left_columns=(1, 2, 4))
        for table, other in ((self.table, self.done_table), (self.done_table, self.table)):
            table.itemSelectionChanged.connect(lambda table=table, other=other: self.on_table_selection(table, other))

        self.history = QPlainTextEdit()
        self.history.setReadOnly(True)
        self.history.setMaximumHeight(130)
        self.message_label = QLabel()
        Theme.set_property(self.message_label, "role", "muted")

        items_header = QHBoxLayout()
        self.count_label = QLabel()
        Theme.set_property(self.count_label, "role", "muted")
        items_header.addWidget(self.count_label, 1)
        for button in (self.up_button, self.down_button, self.remove_button):
            items_header.addWidget(button)

        items_box = Section("Queue").add(items_header).add(self.table, 1)
        done_box = Section("Done").add(self.done_table, 1)
        history_box = Section("History of the selected item").add(self.history)

        queue_layout = QVBoxLayout()
        queue_layout.setSpacing(12)
        queue_layout.addWidget(runner_box)
        queue_layout.addWidget(items_box, 3)
        queue_layout.addWidget(done_box, 2)
        queue_layout.addWidget(history_box)
        queue_layout.addWidget(self.message_label)

        layout = QHBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)
        layout.addWidget(add_box)
        layout.addLayout(queue_layout, 1)
        self.setLayout(layout)

        self.refresh()

    def selected_id(self) -> int | None:
        """
        Id of the item selected in either table, or None.
        """
        key = self.table.selected_key()

        return key if key is not None else self.done_table.selected_key()

    def on_table_selection(self, table: DataTable, other: DataTable):
        """
        A selection in one table clears the other.
        """
        if table.selected_key() is not None:
            other.blockSignals(True)
            other.clearSelection()
            other.blockSignals(False)

        self.on_selection()

    def selected_item(self):
        """
        Selected queue item, or None.
        """
        item_id = self.selected_id()

        return next((item for item in self.items if item.id == item_id), None)

    @staticmethod
    def snapshot() -> dict:
        """
        Queue items and runner state.
        """
        QueueRunner.recover()

        return {"items": Queue.load(), "runner": QueueRunner.info()}

    def refresh(self):
        """
        Read and show the state now (in the GUI thread).
        """
        self.show_snapshot(QueueTab.snapshot())

    def show_snapshot(self, snapshot: dict):
        """
        Fill both tables, the counts and the runner state.
        """
        self.items, self.runner = snapshot["items"], snapshot["runner"]

        to_run = sorted((item for item in self.items if item.status != "done"), key=lambda item: item.status != "running")
        done = sorted((item for item in self.items if item.status == "done"), key=lambda item: item.finished or "", reverse=True)

        for table, items in ((self.table, to_run), (self.done_table, done)):
            rows = [[item.id, item.dataset, item.domain, f"{item.window} s", " ".join(item.models), item.status, item.added, item.started or "", item.finished or ""] for item in items]
            colors = [{STATUS_COLUMN: StatusBadge.kind_of(item.status)} for item in items]
            table.set_rows(rows, keys=[item.id for item in items], colors=colors)

        counts = {status: sum(item.status == status for item in self.items) for status in ("pending", "running", "done", "interrupted", "failed")}
        self.count_label.setText(" · ".join(f"{count} {status}" for status, count in counts.items() if count) or "queue is empty")

        runner = self.runner
        self.runner_badge.set_status("active" if runner else "stopped", "success" if runner else "muted")
        self.runner_label.setText(f"pid {runner['pid']}, since {runner['started']}" if runner else "start it to run the pending items")

        self.on_selection()

    def update_buttons(self):
        """
        Enable each action according to the runner, the running item, the selection and the add form.
        """
        busy = self.task is not None and self.task.isRunning()
        runner = self.runner is not None
        running = any(item.status == "running" for item in self.items)
        selected = self.selected_item()

        self.add_button.setEnabled(not busy and self.domain_widget.get_checked() and self.window_widget.get_checked() and self.models_widget.get_checked())
        self.start_button.setEnabled(not busy and not runner)
        self.stop_after_button.setEnabled(not busy and runner)
        self.stop_button.setEnabled(not busy and (running or runner))
        self.skip_button.setEnabled(not busy and running)
        self.remove_button.setEnabled(not busy and selected is not None and selected.status != "running")

        waiting = [item.id for item in self.items if item.status in RUNNABLE]
        position = waiting.index(selected.id) if selected is not None and selected.id in waiting else None
        self.up_button.setEnabled(not busy and position is not None and position > 0)
        self.down_button.setEnabled(not busy and position is not None and position < len(waiting) - 1)

    def on_selection(self):
        """
        Show the history of the selected item.
        """
        item = self.selected_item()
        self.history.setPlainText("\n".join(item.history + ([f"log: {item.log}"] if item.log else [])) if item else "")
        self.update_buttons()

    def show_message(self, message: str):
        """
        Show the result of an action and refresh.
        """
        self.message_label.setText(message)
        self.refresh()

    def repaint_theme(self):
        """
        Fill the tables again with the colors of the new theme.
        """
        self.table.repaint_theme()
        self.done_table.repaint_theme()

    def on_add(self):
        """
        Add the chosen configuration, one item per model (and start the runner, if checked).
        """
        try:
            added = Queue.add(self.domain_widget.domain, self.window_widget.window_size, self.models_widget.selected(), self.dataset_widget.dataset())
        except ValueError as error:
            ConfirmDialog.warn(self, "Queue", str(error))
            return

        message = "added " + ", ".join(f"item {item.id}: {item.label()}" for item in added)
        if self.start_after_add.isChecked():
            message += f"; {QueueRunner.start_detached()}"

        self.show_message(message)

    def on_remove(self):
        """
        Remove the selected item (after confirmation).
        """
        item_id = self.selected_id()
        if item_id is None:
            return

        try:
            item = Queue.get(item_id)
            if ConfirmDialog.ask(self, "Remove item", f"Remove item {item.id} ({item.label()}, {item.status}) from the queue?"):
                Queue.remove(item_id)
                self.show_message(f"removed item {item_id}")
        except ValueError as error:
            ConfirmDialog.warn(self, "Queue", str(error))

    def on_move(self, offset: int):
        """
        Move the selected item one place up (offset -1) or down (offset 1); the selection follows it.
        """
        item_id = self.selected_id()
        if item_id is None:
            return

        try:
            item = Queue.move(item_id, offset)
            self.show_message(f"moved item {item.id} ({item.label()}) {'up' if offset < 0 else 'down'}")
        except ValueError as error:
            ConfirmDialog.warn(self, "Queue", str(error))

    def on_start(self):
        """
        Start the runner in the background.
        """
        self.show_message(QueueRunner.start_detached())

    def on_stop_after_current(self):
        """
        Ask the runner to stop after the current item.
        """
        self.show_message(QueueRunner.request_stop_after_current())

    def on_stop(self, request: str):
        """
        Stop or skip the current item (after confirmation) in a background thread.
        """
        what = "Stop it and the runner?" if request == "stop" else "Interrupt it and move it to the end of the queue?"
        if not ConfirmDialog.ask(self, request.capitalize(), f"{QueueRunner.describe_running()}\n\n{what}"):
            return

        self.task = TaskThread(lambda: QueueRunner.stop_current(request))
        self.task.done.connect(self.show_message)
        self.message_label.setText(f"{request}: waiting for the training process to end (up to 30 s)...")
        self.task.start()
        self.update_buttons()
