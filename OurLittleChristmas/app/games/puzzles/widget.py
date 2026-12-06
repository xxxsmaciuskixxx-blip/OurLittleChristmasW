from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from app.games.common import GameBase, label, pill_style
from app.games.puzzles.model import PuzzleModel, side_for
from app.widgets.shapes import draw_heart


def fallback_pixmap(pal) -> QPixmap:
    """Obrazek zastępczy, gdy administrator nie wybrał zdjęcia."""
    pm = QPixmap(900, 600)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, 900, 600)
    g.setColorAt(0, QColor(pal.rose))
    g.setColorAt(1, QColor(pal.bordo))
    p.fillRect(0, 0, 900, 600, g)
    for x, y, s, a in ((250, 230, 220, 200), (560, 330, 300, 230), (420, 480, 120, 160), (700, 130, 110, 170)):
        draw_heart(p, x, y, s, QColor(255, 255, 255, a))
    f = QFont("Georgia"); f.setPixelSize(54); f.setItalic(True)
    p.setFont(f); p.setPen(QColor(pal.cream))
    p.drawText(QRectF(0, 500, 900, 80), Qt.AlignCenter, "Nasze zdjęcie")
    p.end()
    return pm


class PuzzleBoard(QWidget):
    def __init__(self, model, pixmap, pal, on_move):
        super().__init__()
        self.model, self.pm, self.pal, self.on_move = model, pixmap, pal, on_move
        self.selected = None
        self.show_ref = False
        self._press = None
        self.setMinimumSize(300, 220)
        self.setMouseTracking(True)

    def area(self) -> QRectF:
        w, h = self.width() - 20, self.height() - 20
        ratio = self.pm.width() / self.pm.height()
        aw, ah = (w, w / ratio) if w / ratio <= h else (h * ratio, h)
        return QRectF((self.width() - aw) / 2, (self.height() - ah) / 2, aw, ah)

    def cell_rect(self, pos) -> QRectF:
        a, s = self.area(), self.model.side
        cw, ch = a.width() / s, a.height() / s
        return QRectF(a.left() + (pos % s) * cw, a.top() + (pos // s) * ch, cw, ch)

    def cell_at(self, pt):
        a, s = self.area(), self.model.side
        if not a.contains(pt):
            return None
        return int((pt.y() - a.top()) // (a.height() / s)) * s + int((pt.x() - a.left()) // (a.width() / s))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        a, s = self.area(), self.model.side
        if self.show_ref:
            p.drawPixmap(a, self.pm, QRectF(self.pm.rect()))
            return
        pw, ph = self.pm.width() / s, self.pm.height() / s
        for pos in range(self.model.n):
            pid = self.model.board[pos]
            src = QRectF((pid % s) * pw, (pid // s) * ph, pw, ph)
            r = self.cell_rect(pos).adjusted(1, 1, -1, -1)
            p.drawPixmap(r, self.pm, src)
            ok = pid == pos
            pen = QPen(QColor(self.pal.gold) if ok else QColor(255, 255, 255, 170), 2 if ok else 1)
            p.setPen(pen); p.setBrush(Qt.NoBrush)
            p.drawRect(r)
        if self.selected is not None:
            p.setPen(QPen(QColor(self.pal.rose), 5))
            p.setBrush(QColor(201, 93, 120, 60))
            p.drawRect(self.cell_rect(self.selected).adjusted(2, 2, -2, -2))

    def mousePressEvent(self, e):
        self._press = self.cell_at(e.position())

    def mouseReleaseEvent(self, e):
        rel, press = self.cell_at(e.position()), self._press
        self._press = None
        if rel is None or press is None or self.show_ref:
            return
        if rel != press:  # przeciągnięcie jednego kawałka na drugi
            self.selected = None
            self.model.swap(press, rel)
        elif self.selected is None:
            self.selected = rel
        elif self.selected == rel:
            self.selected = None
        else:
            self.model.swap(self.selected, rel)
            self.selected = None
        self.update()
        self.on_move()


class PuzzleWidget(GameBase):
    def __init__(self, cfg, ctx, session=None, day_id=None, parent=None):
        super().__init__(cfg, ctx, session, day_id, parent)
        pm = ctx.pixmap(cfg.get("photo")) or fallback_pixmap(self.pal)
        self.model = PuzzleModel(side_for(cfg.get("pieces", 9)))
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        self.info = label("", 15, self.pal.bordo, align=Qt.AlignLeft)
        self.ref = QPushButton("Pokaż zdjęcie (przytrzymaj)")
        self.ref.setStyleSheet(pill_style(self.pal, outline=True))
        self.ref.pressed.connect(lambda: self._ref(True))
        self.ref.released.connect(lambda: self._ref(False))
        top.addWidget(self.info, 1)
        top.addWidget(self.ref)
        lay.addLayout(top)
        self.board = PuzzleBoard(self.model, pm, self.pal, self._moved)
        lay.addWidget(self.board, 1)
        self._update_info()

    def _ref(self, on):
        self.board.show_ref = on
        self.board.update()

    def _update_info(self):
        self.info.setText(f"Ruchy: {self.model.moves}   Na miejscu: {self.model.correct_count()} / {self.model.n}")

    def _moved(self):
        self._update_info()
        if self.model.is_solved():
            self.board.update()
            self.completed.emit(f"Ruchy: {self.model.moves}")
