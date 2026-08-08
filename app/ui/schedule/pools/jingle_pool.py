from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
)

from app.ui.components.explorer.explorer import Explorer

class JinglePool(QWidget):

    def __init__(self, repository):
        super().__init__()

        self.repository = repository

        layout = QHBoxLayout()

        jingle_path = repository.get_jingle_path()

        self.explorer = Explorer(jingle_path)

        layout.addWidget(self.explorer)

        self.setLayout(layout)