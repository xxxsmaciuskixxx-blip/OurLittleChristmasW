"""Wspólne elementy gier: baza widgetu gry i okno gry z ekranem sukcesu."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter
from PySide6.QtWidgets import (QDialog, QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from app.models.defaults import GAMES
from app.widgets.decor import HeartsBurst, OrnamentDivider, fade_in, paint_soft_background


def pill_style(pal, big=False, outline=False):
    pad = "12px 30px" if big else "8px 20px"
    size = 18 if big else 15
    if outline:
        return (f"QPushButton{{background:transparent;color:{pal.bordo};border:2px solid {pal.rose};"
                f"border-radius:18px;padding:{pad};font:{size}px Georgia;}}"
                f"QPushButton:hover{{background:{pal.light_rose};}}")
    return (f"QPushButton{{background:{pal.rose};color:{pal.cream};border:2px solid {pal.gold};"
            f"border-radius:18px;padding:{pad};font:bold {size}px Georgia;}}"
            f"QPushButton:hover{{background:#B04A66;}}QPushButton:disabled{{background:#d9b8c1;border-color:#e7d3d8;}}")


def label(text, size, color, bold=False, italic=False, align=Qt.AlignCenter):
    lab = QLabel(text)
    lab.setWordWrap(True)
    lab.setAlignment(align)
    f = QFont("Georgia")
    f.setPixelSize(size)
    f.setBold(bold)
    f.setItalic(italic)
    lab.setFont(f)
    lab.setStyleSheet(f"color:{color};background:transparent;")
    return lab


class GameBase(QWidget):
    """Każda gra dostaje konfigurację i kontekst, a po wygranej emituje completed(dodatkowy_tekst)."""
    completed = Signal(str)

    def __init__(self, cfg, ctx, session=None, day_id=None, parent=None):
        super().__init__(parent)
        self.cfg, self.ctx, self.session, self.day_id = cfg, ctx, session, day_id
        self.pal = ctx.pal


class GameDialog(QDialog):
    """Okno gry. Wynik: Accepted = gra ukończona (można odebrać nagrodę), Rejected = zamknięto bez ukończenia."""

    def __init__(self, session, game_id, cfg, palette, day_id=None, parent=None, preview=False):
        super().__init__(parent)
        from app.games.registry import create_game
        from app.widgets.reward_view import Ctx
        self.pal = palette
        self.game_id, self.cfg, self.preview = game_id, cfg, preview
        title = GAMES.get(game_id, "Gra")
        self.setWindowTitle(title + (" (podgląd)" if preview else ""))
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, True)
        self.resize(900, 780)
        self.setMinimumSize(560, 520)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 18, 24, 16)
        lay.addWidget(label(title, 30, palette.bordo, bold=True))
        lay.addWidget(OrnamentDivider(palette))
        intro = cfg.get("intro", "")
        if intro:
            lay.addWidget(label(intro, 16, palette.rose, italic=True))
        ctx = Ctx(session.media, palette, session.store.settings.get("animations", True))
        self.stack = QStackedWidget()
        self.game = create_game(game_id, cfg, ctx, session, None if preview else day_id)
        self.stack.addWidget(self.game)
        self.success = QWidget()
        sl = QVBoxLayout(self.success)
        sl.addStretch(1)
        sl.addWidget(label("❤", 70, palette.rose))
        self.success_msg = label("", 26, palette.bordo, bold=True)
        self.success_extra = label("", 20, palette.rose, italic=True)
        sl.addWidget(self.success_msg)
        sl.addWidget(self.success_extra)
        claim = QPushButton("Odbierz nagrodę ❤")
        claim.setCursor(Qt.PointingHandCursor)
        claim.setStyleSheet(pill_style(palette, big=True))
        claim.clicked.connect(self.accept)
        sl.addWidget(claim, alignment=Qt.AlignCenter)
        sl.addStretch(1)
        self.stack.addWidget(self.success)
        lay.addWidget(self.stack, 1)
        self.close_btn = QPushButton("Zamknij")
        self.close_btn.setStyleSheet(pill_style(palette, outline=True))
        self.close_btn.clicked.connect(self.reject)
        lay.addWidget(self.close_btn, alignment=Qt.AlignCenter)
        self.game.completed.connect(self._on_completed)
        self.finished_ok = False
        self.animations = session.store.settings.get("animations", True)
        self.burst = HeartsBurst(palette, self)
        self.burst.hide()

    def _on_completed(self, extra=""):
        self.finished_ok = True
        self.success_msg.setText(self.cfg.get("success_message") or "Brawo!")
        self.success_extra.setText(extra)
        self.success_extra.setVisible(bool(extra))
        self.stack.setCurrentWidget(self.success)
        self.close_btn.hide()
        if self.animations:
            self.burst.setGeometry(self.rect())
            self.burst.start()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.burst.setGeometry(self.rect())

    def showEvent(self, e):
        super().showEvent(e)
        if not getattr(self, "_faded", False):
            self._faded = True
            fade_in(self)

    def paintEvent(self, e):
        p = QPainter(self)
        paint_soft_background(p, self.rect(), self.pal)
