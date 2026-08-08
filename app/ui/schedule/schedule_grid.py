from PySide6.QtWidgets import (
QWidget,
QVBoxLayout,
QHBoxLayout,
QLabel,
QFrame,
)

from PySide6.QtCore import Qt
from PySide6.QtGui import QDragEnterEvent, QDropEvent

WEEKDAYS = [
"Segunda",
"Terça",
"Quarta",
"Quinta",
"Sexta",
"Sábado",
"Domingo",
]

# ============================================================

# ITEM DO DIA

# ============================================================

class ScheduleItemWidget(QFrame):

    def __init__(
        self,
        item,
        drop_callback,
    ):
        super().__init__()

        self.item = item
        self.drop_callback = drop_callback

        self.setFrameShape(
            QFrame.Box
        )

        self.setAcceptDrops(
            True
        )

        layout = QHBoxLayout()

        layout.setContentsMargins(
            6,
            4,
            6,
            4,
        )

        title = QLabel(
            "⣿   "
            + (
                item["title"]
                or "Sem título"
            )
        )

        title.setAlignment(
            Qt.AlignLeft
            | Qt.AlignVCenter
        )

        layout.addWidget(
            title
        )

        self.setLayout(
            layout
        )


    # --------------------------------------------------------
    # DRAG ENTER
    # --------------------------------------------------------

    def dragEnterEvent(
        self,
        event: QDragEnterEvent,
    ):

        if event.mimeData().hasUrls():

            event.setDropAction(
                Qt.CopyAction
            )

            event.accept()

            return

        event.ignore()


    # --------------------------------------------------------
    # DRAG MOVE
    # --------------------------------------------------------

    def dragMoveEvent(
        self,
        event,
    ):

        if event.mimeData().hasUrls():

            event.setDropAction(
                Qt.CopyAction
            )

            event.accept()

            return

        event.ignore()


    # --------------------------------------------------------
    # DROP ANTES DESTE ITEM
    # --------------------------------------------------------

    def dropEvent(
        self,
        event: QDropEvent,
    ):

        urls = event.mimeData().urls()

        if not urls:

            event.ignore()

            return

        file_path = urls[0].toLocalFile()

        if not file_path:

            event.ignore()

            return

        success = self.drop_callback(
            file_path,
            self.item["id"],
        )

        if success:

            event.setDropAction(
                Qt.CopyAction
            )

            event.accept()

        else:

            event.ignore()

# ============================================================

# COLUNA DO DIA

# ============================================================

