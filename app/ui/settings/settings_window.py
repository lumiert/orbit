from PySide6.QtWidgets import (
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QMainWindow,
    QComboBox,
)

from app.database.connection import db_session
from app.database.repository import DatabaseRepository


class SettingsWindow(QMainWindow):

    def __init__(self, config):
        super().__init__()
        self.config = config
        self.database = DatabaseRepository(config)

        self.setWindowTitle(
            "Ajustes"
        )

        self.resize(
            800,
            600
        )

        self.init_ui()



    def init_ui(self):

        central = QWidget()

        self.setCentralWidget(
            central
        )


        layout = QVBoxLayout()


        title = QLabel(
            "Configurações da rádio"
        )

        layout.addWidget(
            title
        )


        mode_label = QLabel(
            "Modo de programação:"
        )

        layout.addWidget(
            mode_label
        )


        self.mode_dropdown = QComboBox()

        self.mode_dropdown.addItem(
            "Manual",
            "manual"
        )

        self.mode_dropdown.addItem(
            "Semi-automático",
            "semi"
        )

        self.mode_dropdown.addItem(
            "Automático",
            "auto"
        )


        self.load_settings()


        self.mode_dropdown.currentIndexChanged.connect(
            self.save_mode
        )


        layout.addWidget(
            self.mode_dropdown
        )


        save_button = QPushButton(
            "Salvar"
        )

        save_button.clicked.connect(
            self.save_mode
        )


        layout.addWidget(
            save_button
        )


        layout.addStretch()


        central.setLayout(
            layout
        )



    def load_settings(self):

        mode = self.database.get_setting(
            "schedule_mode"
        )


        if mode:

            index = self.mode_dropdown.findData(
                mode
            )


            if index >= 0:

                self.mode_dropdown.setCurrentIndex(
                    index
                )



    def save_mode(self):

        mode = self.mode_dropdown.currentData()

        self.database.set_setting("schedule_mode", mode)

        print(
            f"Modo salvo: {mode}"
        )