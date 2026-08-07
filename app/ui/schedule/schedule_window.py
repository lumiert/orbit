from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QFrame,
)

from PySide6.QtCore import Qt

from app.database.repository import DatabaseRepository



class ScheduleBlock(QFrame):

    def __init__(self, item_type, name, duration):
        super().__init__()

        self.setFixedSize(180, 90)

        self.setFrameShape(QFrame.Box)


        layout = QVBoxLayout()


        type_label = QLabel(
            item_type.upper()
        )

        type_label.setAlignment(
            Qt.AlignCenter
        )


        title = QLabel(
            name
        )

        title.setAlignment(
            Qt.AlignCenter
        )


        time = QLabel(
            duration
        )

        time.setAlignment(
            Qt.AlignCenter
        )


        layout.addWidget(type_label)
        layout.addWidget(title)
        layout.addWidget(time)


        self.setLayout(
            layout
        )



class ScheduleWindow(QMainWindow):

    def __init__(self, config):

        super().__init__()

        self.repository = DatabaseRepository(
            config
        )


        self.setWindowTitle("Gerenciador de roteiros")

        self.resize(
            1000,
            600
        )

        self.init_ui()

    def init_ui(self):

        central = QWidget()

        self.setCentralWidget(central)

        layout = QVBoxLayout()

        title = QLabel("Programação semanal")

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

    def load_schedule(self):
        mode = self.repository.get_setting(
            "schedule_mode"
        )

        match mode:
            case "semi":
                self.load_semiauto()

            case "manual":
                self.show_wip("Modo manual ainda não implementado.")

            case "auto":
                self.show_wip("Modo automático ainda não implementado.")

            case _:
                self.show_wip("Modo de programação desconhecido.")

    def load_semiauto(self):

        label = QLabel(
            "Modo semiautomático\n\nSelecione um dia para editar o roteiro."
        )


        self.content_layout.addWidget(
            label
        )



    def show_wip(self, text):

        label = QLabel(
            f"WIP\n\n{text}"
        )

        label.setAlignment(Qt.AlignCenter)
        self.content_layout.addWidget(label)