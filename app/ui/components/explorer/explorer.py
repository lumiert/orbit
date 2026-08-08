from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QLabel,
)
from PySide6.QtCore import Qt

from .folder_list import FolderList
from .file_list import FileList


class Explorer(QWidget):

    def __init__(self, path):
        super().__init__()

        layout = QHBoxLayout()


        if not path:

            message = QLabel(
                "Configurações faltando.\n"
                "Defina o caminho da biblioteca."
            )

            message.setAlignment(
                Qt.AlignCenter
            )

            layout.addWidget(
                message
            )

            self.setLayout(
                layout
            )

            return


        self.folder_list = FolderList(
            path
        )

        self.file_list = FileList()


        self.folder_list.folder_selected.connect(
            self.file_list.load_folder
        )


        layout.addWidget(
            self.folder_list,
            1
        )

        layout.addWidget(
            self.file_list,
            3
        )


        self.setLayout(
            layout
        )