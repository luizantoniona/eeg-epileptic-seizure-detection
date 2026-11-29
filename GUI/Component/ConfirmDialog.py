from PyQt5.QtWidgets import QMessageBox
from PyQt5.QtWidgets import QWidget


class ConfirmDialog:
    """
    Yes/No question before an action that interrupts or removes something (default answer: No), and warnings.
    The dialog is centered on the application window (the window manager may otherwise place it on a corner or on
    another screen).
    """

    @staticmethod
    def ask(parent: QWidget, title: str, text: str) -> bool:
        """
        True if the user answers Yes.
        """
        box = QMessageBox(QMessageBox.Question, title, text, QMessageBox.Yes | QMessageBox.No, parent)
        box.setDefaultButton(QMessageBox.No)

        return ConfirmDialog.show_centered(box, parent) == QMessageBox.Yes

    @staticmethod
    def warn(parent: QWidget, title: str, text: str):
        """
        Warning with an OK button.
        """
        ConfirmDialog.show_centered(QMessageBox(QMessageBox.Warning, title, text, QMessageBox.Ok, parent), parent)

    @staticmethod
    def show_centered(box: QMessageBox, parent: QWidget) -> int:
        """
        Show the box centered on the parent's window and return the button pressed.
        """
        box.adjustSize()
        center = parent.window().frameGeometry().center()
        box.move(center.x() - box.width() // 2, center.y() - box.height() // 2)

        return box.exec_()
