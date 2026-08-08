from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
)

from app.ui.components.explorer.explorer import Explorer

class OverlayPool(QWidget):

    def __init__(self, repository):
        super().__init__()

        self.repository = repository

        layout = QHBoxLayout()

        overlay_path = repository.get_overlay_path()

        self.explorer = Explorer(overlay_path)

        layout.addWidget(self.explorer)

        self.setLayout(layout)