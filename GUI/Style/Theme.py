import os
from string import Template

from PyQt5.QtCore import QSettings
from PyQt5.QtGui import QColor
from PyQt5.QtGui import QFont
from PyQt5.QtGui import QPalette
from PyQt5.QtWidgets import QApplication
from PyQt5.QtWidgets import QWidget

ICONS = os.path.dirname(os.path.abspath(__file__)).replace(os.sep, "/")

# First installed family is used (Ubuntu Sans on Ubuntu/WSL, Segoe UI on Windows, ...).
FONT_FAMILIES = ["Ubuntu Sans", "Inter", "Segoe UI", "Noto Sans", "DejaVu Sans"]
MONO_FAMILIES = ["Ubuntu Sans Mono", "JetBrains Mono", "Cascadia Mono", "Noto Sans Mono", "DejaVu Sans Mono"]
FONT_SIZE = 10

PALETTES = {
    "light": {
        "window": "#f5f6f8",
        "surface": "#ffffff",
        "alt": "#f1f3f6",
        "header": "#eef1f5",
        "border": "#d9dde3",
        "text": "#1f2328",
        "muted": "#6b7280",
        "accent": "#2563eb",
        "accent_text": "#ffffff",
        "selection": "#dbe7fd",
        "selection_text": "#1f2328",
        "success": "#15803d",
        "warning": "#b45309",
        "danger": "#b91c1c",
        "info": "#2563eb",
        "success_bg": "#dcfce7",
        "warning_bg": "#fef3c7",
        "danger_bg": "#fee2e2",
        "info_bg": "#dbeafe",
        "muted_bg": "#e5e7eb",
        "scroll": "#c7ccd4",
        "chevron": f"{ICONS}/chevron-dark.svg",
    },
    "dark": {
        "window": "#16181d",
        "surface": "#1e2127",
        "alt": "#23272e",
        "header": "#262a31",
        "border": "#343a44",
        "text": "#e6e8eb",
        "muted": "#8b93a1",
        "accent": "#4f8cff",
        "accent_text": "#ffffff",
        "selection": "#24406e",
        "selection_text": "#e6e8eb",
        "success": "#3fb950",
        "warning": "#d29922",
        "danger": "#f85149",
        "info": "#4f8cff",
        "success_bg": "#1d3a26",
        "warning_bg": "#3d3214",
        "danger_bg": "#47201f",
        "info_bg": "#1e3358",
        "muted_bg": "#2d323a",
        "scroll": "#3d4450",
        "chevron": f"{ICONS}/chevron-light.svg",
    },
}

