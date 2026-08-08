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
    "Domingo",
    "Segunda",
    "Terça",
    "Quarta",
    "Quinta",
    "Sexta",
    "Sábado",
]


def format_time(total_seconds: int) -> str:
    """Converte uma quantidade de segundos em 'HH:MM:SS:000'.

    OBS: assume que media_items.duration está em segundos. Se no seu
    banco a duração estiver em milissegundos, troque a divisão abaixo
    (total_seconds = total_seconds // 1000) antes de formatar.
    """

    total_seconds = max(0, int(total_seconds))

    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60

    return f"{hours:02d}:{minutes:02d}:{seconds:02d}:000"


# ============================================================
# ITEM DO ROTEIRO
# ============================================================

class ScheduleItemWidget(QFrame):

    def __init__(self, item, drop_callback):
        super().__init__()

        self.item = item
        self.drop_callback = drop_callback

        self.setFrameShape(QFrame.Box)
        self.setAcceptDrops(True)

        layout = QHBoxLayout()
        layout.setContentsMargins(6, 4, 6, 4)

        title = QLabel("⣿   " + (item["title"] or "Sem título"))
        title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        layout.addWidget(title)
        self.setLayout(layout)

    def dragEnterEvent(self, event: QDragEnterEvent):
        print("ITEM DRAG ENTER:", self.item["title"])

        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    def dropEvent(self, event: QDropEvent):
        print("ITEM DROP:", self.item["title"])

        urls = event.mimeData().urls()

        if not urls:
            event.ignore()
            return

        file_path = urls[0].toLocalFile()
        print("ITEM FILE:", file_path)

        if not file_path:
            event.ignore()
            return

        # O próprio item informa que o drop deve acontecer ANTES dele.
        success = self.drop_callback(file_path, self.item["id"])
        print("ITEM SUCCESS:", success)

        if success:
            event.setDropAction(Qt.CopyAction)
            event.accept()
        else:
            event.ignore()


# ============================================================
# BLOCO DE PROGRAMAÇÃO
# ============================================================

class ScheduleBlock(QFrame):

    def __init__(
        self,
        repository,
        schedule,
        start_time,
        end_time,
        reload_callback=None,
    ):
        super().__init__()

        self.repository = repository
        self.schedule = schedule
        self.reload_callback = reload_callback

        self.setFrameShape(QFrame.Box)
        self.setAcceptDrops(True)

        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(6, 6, 6, 6)

        name = QLabel(WEEKDAYS[schedule["weekday"]])
        name.setAlignment(Qt.AlignCenter)
        name.setStyleSheet("font-weight: bold;")
        self.layout.addWidget(name)

        # Horário calculado dinamicamente pela ScheduleColumn a partir
        # da duração das mídias do roteiro -- não vem do banco.
        time = QLabel(f"{start_time} - {end_time}")
        time.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(time)

        self.items_layout = QVBoxLayout()
        self.items_layout.setSpacing(3)
        self.layout.addLayout(self.items_layout)

        self.setLayout(self.layout)

        self.load_items()

    # --------------------------------------------------------
    # ITENS
    # --------------------------------------------------------

    def clear_items(self):
        while self.items_layout.count():
            item = self.items_layout.takeAt(0)
            widget = item.widget()

            if widget:
                widget.deleteLater()

    def load_items(self):
        """Carrega os itens (músicas, jingles, comerciais, etc.) que
        pertencem a este bloco de programação (self.schedule) e os
        renderiza como ScheduleItemWidget."""

        self.clear_items()

        items = self.repository.get_schedule_items(self.schedule["id"])

        if not items:
            label = QLabel("Sem itens no roteiro")
            label.setAlignment(Qt.AlignCenter)
            self.items_layout.addWidget(label)
            return

        for item in items:
            widget = ScheduleItemWidget(
                item,
                self.drop_before_item,
            )
            self.items_layout.addWidget(widget)

    # --------------------------------------------------------
    # DROP ANTES DE UM ITEM
    # --------------------------------------------------------

    def drop_before_item(self, file_path, item_id):
        print("DROP BEFORE ITEM:", item_id)

        items = self.repository.get_schedule_items(self.schedule["id"])

        position = None

        for index, item in enumerate(items):
            if item["id"] == item_id:
                position = index
                break

        if position is None:
            print("ITEM NÃO ENCONTRADO")
            return False

        print("POSITION:", position)

        success = self.repository.add_media_to_schedule(
            schedule_id=self.schedule["id"],
            file_path=file_path,
            position=position,
        )

        print("ADD SUCCESS:", success)

        if success:
            self.load_items()

            if self.reload_callback:
                self.reload_callback()

        return success

    # --------------------------------------------------------
    # DRAG ENTER
    # --------------------------------------------------------

    def dragEnterEvent(self, event: QDragEnterEvent):
        print("BLOCK DRAG ENTER")

        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    # --------------------------------------------------------
    # DRAG MOVE
    # --------------------------------------------------------

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    # --------------------------------------------------------
    # DROP NO CORPO DO BLOCO
    # --------------------------------------------------------

    def dropEvent(self, event: QDropEvent):
        print("BLOCK DROP")

        urls = event.mimeData().urls()
        print("URLS:", urls)

        if not urls:
            event.ignore()
            return

        file_path = urls[0].toLocalFile()
        print("FILE:", file_path)

        if not file_path:
            event.ignore()
            return

        items = self.repository.get_schedule_items(self.schedule["id"])

        # Drop no corpo = final da lista.
        position = len(items)
        print("POSITION:", position)

        success = self.repository.add_media_to_schedule(
            schedule_id=self.schedule["id"],
            file_path=file_path,
            position=position,
        )

        print("SUCCESS:", success)

        if not success:
            event.ignore()
            return

        self.load_items()

        if self.reload_callback:
            self.reload_callback()

        event.setDropAction(Qt.CopyAction)
        event.accept()


