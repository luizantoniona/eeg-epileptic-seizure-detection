from PyQt5.QtWidgets import QPushButton

from GUI.Style.Theme import Theme


class ActionButton(QPushButton):
    """
    Push button with a style variant: "default" or "primary" (blue outline), "danger" (red outline: stops or
    removes something) or "flat" (secondary action without border). Disabled buttons are gray.
    """

    def __init__(self, text: str, variant: str = "default", tooltip: str = "", on_click=None):
        super().__init__(text)
        self.set_variant(variant)

        if tooltip:
            self.setToolTip(tooltip)

        if on_click is not None:
            self.clicked.connect(on_click)

    def set_variant(self, variant: str):
        """
        Change the style variant.
        """
        Theme.set_property(self, "variant", variant)
