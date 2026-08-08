from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QTabWidget,
)

from app.ui.schedule.pools.music_pool import MusicPool
from app.ui.schedule.pools.jingle_pool import JinglePool
from app.ui.schedule.pools.program_pool import ProgramPool
from app.ui.schedule.pools.overlay_pool import OverlayPool
from app.ui.schedule.pools.ad_pool import AdPool
from app.ui.schedule.pools.automix_pool import AutoMixPool
from app.ui.schedule.pools.autoad_pool import AutoAdPool


class SchedulePool(QWidget):

    def __init__(self, repository):
        super().__init__()

        self.repository = repository

        layout = QVBoxLayout()

        self.tabs = QTabWidget()


        self.music = MusicPool(repository)

        self.jingles = JinglePool(repository)

        self.programs = ProgramPool(repository)

        self.overlays = OverlayPool(repository)

        self.ads = AdPool(repository)

        self.automix = AutoMixPool()

        self.autoad = AutoAdPool()


        self.tabs.addTab(
            self.music,
            "Músicas"
        )

        self.tabs.addTab(
            self.jingles,
            "Vinhetas"
        )

        self.tabs.addTab(
            self.programs,
            "Programas"
        )

        self.tabs.addTab(
            self.overlays,
            "Overlays"
        )

        self.tabs.addTab(
            self.ads,
            "Comerciais"
        )

        self.tabs.addTab(
            self.automix,
            "Auto-mix"
        )

        self.tabs.addTab(
            self.autoad,
            "Auto-ad"
        )


        layout.addWidget(
            self.tabs
        )

        self.setLayout(
            layout
        )