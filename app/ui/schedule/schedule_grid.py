from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QFrame,
    QApplication,
)

from PySide6.QtCore import Qt, QMimeData, QTimer
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QDrag, QMouseEvent


WEEKDAYS = [
    "Domingo",
    "Segunda",
    "Terça",
    "Quarta",
    "Quinta",
    "Sexta",
    "Sábado",
]

# Mimetype próprio para diferenciar "reordenar item já existente"
# (drag interno) de "soltar um arquivo novo vindo do Explorer"
# (drag externo, que usa mimeData().hasUrls()).
REORDER_MIME_TYPE = "application/x-weekday-item-id"

DAY_MILLISECONDS = 24 * 60 * 60 * 1000


def format_time(total_milliseconds: int) -> str:
    """Converte uma quantidade de milissegundos em 'HH:MM:SS.mmm'."""

    total_milliseconds = max(0, int(total_milliseconds))

    hours, remainder_ms = divmod(total_milliseconds, 3_600_000)
    minutes, remainder_ms = divmod(remainder_ms, 60_000)
    seconds, milliseconds = divmod(remainder_ms, 1_000)

    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}"


# ============================================================
# ITEM DO DIA
# ============================================================

class ScheduleItemWidget(QFrame):

    def __init__(
        self,
        item,
        drop_callback,
        reorder_callback,
    ):
        super().__init__()

        self.item = item
        self.drop_callback = drop_callback
        self.reorder_callback = reorder_callback

        self._drag_start_pos = None

        self.setFrameShape(QFrame.Box)
        self.setAcceptDrops(True)

        layout = QHBoxLayout()
        layout.setContentsMargins(6, 4, 6, 4)

        title = QLabel("⣿   " + (item["title"] or "Sem título"))
        title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        title.setCursor(Qt.OpenHandCursor)

        layout.addWidget(title)
        self.setLayout(layout)

    # --------------------------------------------------------
    # INÍCIO DO DRAG (arrastar ESTE item para reordenar)
    # --------------------------------------------------------

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self._drag_start_pos = event.pos()

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if not (event.buttons() & Qt.LeftButton):
            return

        if self._drag_start_pos is None:
            return

        moved = (event.pos() - self._drag_start_pos).manhattanLength()

        if moved < QApplication.startDragDistance():
            return

        mime = QMimeData()
        mime.setData(
            REORDER_MIME_TYPE,
            str(self.item["id"]).encode("utf-8"),
        )

        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(Qt.MoveAction)

        self._drag_start_pos = None

    # --------------------------------------------------------
    # DRAG ENTER
    # --------------------------------------------------------

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasFormat(REORDER_MIME_TYPE):
            event.setDropAction(Qt.MoveAction)
            event.accept()
            return

        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    # --------------------------------------------------------
    # DRAG MOVE
    # --------------------------------------------------------

    def dragMoveEvent(self, event):
        if event.mimeData().hasFormat(REORDER_MIME_TYPE):
            event.setDropAction(Qt.MoveAction)
            event.accept()
            return

        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    # --------------------------------------------------------
    # DROP ANTES DESTE ITEM (arquivo novo OU item reordenado)
    # --------------------------------------------------------

    def dropEvent(self, event: QDropEvent):

        # Reordenação: um item já existente foi solto sobre este.
        if event.mimeData().hasFormat(REORDER_MIME_TYPE):
            raw_id = bytes(
                event.mimeData().data(REORDER_MIME_TYPE)
            ).decode("utf-8")

            moved_item_id = int(raw_id)

            if moved_item_id == self.item["id"]:
                event.ignore()
                return

            success = self.reorder_callback(
                moved_item_id,
                self.item["id"],
            )

            if success:
                event.setDropAction(Qt.MoveAction)
                event.accept()
            else:
                event.ignore()

            return

        # Arquivo novo vindo de fora (Explorer).
        urls = event.mimeData().urls()

        if not urls:
            event.ignore()
            return

        file_path = urls[0].toLocalFile()

        if not file_path:
            event.ignore()
            return

        success = self.drop_callback(file_path, self.item["id"])

        if success:
            event.setDropAction(Qt.CopyAction)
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
        reload_callback=None,
    ):
        super().__init__()

        self.repository = repository
        self.weekday = weekday
        self.reload_callback = reload_callback

        self.setFrameShape(QFrame.StyledPanel)
        self.setAcceptDrops(True)

        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(4, 4, 4, 4)

        title = QLabel(WEEKDAYS[weekday])
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-weight: bold;")
        self.layout.addWidget(title)

        # Duração já usada no dia.
        self.used_label = QLabel()
        self.used_label.setAlignment(Qt.AlignCenter)
        self.used_label.setStyleSheet("font-size: 10px; color: #f0be7d")
        self.layout.addWidget(self.used_label)

        # Tempo livre restante no dia (24h - usado).
        self.free_label = QLabel()
        self.free_label.setAlignment(Qt.AlignCenter)
        self.free_label.setStyleSheet("font-size: 10px; color: #c4f07d;")
        self.layout.addWidget(self.free_label)

        self.items_layout = QVBoxLayout()
        self.items_layout.setSpacing(6)
        self.layout.addLayout(self.items_layout)

        self.layout.addStretch()

        self.setLayout(self.layout)

        self.load_items()

    # --------------------------------------------------------
    # LIMPAR
    # --------------------------------------------------------

    def clear_items(self):
        while self.items_layout.count():
            item = self.items_layout.takeAt(0)
            widget = item.widget()

            if widget:
                widget.deleteLater()

    # --------------------------------------------------------
    # CARREGAR ITENS DO DIA
    # --------------------------------------------------------

    def load_items(self):
        self.clear_items()

        items = self.repository.get_week_schedule(self.weekday)

        # Duração total calculada aqui mesmo, a partir dos itens já
        # carregados (cada item traz media_items.duration em ms).
        used_ms = sum((item["duration"] or 0) for item in items)
        free_ms = max(0, DAY_MILLISECONDS - used_ms)

        self.used_label.setText(format_time(used_ms))
        self.free_label.setText(format_time(free_ms))

        if not items:
            label = QLabel("Arraste algo para cá")
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("color: gray;")
            self.items_layout.addWidget(label)
            return

        for item in items:
            widget = ScheduleItemWidget(
                item,
                self.drop_before_item,
                self.reorder_before_item,
            )
            self.items_layout.addWidget(widget)

    # --------------------------------------------------------
    # DROP DE ARQUIVO NOVO ANTES DE UM ITEM
    # --------------------------------------------------------

    def drop_before_item(self, file_path, item_id):
        items = self.repository.get_week_schedule(self.weekday)

        position = None

        for index, item in enumerate(items):
            if item["id"] == item_id:
                position = index
                break

        if position is None:
            return False

        success = self.repository.add_media_to_schedule(
            weekday=self.weekday,
            file_path=file_path,
            position=position,
        )

        if success:
            self.load_items()

        return success

    # --------------------------------------------------------
    # REORDENAR UM ITEM JÁ EXISTENTE PARA ANTES DE OUTRO
    # --------------------------------------------------------

    def reorder_before_item(self, moved_item_id, target_item_id):
        items = self.repository.get_week_schedule(self.weekday)

        new_position = None

        for index, item in enumerate(items):
            if item["id"] == target_item_id:
                new_position = index
                break

        if new_position is None:
            return False

        # NOTE: self.weekday é o dia da COLUNA ATUAL (destino do
        # drop) -- pode ser diferente do dia original do item, se
        # ele veio arrastado de outra coluna. move_item cuida de
        # reatribuir o dia quando for o caso.
        success = self.repository.move_item(
            moved_item_id,
            self.weekday,
            new_position,
        )

        if success:
            # QTimer.singleShot(0, ...) adia a chamada para o próximo
            # ciclo do event loop -- estamos rodando DENTRO do loop
            # aninhado do QDrag.exec() (o drag mantém seu próprio
            # loop enquanto o mouse está pressionado), e destruir /
            # recriar as colunas nesse meio-tempo faz a tela não
            # atualizar direito até o app reiniciar. Adiando, o
            # reload roda só depois que o drag terminar de verdade.
            if self.reload_callback:
                QTimer.singleShot(0, self.reload_callback)
            else:
                self.load_items()

        return success

    # --------------------------------------------------------
    # DRAG ENTER
    # --------------------------------------------------------

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasFormat(REORDER_MIME_TYPE):
            event.setDropAction(Qt.MoveAction)
            event.accept()
            return

        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    # --------------------------------------------------------
    # DRAG MOVE
    # --------------------------------------------------------

    def dragMoveEvent(self, event):
        if event.mimeData().hasFormat(REORDER_MIME_TYPE):
            event.setDropAction(Qt.MoveAction)
            event.accept()
            return

        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    # --------------------------------------------------------
    # DROP NO CORPO DA COLUNA (final da lista)
    # --------------------------------------------------------

    def dropEvent(
        self,
        event: QDropEvent,
    ):

        # ====================================================
        # ITEM EXISTENTE SENDO MOVIDO
        # ====================================================

        if event.mimeData().hasFormat(
            REORDER_MIME_TYPE
        ):

            raw_id = bytes(
                event.mimeData().data(
                    REORDER_MIME_TYPE
                )
            ).decode(
                "utf-8"
            )

            moved_item_id = int(
                raw_id
            )

            items = (
                self.repository.get_week_schedule(
                    self.weekday
                )
            )

            # Corpo do dia = final da lista.
            new_position = len(items)

            print(
                "MOVE ITEM:",
                moved_item_id,
                "DAY:",
                self.weekday,
                "POSITION:",
                new_position,
            )

            success = (
                self.repository.move_item(
                    moved_item_id,
                    self.weekday,
                    new_position,
                )
            )

            print(
                "MOVE SUCCESS:",
                success,
            )

            if not success:

                event.ignore()

                return

            if self.reload_callback:

                QTimer.singleShot(
                    0,
                    self.reload_callback,
                )

            else:

                QTimer.singleShot(
                    0,
                    self.load_items,
                )

            event.setDropAction(
                Qt.MoveAction
            )

            event.accept()

            return

        # ====================================================
        # ARQUIVO NOVO VINDO DO EXPLORER
        # ====================================================

        urls = event.mimeData().urls()

        if not urls:

            event.ignore()

            return

        file_path = (
            urls[0].toLocalFile()
        )

        if not file_path:

            event.ignore()

            return

        items = (
            self.repository.get_week_schedule(
                self.weekday
            )
        )

        # Arquivo novo no corpo do dia
        # sempre entra no final.
        position = len(items)

        print(
            "ADD FILE:",
            file_path,
        )

        print(
            "DAY:",
            self.weekday,
        )

        print(
            "POSITION:",
            position,
        )

        success = (
            self.repository.add_media_to_schedule(
                weekday=self.weekday,
                file_path=file_path,
                position=position,
            )
        )

        print(
            "ADD SUCCESS:",
            success,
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

        self.setAcceptDrops(True)

        layout = QHBoxLayout()
        layout.setSpacing(8)

        for weekday in range(7):
            column = ScheduleColumn(
                repository,
                weekday,
                self.reload,
            )

            layout.addWidget(column)

        self.setLayout(layout)

    # --------------------------------------------------------
    # DRAG ENTER
    # --------------------------------------------------------

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls() or event.mimeData().hasFormat(
            REORDER_MIME_TYPE
        ):
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    # --------------------------------------------------------
    # DRAG MOVE
    # --------------------------------------------------------

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls() or event.mimeData().hasFormat(
            REORDER_MIME_TYPE
        ):
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    # --------------------------------------------------------
    # DROP
    # --------------------------------------------------------

    def dropEvent(self, event: QDropEvent):
        event.ignore()

    # --------------------------------------------------------
    # RELOAD
    # --------------------------------------------------------

    def reload(self):
        layout = self.layout()

        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()

            if widget:
                widget.deleteLater()

        for weekday in range(7):
            column = ScheduleColumn(
                self.repository,
                weekday,
                self.reload,
            )

            layout.addWidget(column)