"""Okno nagrody. Zastępuje tymczasowy widok z etapu 2."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QLinearGradient, QPainter
from PySide6.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout

from app.widgets.decor import OrnamentDivider, fade_in, paint_soft_background
from app.widgets.reward_view import Ctx, RewardView


class RewardDialog(QDialog):
    def __init__(self, session, blocks, palette, title, subtitle="", mark_day=None, parent=None, description=""):
        super().__init__(parent)
        self.pal = palette
        self.setWindowTitle(title)
        self.setMinimumSize(520, 480)
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, True)  # przycisk powiększania okna
        self.setSizeGripEnabled(True)
        screen = (parent.screen() if parent else None) or QGuiApplication.primaryScreen()
        avail = screen.availableGeometry()
        self.resize(min(900, int(avail.width() * 0.9)), min(860, int(avail.height() * 0.9)))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 18, 0, 16)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setAlignment(Qt.AlignCenter)
            sub.setStyleSheet(f"color:{palette.rose};font:italic 15px Georgia;background:transparent;")
            lay.addWidget(sub)
        head = QLabel(title)
        head.setAlignment(Qt.AlignCenter)
        head.setWordWrap(True)
        head.setStyleSheet(f"color:{palette.bordo};font:bold 30px Georgia;background:transparent;padding:0 24px;")
        lay.addWidget(head)
        lay.addWidget(OrnamentDivider(palette))
        if description:
            desc = QLabel(description)
            desc.setAlignment(Qt.AlignCenter)
            desc.setWordWrap(True)
            desc.setStyleSheet(f"color:{palette.rose};font:italic 16px Georgia;background:transparent;padding:0 30px;")
            lay.addWidget(desc)
        ctx = Ctx(session.media, palette, session.store.settings.get("animations", True))
        self.view = RewardView(blocks, ctx)
        lay.addWidget(self.view, 1)
        close = QPushButton("Zamknij")
        close.setCursor(Qt.PointingHandCursor)
        close.setStyleSheet(f"background:{palette.rose};color:{palette.cream};border-radius:18px;"
                            "padding:9px 34px;font-size:16px;")
        close.clicked.connect(self.accept)
        lay.addWidget(close, alignment=Qt.AlignCenter)
        if mark_day is not None:
            session.mark_opened(mark_day)

    def showEvent(self, e):
        super().showEvent(e)
        if not getattr(self, "_faded", False):
            self._faded = True
            fade_in(self)

    def paintEvent(self, e):
        p = QPainter(self)
        paint_soft_background(p, self.rect(), self.pal)

    def done(self, result):
        self.view.stop_media()
        super().done(result)
