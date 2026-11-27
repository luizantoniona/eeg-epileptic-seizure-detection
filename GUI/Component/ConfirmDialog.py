from PyQt5.QtWidgets import QMessageBox
from PyQt5.QtWidgets import QWidget


class ConfirmDialog:
    """
    Class: ConfirmDialog

    Yes/No question before an action that interrupts or removes something (default answer: No).
    """

    @staticmethod
    def ask(parent: QWidget, title: str, text: str) -> bool:
        answer = QMessageBox.question(parent, title, text, QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        return answer == QMessageBox.Yes
