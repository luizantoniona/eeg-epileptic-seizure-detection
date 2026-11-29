from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QAbstractItemView
from PyQt5.QtWidgets import QHeaderView
from PyQt5.QtWidgets import QTableWidget
from PyQt5.QtWidgets import QTableWidgetItem

from GUI.Style.Theme import Theme


class DataTable(QTableWidget):
    """
    Read-only table filled row by row. Each row can have a key (the selection follows the key when the table is
    filled again), colored cells (column -> theme role, e.g. "success") and be muted (gray, e.g. incomplete results).
    Columns in left_columns are left-aligned; the others are centered.
    """

    def __init__(self, columns: list[str], left_columns: tuple = (), selectable: bool = True):
        super().__init__(0, len(columns))
        self.left_columns = left_columns
        self.keys: list = []
        self.last_fill: tuple | None = None

        self.setHorizontalHeaderLabels(columns)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection if selectable else QAbstractItemView.NoSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.setWordWrap(False)

        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(28)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.horizontalHeader().setStretchLastSection(True)
        self.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)

    def set_rows(self, rows: list[list], keys: list | None = None, colors: list[dict] | None = None, muted: list[bool] | None = None):
        """
        Fill the table, keeping the selected key selected.
        """
        self.last_fill = (rows, keys, colors, muted)
        selected = self.selected_key()
        self.keys = keys if keys is not None else list(range(len(rows)))

        self.blockSignals(True)
        self.clearSelection()
        self.setRowCount(len(rows))

        for row, values in enumerate(rows):
            row_colors = colors[row] if colors else {}
            row_muted = muted[row] if muted else False

            for column, value in enumerate(values):
                cell = QTableWidgetItem("" if value is None else str(value))
                cell.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter if column in self.left_columns else Qt.AlignCenter)

                role = "muted" if row_muted else row_colors.get(column)
                if role:
                    cell.setForeground(Theme.color(role))

                self.setItem(row, column, cell)

            if selected is not None and self.keys[row] == selected:
                self.selectRow(row)

        self.blockSignals(False)

    def selected_index(self) -> int | None:
        """
        Index of the selected row, or None.
        """
        rows = self.selectionModel().selectedRows()

        return rows[0].row() if rows and rows[0].row() < len(self.keys) else None

    def selected_key(self):
        """
        Key of the selected row, or None.
        """
        index = self.selected_index()

        return None if index is None else self.keys[index]

    def repaint_theme(self):
        """
        Fill again with the last rows, so the cell colors follow a theme change.
        """
        if self.last_fill is not None:
            self.set_rows(*self.last_fill)
