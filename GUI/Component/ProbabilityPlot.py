import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT
from matplotlib.figure import Figure
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtWidgets import QWidget

from GUI.Style.Theme import Theme

ALARM_BAND = (1.03, 1.09)


class ProbabilityPlot(QWidget):
    """
    Seizure probability of a recording over time (one value per second, at the end of each window), with the
    threshold, the annotated seizures (shaded) and the alarms (band above the curve). Zoom and pan with the toolbar.
    Colors follow the GUI theme.
    """

    def __init__(self):
        super().__init__()
        self.figure = Figure(tight_layout=True)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.toolbar = NavigationToolbar2QT(self.canvas, self)
        self.last_plot: tuple | None = None

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas, 1)
        self.setLayout(layout)
        self.plot(None)
        self.color_toolbar()

    def color_toolbar(self):
        """
        Give the toolbar the theme's background and text colors: Matplotlib draws light icons when the toolbar's
        background is dark and dark icons otherwise. Set as a style sheet, since the application's style sheet
        (transparent backgrounds) replaces a palette set directly.
        """
        self.toolbar.setStyleSheet(f"QToolBar {{ background: {Theme.color('surface').name()}; color: {Theme.color('text').name()}; border: none; }}")
        self.toolbar.update()

    def plot(self, ends: np.ndarray | None, probability: np.ndarray | None = None, alarm: np.ndarray | None = None, seizures: list | None = None, threshold: float = 0.5):
        """
        Draw a prediction (None: empty axes). ends in seconds; seizures as (onset, end) pairs in seconds.
        """
        self.last_plot = (ends, probability, alarm, seizures, threshold)
        colors = {role: Theme.color(role).name() for role in ("surface", "text", "muted", "border", "accent", "danger", "warning")}

        self.figure.clear()
        self.figure.set_facecolor(colors["surface"])
        axes = self.figure.add_subplot(111)
        axes.set_facecolor(colors["surface"])

        for spine in axes.spines.values():
            spine.set_color(colors["border"])

        axes.tick_params(colors=colors["muted"])
        axes.set_xlabel("Time (min)", color=colors["muted"])
        axes.set_ylabel("Seizure probability", color=colors["muted"])
        axes.set_ylim(0, ALARM_BAND[1] + 0.02)

        if ends is not None and len(ends):
            minutes = ends / 60

            for onset, end in seizures or []:
                axes.axvspan(onset / 60, end / 60, color=colors["danger"], alpha=0.18, linewidth=0)

            # Break the curve between predicted intervals (peri-ictal predictions)
            breaks = np.where(np.diff(ends) != 1)[0] + 1
            axes.plot(np.insert(minutes.astype(float), breaks, np.nan), np.insert(probability.astype(float), breaks, np.nan), color=colors["accent"], linewidth=0.8)
            axes.axhline(threshold, color=colors["muted"], linestyle="--", linewidth=0.8)
            axes.fill_between(minutes, ALARM_BAND[0], ALARM_BAND[1], where=alarm, step="pre", color=colors["warning"], linewidth=0)
            axes.set_xlim(minutes[0], minutes[-1])

        self.canvas.draw_idle()

    def repaint_theme(self):
        """
        Draw the last prediction again with the colors of the new theme.
        """
        self.color_toolbar()

        if self.last_plot is not None:
            self.plot(*self.last_plot)
