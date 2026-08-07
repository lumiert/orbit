from PySide6.QtWidgets import QApplication

from app.database.schema import init_db
from app.ui.main_window import MainWindow


config = {
    "database": {
        "path": "./data/orbit.db"
    }
}


init_db(config)


app = QApplication([])

window = MainWindow(config)

window.show()

app.exec()