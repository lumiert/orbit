from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QLabel,
    QScrollArea,
    QSplitter,
)

from PySide6.QtCore import Qt

from app.database.repository import DatabaseRepository
from app.ui.schedule.schedule_grid import ScheduleGrid
from app.ui.schedule.schedule_pool import SchedulePool


class ScheduleWindow(QMainWindow):

    def __init__(self, config):
        super().__init__()

        self.repository = DatabaseRepository(config)

        self.setWindowTitle("Gerenciador de roteiros")
        self.resize(1400, 900)

        self.init_ui()

    def init_ui(self):

        central = QWidget()

        self.setCentralWidget(central)

        layout = QVBoxLayout()

        title = QLabel("Programação semanal")

        title.setAlignment(
            Qt.AlignCenter
        )

        layout.addWidget(title)


        self.content = QWidget()

        self.content_layout = QVBoxLayout()

        self.content.setLayout(
            self.content_layout
        )


        scroll = QScrollArea()

        scroll.setWidgetResizable(
            True
        )

        scroll.setWidget(
            self.content
        )

        layout.addWidget(
            scroll
        )

        central.setLayout(
            layout
        )

        self.load_schedule()


    def clear_content(self):

        while self.content_layout.count():

            item = self.content_layout.takeAt(0)

            widget = item.widget()

            if widget is not None:

                widget.deleteLater()


    def load_schedule(self):

        self.clear_content()

        mode = self.repository.get_setting(
            "schedule_mode"
        )

        match mode:

            case "semi":

                self.load_semiauto()

            case "manual":

                self.show_wip(
                    "Modo manual ainda não implementado."
                )

            case "auto":

                self.show_wip(
                    "Modo automático ainda não implementado."
                )

            case _:

                self.show_wip(
                    "Modo de programação desconhecido."
                )


    def load_semiauto(self):

        splitter = QSplitter(
            Qt.Vertical
        )


        self.grid = ScheduleGrid(
            self.repository
        )

        splitter.addWidget(
            self.grid
        )


        self.pool = SchedulePool(self.repository)

        splitter.addWidget(
            self.pool
        )


        splitter.setStretchFactor(
            0,
            16
        )

        splitter.setStretchFactor(
            1,
            2
        )


        self.content_layout.addWidget(
            splitter
        )


    def show_wip(self, text):

        label = QLabel(
            f"WIP\n\n{text}"
        )

        label.setAlignment(
            Qt.AlignCenter
        )

        self.content_layout.addWidget(
            label
        )