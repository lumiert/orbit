from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
)

from app.ui.components.explorer.explorer import Explorer

class AdPool(QWidget):

    def __init__(self, repository):
        super().__init__()

        self.repository = repository

        layout = QHBoxLayout()

        ad_path = repository.get_ad_path()

        self.explorer = Explorer(ad_path)

        layout.addWidget(self.explorer)

        self.setLayout(layout)