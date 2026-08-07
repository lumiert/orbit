from PySide6.QtWidgets import (
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QProgressBar,
    QMainWindow,
    QFileSystemModel,
    QTreeView,
)

from PySide6.QtCore import QDir


class MainWindow(QMainWindow):

    def __init__(self, config):
        super().__init__()

        self.config = config

        self.setWindowTitle("ORBIT")
        self.resize(800, 600)

        self.init_menu()
        self.init_ui()


    def init_menu(self):

        menu_bar = self.menuBar()


        script_action = menu_bar.addAction("Roteiros")

        script_action.triggered.connect(self.open_script_menu)


        ajustes_menu = menu_bar.addMenu("Ajustes")

        settings_action = ajustes_menu.addAction("Configurações")

        settings_action.triggered.connect(self.open_settings_menu)


        ajuda_menu = menu_bar.addMenu("Ajuda")

        about_action = ajuda_menu.addAction("Sobre")

        about_action.triggered.connect(self.open_about)



    def init_ui(self):
        central = QWidget()
        
        self.setCentralWidget(central)

        vlayout = QVBoxLayout()
        hlayout = QHBoxLayout()

        start_button = QPushButton("▶️")
        stop_button = QPushButton("⏹️")

        start_button.clicked.connect(self.start_radio)
        stop_button.clicked.connect(self.stop_radio)

        hlayout.addWidget(start_button)
        hlayout.addWidget(stop_button)

        model = QFileSystemModel()

        model.setRootPath(QDir.currentPath())

        tree = QTreeView()

        tree.setModel(model)
        tree.setRootIndex(model.index(QDir.currentPath()))

        title = QLabel("ORBIT")

        progress = QProgressBar()

        progress.setRange(0, 100)
        progress.setValue(100)
        progress.setTextVisible(False)

        status = QLabel("Servidor parado")

        vlayout.addWidget(title)
        vlayout.addWidget(progress)
        vlayout.addWidget(status)

        vlayout.addStretch()

        vlayout.addLayout(hlayout)

        central.setLayout(vlayout)


    def open_script_menu(self):
        from app.ui.schedule.schedule_window import ScheduleWindow
        self.editor = ScheduleWindow(self.config)
        self.editor.show()

    def open_settings_menu(self):
        from app.ui.settings.settings_window import SettingsWindow
        self.settings = SettingsWindow(self.config)
        self.settings.show()

    def open_about(self):
        print("ORBIT Radio Automation")

    def start_radio(self):
        print("Rádio iniciado")

    def stop_radio(self):
        print("Rádio parado")