STYLE = Template(
    """
QWidget { color: $text; background: transparent; }
#MainWindow, QDialog, QMessageBox, QMenu, QToolTip { background: $window; }
QToolTip { color: $text; border: 1px solid $border; padding: 4px; }

QTabWidget::pane { border: 1px solid $border; border-radius: 8px; background: $window; top: -1px; }
QTabBar { font-weight: 600; }
QTabBar::tab { background: transparent; color: $muted; padding: 9px 22px; margin-left: 4px; border: none; border-bottom: 3px solid transparent; border-top-left-radius: 6px; border-top-right-radius: 6px; }
QTabBar::tab:selected { color: $accent; background: $info_bg; border-bottom: 3px solid $accent; }
QTabBar::tab:hover:!selected { color: $text; background: $alt; }

QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid $muted; border-radius: 4px; background: $surface; }
QCheckBox::indicator:hover { border-color: $accent; }
QCheckBox::indicator:checked { background: $accent; border-color: $accent; image: url($check); }
QCheckBox::indicator:disabled { background: $alt; border-color: $border; }
QListWidget::indicator { width: 14px; height: 14px; border: 1px solid $muted; border-radius: 4px; background: $surface; }
QListWidget::indicator:checked { background: $accent; border-color: $accent; image: url($check); }

QGroupBox { background: $surface; border: 1px solid $border; border-radius: 8px; margin-top: 16px; padding: 14px 10px 10px 10px; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 4px; color: $muted; }

QPushButton { background: $surface; color: $accent; border: 1px solid $accent; border-radius: 6px; padding: 6px 14px; font-weight: 600; }
QPushButton:hover { background: $info_bg; }
QPushButton:pressed { background: $selection; }
QPushButton[variant="danger"] { color: $danger; border-color: $danger; }
QPushButton[variant="danger"]:hover, QPushButton[variant="danger"]:pressed { background: $danger_bg; }
QToolButton { background: transparent; border: none; border-radius: 4px; padding: 3px; }
QToolButton:hover { background: $info_bg; }
QToolButton:pressed, QToolButton:checked { background: $selection; }
QPushButton[variant="flat"] { border: none; color: $muted; padding: 4px 8px; font-weight: normal; }
QPushButton[variant="flat"]:hover { color: $text; background: transparent; }
QPushButton:disabled, QPushButton[variant="primary"]:disabled, QPushButton[variant="danger"]:disabled { color: $muted; background: $muted_bg; border: 1px solid $muted_bg; }

QComboBox { background: $surface; border: 1px solid $border; border-radius: 6px; padding: 6px 28px 6px 10px; }
QComboBox:hover, QComboBox:focus { border-color: $accent; }
QComboBox:disabled { color: $muted; background: $alt; }
QAbstractSpinBox { background: $surface; border: 1px solid $border; border-radius: 6px; padding: 5px 8px; }
QAbstractSpinBox:hover, QAbstractSpinBox:focus { border-color: $accent; }
QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: center right; width: 26px; border: none; }
QComboBox::down-arrow { image: url($chevron); width: 12px; height: 12px; }
QComboBox QAbstractItemView { background: $surface; border: 1px solid $border; padding: 4px; outline: 0; selection-background-color: $selection; selection-color: $selection_text; }
QComboBox QAbstractItemView::item { min-height: 26px; padding: 0 8px; border-radius: 4px; }

QScrollBar:vertical { background: transparent; width: 12px; margin: 2px; }
QScrollBar:horizontal { background: transparent; height: 12px; margin: 2px; }
QScrollBar::handle:vertical { background: $scroll; border-radius: 4px; min-height: 28px; margin: 0 2px; }
QScrollBar::handle:horizontal { background: $scroll; border-radius: 4px; min-width: 28px; margin: 2px 0; }
QScrollBar::handle:hover { background: $muted; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; border: none; background: none; }
QScrollBar::add-page, QScrollBar::sub-page { background: none; }
QAbstractScrollArea::corner { background: transparent; }

QTableView { background: $surface; alternate-background-color: $alt; border: 1px solid $border; border-radius: 6px; gridline-color: $border; selection-background-color: $selection; selection-color: $selection_text; }
QHeaderView::section { background: $header; color: $muted; padding: 6px 8px; border: none; border-bottom: 1px solid $border; border-right: 1px solid $border; font-weight: 600; }
QTableCornerButton::section { background: $header; border: none; }

QPlainTextEdit, QTextEdit, QListWidget { background: $surface; border: 1px solid $border; border-radius: 6px; selection-background-color: $selection; selection-color: $selection_text; }

QProgressBar { background: $alt; border: 1px solid $border; border-radius: 6px; text-align: center; min-height: 20px; }
QProgressBar::chunk { background: $accent; border-radius: 5px; }
QProgressBar[role="thin"] { min-height: 14px; max-height: 14px; border-radius: 7px; font-size: 8pt; }
QProgressBar[role="thin"]::chunk { background: $info; border-radius: 6px; }

QSplitter::handle { background: transparent; }

QLabel[role="title"] { font-size: 14pt; font-weight: 600; }
QLabel[role="caption"] { color: $muted; font-weight: 600; }
QLabel[role="muted"] { color: $muted; }
QLabel[role="error"] { color: $danger; }

QFrame[role="card"] { background: $surface; border: 1px solid $border; border-radius: 8px; }
QLabel[role="metric"] { font-size: 16pt; font-weight: 600; }

QLabel[kind] { border-radius: 10px; padding: 2px 10px; font-weight: 600; }
QLabel[kind="success"] { color: $success; background: $success_bg; }
QLabel[kind="warning"] { color: $warning; background: $warning_bg; }
QLabel[kind="danger"] { color: $danger; background: $danger_bg; }
QLabel[kind="info"] { color: $info; background: $info_bg; }
QLabel[kind="muted"] { color: $muted; background: $muted_bg; }
"""
)


