from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QAbstractItemView
from PyQt5.QtWidgets import QCheckBox
from PyQt5.QtWidgets import QGroupBox
from PyQt5.QtWidgets import QHBoxLayout
from PyQt5.QtWidgets import QHeaderView
from PyQt5.QtWidgets import QLabel
from PyQt5.QtWidgets import QMessageBox
from PyQt5.QtWidgets import QPlainTextEdit
from PyQt5.QtWidgets import QPushButton
from PyQt5.QtWidgets import QTableWidget
from PyQt5.QtWidgets import QTableWidgetItem
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget
from GUI.Component.ConfirmDialog import ConfirmDialog
from GUI.Component.DomainWidget import DomainWidget
from GUI.Component.ModelsWidget import ModelsWidget
from GUI.Component.WindowSizeWidget import WindowSizeWidget
from GUI.Thread.TaskThread import TaskThread
from Queue.Queue import Queue
from Queue.QueueRunner import QueueRunner

COLUMNS = ["ID", "Representation", "Window", "Models", "Status", "Added", "Started", "Finished"]


class QueueTab(QWidget):
    """
    Class: QueueTab

    Experiment queue (same as `cli.py queue`): add a configuration, remove items, start the runner, stop or skip the
    current item (with confirmation). The training runs in the runner's background process, never in the GUI.
    """

    def __init__(self):
        super().__init__()
        self.task: TaskThread | None = None

        # Add
        self.domain_widget = DomainWidget()
        self.window_widget = WindowSizeWidget()
        self.models_widget = ModelsWidget()
        self.start_after_add = QCheckBox("Start the runner after adding")
        self.start_after_add.setChecked(True)
        self.add_button = QPushButton("Add to queue")
        self.add_button.clicked.connect(self.on_add)
        for widget in (self.domain_widget, self.window_widget, self.models_widget):
            widget.currentIndexChanged.connect(self.update_buttons)

        add_layout = QVBoxLayout()
        add_layout.addWidget(self.domain_widget)
        add_layout.addWidget(self.window_widget)
        add_layout.addWidget(self.models_widget)
        add_layout.addWidget(self.start_after_add)
        add_layout.addWidget(self.add_button)
        add_layout.addStretch()
        add_box = QGroupBox("Add configuration")
        add_box.setLayout(add_layout)

        # Runner
        self.runner_label = QLabel()
        self.start_button = QPushButton("Start runner")
        self.start_button.clicked.connect(self.on_start)
        self.stop_after_button = QPushButton("Stop after current")
        self.stop_after_button.clicked.connect(self.on_stop_after_current)
        self.stop_button = QPushButton("Stop")
        self.stop_button.clicked.connect(lambda: self.on_stop("stop"))
        self.skip_button = QPushButton("Skip")
        self.skip_button.clicked.connect(lambda: self.on_stop("skip"))
        self.remove_button = QPushButton("Remove selected")
        self.remove_button.clicked.connect(self.on_remove)

        runner_layout = QHBoxLayout()
        runner_layout.addWidget(self.runner_label, 1)
        for button in (self.start_button, self.stop_after_button, self.stop_button, self.skip_button, self.remove_button):
            runner_layout.addWidget(button)

        # Items
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self.on_selection)

        self.history = QPlainTextEdit()
        self.history.setReadOnly(True)
        self.history.setMaximumHeight(140)
        self.message_label = QLabel()

        queue_layout = QVBoxLayout()
        queue_layout.addLayout(runner_layout)
        queue_layout.addWidget(self.table, 1)
        queue_layout.addWidget(QLabel("History of the selected item:"))
        queue_layout.addWidget(self.history)
        queue_layout.addWidget(self.message_label)

        layout = QHBoxLayout()
        layout.addWidget(add_box)
        layout.addLayout(queue_layout, 1)
        self.setLayout(layout)
        self.refresh()

    # ----- state -----

    def selected_id(self) -> int | None:
        rows = self.table.selectionModel().selectedRows()
        return int(self.table.item(rows[0].row(), 0).text()) if rows else None

    def refresh(self):
        QueueRunner.recover()
        items = Queue.load()
        selected = self.selected_id()

        self.table.blockSignals(True)
        self.table.setRowCount(len(items))
        for row, item in enumerate(items):
            values = [item.id, item.domain, f"{item.window} s", " ".join(item.models), item.status, item.added, item.started or "", item.finished or ""]
            for column, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setTextAlignment(Qt.AlignCenter if column in (0, 2) else Qt.AlignLeft | Qt.AlignVCenter)
                self.table.setItem(row, column, cell)
            if item.id == selected:
                self.table.selectRow(row)
        self.table.blockSignals(False)

        runner = QueueRunner.info()
        self.runner_label.setText(f"Runner: active (pid {runner['pid']}, since {runner['started']})" if runner else "Runner: stopped")
        self.update_buttons()
        self.on_selection()

    def update_buttons(self):
        busy = self.task is not None and self.task.isRunning()
        runner = QueueRunner.info() is not None
        running = Queue.running() is not None
        selected = self.selected_id()
        selected_running = selected is not None and any(i.id == selected and i.status == "running" for i in Queue.load())

        self.add_button.setEnabled(not busy and self.domain_widget.get_checked() and self.window_widget.get_checked() and self.models_widget.get_checked())
        self.start_button.setEnabled(not busy and not runner)
        self.stop_after_button.setEnabled(not busy and runner)
        self.stop_button.setEnabled(not busy and (running or runner))
        self.skip_button.setEnabled(not busy and running)
        self.remove_button.setEnabled(not busy and selected is not None and not selected_running)

    def on_selection(self):
        item_id = self.selected_id()
        if item_id is None:
            self.history.setPlainText("")
            self.update_buttons()
            return
        try:
            item = Queue.get(item_id)
            self.history.setPlainText("\n".join(item.history + ([f"log: {item.log}"] if item.log else [])))
        except ValueError:
            self.history.setPlainText("")
        self.update_buttons()

    def show_message(self, message: str):
        self.message_label.setText(message)
        self.refresh()

    # ----- actions -----

    def on_add(self):
        try:
            item = Queue.add(self.domain_widget.domain, self.window_widget.window_size, self.models_widget.selected())
        except ValueError as error:
            QMessageBox.warning(self, "Queue", str(error))
            return
        message = f"added item {item.id}: {item.label()}"
        if self.start_after_add.isChecked():
            message += f"; {QueueRunner.start_detached()}"
        self.show_message(message)

    def on_remove(self):
        item_id = self.selected_id()
        if item_id is None:
            return
        try:
            item = Queue.get(item_id)
            if ConfirmDialog.ask(self, "Remove item", f"Remove item {item.id} ({item.label()}, {item.status}) from the queue?"):
                Queue.remove(item_id)
                self.show_message(f"removed item {item_id}")
        except ValueError as error:
            QMessageBox.warning(self, "Queue", str(error))

    def on_start(self):
        self.show_message(QueueRunner.start_detached())

    def on_stop_after_current(self):
        self.show_message(QueueRunner.request_stop_after_current())

    def on_stop(self, request: str):
        what = "Stop it and the runner?" if request == "stop" else "Interrupt it and move it to the end of the queue?"
        if not ConfirmDialog.ask(self, request.capitalize(), f"{QueueRunner.describe_running()}\n\n{what}"):
            return
        self.task = TaskThread(lambda: QueueRunner.stop_current(request))
        self.task.done.connect(self.show_message)
        self.message_label.setText(f"{request}: waiting for the training process to end (up to 30 s)...")
        self.task.start()
        self.update_buttons()

    def busy(self) -> bool:
        return self.task is not None and self.task.isRunning()