class ScheduleColumn(QFrame):

    def __init__(
        self,
        repository,
        weekday,
    ):
        super().__init__()

        self.repository = repository
        self.weekday = weekday

        self.setFrameShape(
            QFrame.StyledPanel
        )

        self.setAcceptDrops(
            True
        )

        self.layout = QVBoxLayout()

        self.layout.setContentsMargins(
            4,
            4,
            4,
            4,
        )

        title = QLabel(
            WEEKDAYS[weekday]
        )

        title.setAlignment(
            Qt.AlignCenter
        )

        title.setStyleSheet(
            "font-weight: bold;"
        )

        self.layout.addWidget(
            title
        )

        self.items_layout = QVBoxLayout()

        self.items_layout.setSpacing(
            6
        )

        self.layout.addLayout(
            self.items_layout
        )

        self.layout.addStretch()

        self.setLayout(
            self.layout
        )

        self.load_items()


    # --------------------------------------------------------
    # LIMPAR
    # --------------------------------------------------------

    def clear_items(self):

        while self.items_layout.count():

            item = self.items_layout.takeAt(
                0
            )

            widget = item.widget()

            if widget:

                widget.deleteLater()


    # --------------------------------------------------------
    # CARREGAR ITENS DO DIA
    # --------------------------------------------------------

    def load_items(self):

        self.clear_items()

        items = (
            self.repository.get_week_schedule(
                self.weekday
            )
        )

        if not items:

            label = QLabel(
                "Arraste músicas para cá"
            )

            label.setAlignment(
                Qt.AlignCenter
            )

            label.setStyleSheet(
                "color: gray;"
            )

            self.items_layout.addWidget(
                label
            )

            return

        for item in items:

            widget = ScheduleItemWidget(
                item,
                self.drop_before_item,
            )

            self.items_layout.addWidget(
                widget
            )


    # --------------------------------------------------------
    # DROP ANTES DE UM ITEM
    # --------------------------------------------------------

    def drop_before_item(
        self,
        file_path,
        item_id,
    ):

        items = (
            self.repository.get_week_schedule(
                self.weekday
            )
        )

        position = None

        for index, item in enumerate(items):

            if item["id"] == item_id:

                position = index

                break

        if position is None:

            return False

        success = (
            self.repository.add_media_to_schedule(
                weekday=self.weekday,
                file_path=file_path,
                position=position,
            )
        )

        if success:

            self.load_items()

        return success


    # --------------------------------------------------------
    # DRAG ENTER
    # --------------------------------------------------------

    def dragEnterEvent(
        self,
        event: QDragEnterEvent,
    ):

        if event.mimeData().hasUrls():

            event.setDropAction(
                Qt.CopyAction
            )

            event.accept()

            return

        event.ignore()


    # --------------------------------------------------------
    # DRAG MOVE
    # --------------------------------------------------------

    def dragMoveEvent(
        self,
        event,
    ):

        if event.mimeData().hasUrls():

            event.setDropAction(
                Qt.CopyAction
            )

            event.accept()

            return

        event.ignore()


    # --------------------------------------------------------
    # DROP NO DIA
    # --------------------------------------------------------

    def dropEvent(
        self,
        event: QDropEvent,
    ):

        urls = event.mimeData().urls()

        if not urls:

            event.ignore()

            return

        file_path = urls[0].toLocalFile()

        if not file_path:

            event.ignore()

            return

        items = (
            self.repository.get_week_schedule(
                self.weekday
            )
        )

        position = len(items)

        success = (
            self.repository.add_media_to_schedule(
                weekday=self.weekday,
                file_path=file_path,
                position=position,
            )
        )

        if not success:

            event.ignore()

            return

        self.load_items()

        event.setDropAction(
            Qt.CopyAction
        )

        event.accept()

    # ============================================================

    # GRID

    # ============================================================

class ScheduleGrid(QWidget):


    def __init__(
        self,
        repository,
    ):
        super().__init__()

        self.repository = repository

        self.setAcceptDrops(
            True
        )

        layout = QHBoxLayout()

        layout.setSpacing(
            8
        )

        for weekday in range(7):

            column = ScheduleColumn(
                repository,
                weekday,
            )

            layout.addWidget(
                column
            )

        self.setLayout(
            layout
        )


    # --------------------------------------------------------
    # DRAG ENTER
    # --------------------------------------------------------

    def dragEnterEvent(
        self,
        event: QDragEnterEvent,
    ):

        if event.mimeData().hasUrls():

            event.setDropAction(
                Qt.CopyAction
            )

            event.accept()

            return

        event.ignore()


    # --------------------------------------------------------
    # DRAG MOVE
    # --------------------------------------------------------

    def dragMoveEvent(
        self,
        event,
    ):

        if event.mimeData().hasUrls():

            event.setDropAction(
                Qt.CopyAction
            )

            event.accept()

            return

        event.ignore()


    # --------------------------------------------------------
    # DROP
    # --------------------------------------------------------

    def dropEvent(
        self,
        event: QDropEvent,
    ):

        event.ignore()


    # --------------------------------------------------------
    # RELOAD
    # --------------------------------------------------------

    def reload(self):

        layout = self.layout()

        while layout.count():

            item = layout.takeAt(
                0
            )

            widget = item.widget()

            if widget:

                widget.deleteLater()

        for weekday in range(7):

            column = ScheduleColumn(
                self.repository,
                weekday,
            )

            layout.addWidget(
                column
            )
