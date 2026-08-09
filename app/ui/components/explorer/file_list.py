from pathlib import Path

from PySide6.QtWidgets import (
    QListWidget,
    QListWidgetItem,
)

from PySide6.QtCore import (
    Qt,
    QMimeData,
    QUrl,
)

from PySide6.QtGui import QDrag


class FileList(QListWidget):

    def __init__(self):
        super().__init__()

        self.setDragEnabled(
            True
        )

        self.setAcceptDrops(
            False
        )

        self.setDragDropMode(
            QListWidget.DragOnly
        )


    def load_folder(
        self,
        folder_path,
    ):

        self.clear()

        path = Path(
            folder_path
        )

        if not path.exists():
            return

        if not path.is_dir():
            return


        for file_path in sorted(
            path.iterdir(),
            key=lambda item: item.name.lower(),
        ):

            if not file_path.is_file():
                continue

            item = QListWidgetItem(
                "⣿   " + file_path.name
            )
            
            item.setData(
                Qt.UserRole,
                str(file_path)
            )

            item.setCursor(Qt.OpenHandCursor)
            
            self.addItem(
                item
            )


    def startDrag(
        self,
        supported_actions,
    ):

        item = self.currentItem()

        if item is None:
            return


        file_path = item.data(
            Qt.UserRole
        )

        if not file_path:
            return


        mime_data = QMimeData()

        mime_data.setUrls(
            [
                QUrl.fromLocalFile(
                    file_path
                )
            ]
        )


        drag = QDrag(
            self
        )

        drag.setMimeData(
            mime_data
        )


        drag.exec(
            Qt.CopyAction
        )