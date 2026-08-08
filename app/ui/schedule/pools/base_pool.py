from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QListWidget,
    QLabel,
)

from PySide6.QtCore import Qt


class BasePool(QWidget):

    def __init__(self, title):
        super().__init__()

        self.layout = QVBoxLayout()

        self.title = QLabel(title)
        self.title.setAlignment(
            Qt.AlignCenter
        )

        self.list = QListWidget()

        self.list.setAcceptDrops(
            True
        )

        self.list.setDragDropMode(
            QListWidget.DropOnly
        )

        self.list.setDragEnabled(
            True
        )

        self.layout.addWidget(
            self.title
        )

        self.layout.addWidget(
            self.list
        )

        self.setLayout(
            self.layout
        )


    def clear(self):

        self.list.clear()


    def add_item(self, text):

        self.list.addItem(
            "⣿   " + text
        )