# ============================================================
# COLUNA DO DIA
# ============================================================

class ScheduleColumn(QFrame):

    def __init__(self, repository, weekday):
        super().__init__()

        self.repository = repository
        self.weekday = weekday

        self.setFrameShape(QFrame.StyledPanel)
        self.setAcceptDrops(True)

        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(4, 4, 4, 4)

        title = QLabel(WEEKDAYS[weekday])
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-weight: bold;")
        self.layout.addWidget(title)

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
    # CARREGAR
    # --------------------------------------------------------

    def load_items(self):
        self.clear_items()

        schedules = self.repository.get_week_schedule(self.weekday)

        if not schedules:
            label = QLabel("Sem programação")
            label.setAlignment(Qt.AlignCenter)
            self.items_layout.addWidget(label)
            return

        # O horário não vem do banco: cada bloco começa onde o
        # anterior termina, somando a duração real das mídias.
        elapsed_seconds = 0

        for schedule in schedules:
            duration = self.repository.get_schedule_duration(
                schedule["id"]
            )

            start_time = format_time(elapsed_seconds)
            end_time = format_time(elapsed_seconds + duration)

            block = ScheduleBlock(
                self.repository,
                schedule,
                start_time,
                end_time,
                self.load_items,
            )
            self.items_layout.addWidget(block)

            elapsed_seconds += duration

    # --------------------------------------------------------
    # DRAG ENTER
    # --------------------------------------------------------

    def dragEnterEvent(self, event: QDragEnterEvent):
        print("COLUMN DRAG ENTER")

        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    # --------------------------------------------------------
    # DRAG MOVE
    # --------------------------------------------------------

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    # --------------------------------------------------------
    # DROP NO DIA
    # --------------------------------------------------------

    def dropEvent(self, event: QDropEvent):
        print("COLUMN DROP")

        urls = event.mimeData().urls()

        if not urls:
            event.ignore()
            return

        file_path = urls[0].toLocalFile()
        print("COLUMN FILE:", file_path)

        if not file_path:
            event.ignore()
            return

        schedules = self.repository.get_week_schedule(self.weekday)

        if not schedules:
            print("DIA SEM PROGRAMAÇÃO")
            event.ignore()
            return

        # Drop no corpo do dia: utiliza o último bloco.
        schedule = schedules[-1]

        items = self.repository.get_schedule_items(schedule["id"])
        position = len(items)

        print("COLUMN SCHEDULE:", schedule["id"])
        print("COLUMN POSITION:", position)

        success = self.repository.add_media_to_schedule(
            schedule_id=schedule["id"],
            file_path=file_path,
            position=position,
        )

        print("COLUMN SUCCESS:", success)

        if not success:
            event.ignore()
            return

        self.load_items()

        event.setDropAction(Qt.CopyAction)
        event.accept()


# ============================================================
# GRID
# ============================================================

class ScheduleGrid(QWidget):

    def __init__(self, repository):
        super().__init__()

        self.repository = repository

        self.setAcceptDrops(True)

        layout = QHBoxLayout()
        layout.setSpacing(8)

        for weekday in range(7):
            column = ScheduleColumn(repository, weekday)
            layout.addWidget(column)

        self.setLayout(layout)

    # --------------------------------------------------------
    # DRAG ENTER
    # --------------------------------------------------------

    def dragEnterEvent(self, event: QDragEnterEvent):
        print("GRID DRAG ENTER")

        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    # --------------------------------------------------------
    # DRAG MOVE
    # --------------------------------------------------------

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            return

        event.ignore()

    # --------------------------------------------------------
    # DROP
    # --------------------------------------------------------

    def dropEvent(self, event: QDropEvent):
        print("GRID DROP")

        # O grid em si não adiciona mídia.
        # O drop deve acontecer em um dia ou bloco.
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
            column = ScheduleColumn(self.repository, weekday)
            layout.addWidget(column)