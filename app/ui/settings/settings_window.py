from PySide6.QtWidgets import (
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QMainWindow,
    QComboBox,
    QLineEdit,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
)

from app.database.repository import DatabaseRepository

class SettingsWindow(QMainWindow):

    def __init__(self, config):
        super().__init__()

        self.config = config
        self.database = DatabaseRepository(config)

        self.setWindowTitle("Ajustes")
        self.resize(900, 650)

        self.init_ui()

    def init_ui(self):

        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout()

        title = QLabel("Configurações da rádio")

        layout.addWidget(title)

        #
        # Modo de programação
        #

        mode_label = QLabel("Modo de programação:")

        layout.addWidget(mode_label)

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

        layout.addWidget(
            self.mode_dropdown
        )

        #
        # Biblioteca
        #

        library_title = QLabel("Biblioteca de mídias")

        layout.addWidget(
            library_title
        )

        form = QFormLayout()

        self.music_path = self.create_path_input(
            form,
            "Músicas"
        )

        self.jingle_path = self.create_path_input(
            form,
            "Vinhetas"
        )

        self.overlay_path = self.create_path_input(
            form,
            "Overlays"
        )

        self.ad_path = self.create_path_input(
            form,
            "Comerciais"
        )

        self.program_path = self.create_path_input(
            form,
            "Programas"
        )

        self.recording_path = self.create_path_input(
            form,
            "Gravações"
        )

        layout.addLayout(form)


        save_button = QPushButton("Salvar")

        save_button.clicked.connect(
            self.save_settings
        )

        layout.addWidget(save_button)

        layout.addStretch()

        central.setLayout(layout)

        self.load_settings()


    def create_path_input(
        self,
        form,
        label
    ):

        line = QLineEdit()

        button = QPushButton("...")

        button.setFixedWidth(35)

        button.clicked.connect(
            lambda: self.select_folder(line)
        )

        row = QHBoxLayout()

        row.addWidget(line)
        row.addWidget(button)

        container = QWidget()

        container.setLayout(row)

        form.addRow(
            label,
            container
        )

        return line


    def select_folder(
        self,
        line_edit
    ):

        path = QFileDialog.getExistingDirectory(
            self,
            "Selecionar pasta"
        )

        if path:

            line_edit.setText(path)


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


        self.music_path.setText(
            self.database.get_setting(
                "music_path"
            ) or ""
        )

        self.jingle_path.setText(
            self.database.get_setting(
                "jingle_path"
            ) or ""
        )

        self.overlay_path.setText(
            self.database.get_setting(
                "overlay_path"
            ) or ""
        )

        self.ad_path.setText(
            self.database.get_setting(
                "ad_path"
            ) or ""
        )

        self.recording_path.setText(
            self.database.get_setting(
                "recording_path"
            ) or ""
        )

        self.program_path.setText(
            self.database.get_setting(
                "program_path"
            ) or ""
        )


    def save_settings(self):

        self.database.set_setting(
            "schedule_mode",
            self.mode_dropdown.currentData()
        )

        self.database.set_setting(
            "music_path",
            self.music_path.text()
        )

        self.database.set_setting(
            "jingle_path",
            self.jingle_path.text()
        )

        self.database.set_setting(
            "overlay_path",
            self.overlay_path.text()
        )
        
        self.database.set_setting(
            "ad_path",
            self.ad_path.text()
        )

        self.database.set_setting(
            "recording_path",
            self.recording_path.text()
        )

        self.database.set_setting(
            "program_path",
            self.program_path.text()
        )

        print("Configurações salvas.")