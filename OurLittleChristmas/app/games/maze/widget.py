from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QVBoxLayout, QWidget

from app.games.common import GameBase, label
from app.games.maze.model import DIRS, maze_for
from app.widgets.shapes import draw_heart

KEYS = {Qt.Key_Up: "N", Qt.Key_W: "N", Qt.Key_Down: "S", Qt.Key_S: "S",
        Qt.Key_Left: "W", Qt.Key_A: "W", Qt.Key_Right: "E", Qt.Key_D: "E"}


class MazeBoard(QWidget):
    def __init__(self, maze, pal, on_goal, interactive=True, animate=True):
        super().__init__()
        self.maze, self.pal, self.on_goal = maze, pal, on_goal
        self.interactive, self.animate = interactive, animate
        self.pos = maze.start
        self.draw_pos = QPointF(*maze.start)
        self.won = False
        self._walk = []
        self.setMinimumSize(300, 300)
        if interactive:
            self.setFocusPolicy(Qt.StrongFocus)
            self.setMouseTracking(False)
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(90)
        self.anim.setEasingCurve(QEasingCurve.OutQuad)
        self.anim.valueChanged.connect(self._tween)
        self.walker = QTimer(self)
        self.walker.setInterval(70)
        self.walker.timeout.connect(self._walk_step)
        self._pulse = 0.0
        self.pulse_anim = QVariantAnimation(self)
        self.pulse_anim.setStartValue(0.0); self.pulse_anim.setEndValue(1.0)
        self.pulse_anim.setDuration(1400); self.pulse_anim.setLoopCount(-1)
        self.pulse_anim.valueChanged.connect(lambda v: (setattr(self, "_pulse", float(v)), self.update()))
        if animate and interactive:
            self.pulse_anim.start()

    def _tween(self, v):
        self.draw_pos = v
        self.update()

    # ---- ruch (jedyne miejsce zmiany pozycji: sprawdza ściany) ----
    def move(self, d) -> bool:
        if self.won:
            return False
        new = self.maze.step(self.pos, d)
        if new == self.pos:
            return False  # ściana
        old = self.pos
        self.pos = new
        if self.animate:
            self.anim.stop()
            self.anim.setStartValue(QPointF(*old))
            self.anim.setEndValue(QPointF(*new))
            self.anim.start()
        else:
            self.draw_pos = QPointF(*new)
            self.update()
        if self.pos == self.maze.goal:
            self.won = True
            self.walker.stop()
            QTimer.singleShot(600 if self.animate else 0, self.on_goal)
        return True

    def keyPressEvent(self, e):
        d = KEYS.get(e.key())
        if d and self.interactive:
            self._walk = []
            self.walker.stop()
            self.move(d)
        else:
            super().keyPressEvent(e)

    # ---- geometria ----
    def geom(self):
        side = min(self.width(), self.height()) - 24
        cs = side / max(self.maze.cols, self.maze.rows)
        w, h = cs * self.maze.cols, cs * self.maze.rows
        return (self.width() - w) / 2, (self.height() - h) / 2, cs

    def cell_at(self, pt):
        ox, oy, cs = self.geom()
        x, y = int((pt.x() - ox) // cs), int((pt.y() - oy) // cs)
        return (x, y) if 0 <= x < self.maze.cols and 0 <= y < self.maze.rows else None

    # ---- mysz: klik = serduszko idzie najkrótszą drogą; przeciąganie = krok po kroku ----
    def mousePressEvent(self, e):
        if not self.interactive or self.won:
            return
        self.setFocus()
        cell = self.cell_at(e.position())
        if cell and cell != self.pos:
            self._walk = self.maze.path(self.pos, cell)
            self.walker.start()

    def mouseMoveEvent(self, e):
        if not self.interactive or self.won or not (e.buttons() & Qt.LeftButton):
            return
        cell = self.cell_at(e.position())
        d = self.maze.direction_between(self.pos, cell) if cell else None
        if d:
            self._walk = []
            self.walker.stop()
            self.move(d)

    def _walk_step(self):
        if not self._walk or self.won:
            self.walker.stop()
            return
        nxt = self._walk.pop(0)
        d = self.maze.direction_between(self.pos, nxt)
        if not d or not self.move(d):
            self._walk = []
            self.walker.stop()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        ox, oy, cs = self.geom()
        m = self.maze
        p.setBrush(QColor(self.pal.bordo))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(ox - 6, oy - 6, cs * m.cols + 12, cs * m.rows + 12), 14, 14)
        pen = QPen(QColor(self.pal.cream), max(2.0, cs * 0.09), Qt.SolidLine, Qt.RoundCap)
        p.setPen(pen)
        for (x, y), opens in m.open.items():
            x0, y0 = ox + x * cs, oy + y * cs
            if "N" not in opens:
                p.drawLine(QPointF(x0, y0), QPointF(x0 + cs, y0))
            if "W" not in opens:
                p.drawLine(QPointF(x0, y0), QPointF(x0, y0 + cs))
            if y == m.rows - 1 and "S" not in opens:
                p.drawLine(QPointF(x0, y0 + cs), QPointF(x0 + cs, y0 + cs))
            if x == m.cols - 1 and "E" not in opens:
                p.drawLine(QPointF(x0 + cs, y0), QPointF(x0 + cs, y0 + cs))
        import math
        gx, gy = m.goal
        gs = cs * (0.62 + 0.08 * math.sin(self._pulse * 6.283))
        draw_heart(p, ox + (gx + 0.5) * cs, oy + (gy + 0.5) * cs, gs, QColor(self.pal.gold))
        px, py = self.draw_pos.x(), self.draw_pos.y()
        draw_heart(p, ox + (px + 0.5) * cs, oy + (py + 0.5) * cs, cs * 0.62, QColor(self.pal.rose))


class MazeWidget(GameBase):
    def __init__(self, cfg, ctx, session=None, day_id=None, parent=None):
        super().__init__(cfg, ctx, session, day_id, parent)
        lay = QVBoxLayout(self)
        lay.addWidget(label("Strzałki lub WASD — albo kliknij miejsce w labiryncie", 13, self.pal.rose, italic=True))
        self.board = MazeBoard(maze_for(cfg), self.pal, lambda: self.completed.emit(""),
                               animate=ctx.animations)
        lay.addWidget(self.board, 1)
        self.board.setFocus()
