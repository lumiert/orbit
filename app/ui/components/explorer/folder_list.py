from pathlib import Path

from PySide6.QtWidgets import QListWidget
from PySide6.QtCore import Signal


class FolderList(QListWidget):

    folder_selected = Signal(Path)

    def __init__(self, path):
        super().__init__()

        if path:
            self.root_path = Path(path)
        else:
            self.root_path = Path(".")

        self.itemClicked.connect(self.on_folder_clicked)

        self.load_folders()


    def load_folders(self):

        self.clear()

        if not self.root_path.exists():
            return

        for folder in sorted(self.root_path.iterdir()):

            if folder.is_dir():
                self.addItem(folder.name)


    def on_folder_clicked(self, item):

        folder_path = self.root_path / item.text()

        self.folder_selected.emit(folder_path)