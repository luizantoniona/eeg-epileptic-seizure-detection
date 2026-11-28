import sys

from PyQt5.QtWidgets import QApplication

from GUI.MainWindow import MainWindow
from GUI.Style.Theme import Theme


def main():
    """
    Start the graphical application.
    """
    app = QApplication(sys.argv)
    Theme.load()

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
