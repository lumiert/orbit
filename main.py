from PySide6.QtWidgets import QApplication
from qt_material import apply_stylesheet
from app.database.schema import init_db
from app.ui.main_window import MainWindow

config = {
    "database": {
        "path": "./data/orbit.db"
    }
}

init_db(config)

app = QApplication([])

apply_stylesheet(
    app,
    theme="dark_teal.xml"
)

window = MainWindow(config)

window.show()

app.exec()