class Theme:
    """
    Light and dark themes of the GUI: one palette per theme (colors by role), applied as a style sheet and as the Qt
    palette (Fusion style), so every widget follows it. Components choose colors by role (e.g. Theme.color("danger"))
    and style variants by property (e.g. variant="primary", kind="success"). The chosen theme is remembered.
    """

    current = "light"

    @staticmethod
    def settings() -> QSettings:
        """
        Persistent GUI settings (theme, metric colors).
        """
        return QSettings("eeg-epileptic-seizure-detection", "gui")

    @staticmethod
    def load():
        """
        Apply the saved theme (light by default).
        """
        name = Theme.settings().value("theme", "light")
        Theme.apply(name if name in PALETTES else "light")

    @staticmethod
    def apply(name: str):
        """
        Apply a theme to the whole application and save it.
        """
        Theme.current = name
        Theme.settings().setValue("theme", name)
        colors = PALETTES[name]

        app = QApplication.instance()
        app.setStyle("Fusion")
        app.setFont(Theme.font())
        app.setPalette(Theme.palette(colors))
        app.setStyleSheet(STYLE.substitute(colors, check=f"{ICONS}/check.svg"))

    @staticmethod
    def font(size: int = FONT_SIZE) -> QFont:
        """
        Interface font.
        """
        font = QFont()
        font.setFamilies(FONT_FAMILIES)
        font.setPointSize(size)

        return font

    @staticmethod
    def mono_font(size: int = 9) -> QFont:
        """
        Monospaced font (logs).
        """
        font = QFont()
        font.setFamilies(MONO_FAMILIES)
        font.setStyleHint(QFont.Monospace)
        font.setPointSize(size)

        return font

    @staticmethod
    def toggle() -> str:
        """
        Switch between light and dark; returns the new theme.
        """
        Theme.apply("dark" if Theme.current == "light" else "light")

        return Theme.current

    @staticmethod
    def color(role: str) -> QColor:
        """
        Color of a role in the current theme.
        """
        return QColor(PALETTES[Theme.current][role])

    @staticmethod
    def palette(colors: dict) -> QPalette:
        """
        Qt palette of a theme (disabled text in the muted color).
        """
        palette = QPalette()
        roles = {
            QPalette.Window: "window",
            QPalette.WindowText: "text",
            QPalette.Base: "surface",
            QPalette.AlternateBase: "alt",
            QPalette.Text: "text",
            QPalette.Button: "surface",
            QPalette.ButtonText: "text",
            QPalette.Highlight: "selection",
            QPalette.HighlightedText: "selection_text",
            QPalette.ToolTipBase: "window",
            QPalette.ToolTipText: "text",
            QPalette.PlaceholderText: "muted",
            QPalette.Link: "accent",
            QPalette.Mid: "border",
            QPalette.Dark: "border",
        }

        for role, name in roles.items():
            palette.setColor(role, QColor(colors[name]))

        for role in (QPalette.Text, QPalette.WindowText, QPalette.ButtonText):
            palette.setColor(QPalette.Disabled, role, QColor(colors["muted"]))

        return palette

    @staticmethod
    def set_property(widget: QWidget, name: str, value):
        """
        Change a style property (variant, kind, role) and re-apply the style sheet to the widget.
        """
        widget.setProperty(name, value)
        widget.style().unpolish(widget)
        widget.style().polish(widget)
