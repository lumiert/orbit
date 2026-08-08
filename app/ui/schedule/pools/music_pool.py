from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
)

from app.ui.components.explorer.explorer import Explorer

class MusicPool(QWidget):

    def __init__(self, repository):
        super().__init__()

        self.repository = repository

        layout = QHBoxLayout()

        music_path = repository.get_music_path()

        self.explorer = Explorer(music_path)

        layout.addWidget(self.explorer)

        self.setLayout(layout)