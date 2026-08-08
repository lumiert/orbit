from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
)

from app.ui.components.explorer.explorer import Explorer

class ProgramPool(QWidget):

    def __init__(self, repository):
        super().__init__()

        self.repository = repository

        layout = QHBoxLayout()

        program_path = repository.get_program_path()

        self.explorer = Explorer(program_path)

        layout.addWidget(self.explorer)

        self.setLayout(layout)