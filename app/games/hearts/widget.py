import math
import random
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from app.games.common import GameBase, label, pill_style
from app.games.hearts.model import H, W, HeartsRun, active_spots, hit_radius
from app.games.hearts.scene import render_scene
from app.widgets.shapes import draw_heart, draw_sparkle


class HeartsProgress(QWidget):
    """Rząd małych serduszek: puste = jeszcze do znalezienia, pełne = znalezione."""
    def __init__(self, total, pal, parent=None):
        super().__init__(parent)
        self.total, self.found, self.pal = total, 0, pal
        self.setFixedHeight(30)
        self.setMinimumWidth(total * 26 + 8)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def set_found(self, n):
        self.found = n
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for i in range(self.total):
            x = 16 + i * 26
            if i < self.found:
                draw_heart(p, x, 15, 18, QColor(self.pal.rose))
            else:
                p.setPen(QPen(QColor(self.pal.rose), 1.6))
                p.setBrush(QColor(self.pal.rose).lighter(185))
                from app.widgets.shapes import heart_path
                p.drawPath(heart_path(x, 15, 18))


class SceneView(QWidget):
    """Obrazek z ukrytymi serduszkami. Klik = szukanie; znalezione serduszka zaczynają się świecić."""
    found = Signal(str)
    missed = Signal()

    def __init__(self, run, pal, animate=True, reveal=False, parent=None):
        super().__init__(parent)
        self.run, self.pal, self.animate, self.reveal = run, pal, animate, reveal
        self.pixmap = render_scene([s["id"] for s in run.spots])
        self.effects = []  # {"kind", "x", "y", "t0", "dur"}
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)
        self.setMinimumSize(360, 228)
        if not reveal:
            self.setCursor(Qt.PointingHandCursor)

    def set_run(self, run):
        self.run = run
        self.pixmap = render_scene([s["id"] for s in run.spots])
        self.update()

    # ---- współrzędne ----
    def area(self) -> QRectF:
        w, h = self.width() - 12, self.height() - 12
        ratio = W / H
        aw, ah = (w, w / ratio) if w / ratio <= h else (h * ratio, h)
        return QRectF((self.width() - aw) / 2, (self.height() - ah) / 2, aw, ah)

    def to_widget(self, x, y) -> QPointF:
        a = self.area()
        return QPointF(a.left() + x * a.width() / W, a.top() + y * a.height() / H)

    def to_logical(self, pt):
        a = self.area()
        if not a.contains(pt):
            return None
        return (pt.x() - a.left()) * W / a.width(), (pt.y() - a.top()) * H / a.height()

    # ---- akcje ----
    def handle_click(self, x, y):
        spot = self.run.click(x, y)
        if spot:
            self._add("pop", spot["x"], spot["y"], 700)
            self.found.emit(spot["id"])
        else:
            self._add("ripple", x, y, 550)
            self.missed.emit()
        self.update()
        return spot

    def show_hint(self, spot, ms=2400):
        self._add("hint", spot["x"], spot["y"], ms)

    def _add(self, kind, x, y, dur):
        if kind != "hint" and not self.animate:
            return
        self.effects.append({"kind": kind, "x": x, "y": y, "t0": time.monotonic(), "dur": dur / 1000.0})
        self._timer.start()

    def _tick(self):
        now = time.monotonic()
        self.effects = [e for e in self.effects if now - e["t0"] < e["dur"]]
        if not self.effects:
            self._timer.stop()
        self.update()

    def mousePressEvent(self, e):
        if self.reveal or e.button() != Qt.LeftButton:
            return
        pos = self.to_logical(e.position())
        if pos:
            self.handle_click(*pos)

    # ---- rysowanie ----
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        a = self.area()
        sc = a.width() / W
        p.setPen(QPen(QColor(self.pal.gold), 3))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(a.adjusted(-2, -2, 2, 2), 10, 10)
        from PySide6.QtGui import QPainterPath
        clip = QPainterPath()
        clip.addRoundedRect(a, 8, 8)
        p.save()
        p.setClipPath(clip)
        p.drawPixmap(a, self.pixmap, QRectF(self.pixmap.rect()))
        p.restore()
        now = time.monotonic()
        for s in self.run.spots:
            c = self.to_widget(s["x"], s["y"])
            r = s["size"] * sc
            if s["id"] in self.run.found:  # znalezione: złota poświata + wyraźne serduszko
                pulse = 0.5 + 0.5 * math.sin(now * 3 + s["x"]) if self.animate else 0.5
                glow = QRadialGradient(c, r * 2.4)
                g0 = QColor(self.pal.gold); g0.setAlpha(int(150 + 60 * pulse))
                g1 = QColor(self.pal.gold); g1.setAlpha(0)
                glow.setColorAt(0, g0); glow.setColorAt(1, g1)
                p.setPen(Qt.NoPen); p.setBrush(glow)
                p.drawEllipse(c, r * 2.4, r * 2.4)
                draw_heart(p, c.x(), c.y(), r * 1.25, QColor(self.pal.rose))
                p.setBrush(QColor(255, 255, 255, 140))
                p.drawEllipse(QPointF(c.x() - r * 0.2, c.y() - r * 0.22), r * 0.09, r * 0.06)
            elif self.reveal:  # podgląd dla administratora: złote kółka w kryjówkach
                p.setPen(QPen(QColor("#FFD54A"), 2.5, Qt.DashLine))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(c, hit_radius(s) * sc, hit_radius(s) * sc)
        for fx in self.effects:
            k = (now - fx["t0"]) / fx["dur"]
            c = self.to_widget(fx["x"], fx["y"])
            if fx["kind"] == "ripple":
                col = QColor(255, 255, 255, int(200 * (1 - k)))
                p.setPen(QPen(col, 2.5)); p.setBrush(Qt.NoBrush)
                p.drawEllipse(c, 6 + 38 * k * sc * 1.4, 6 + 38 * k * sc * 1.4)
            elif fx["kind"] == "pop":
                col = QColor(self.pal.rose); col.setAlphaF(max(0.0, 1 - k))
                draw_heart(p, c.x(), c.y() - 60 * k * sc, (18 + 56 * k) * sc * 1.2, col)
                for j in range(6):
                    ang = j * math.pi / 3 + k
                    draw_sparkle(p, c.x() + math.cos(ang) * 50 * k * sc, c.y() + math.sin(ang) * 50 * k * sc,
                                 7 * (1 - k) + 1, QColor(255, 235, 170, int(230 * (1 - k))))
            else:  # hint: pulsujący złoty pierścień
                pulse = 0.5 + 0.5 * math.sin(k * 14)
                col = QColor("#FFD54A"); col.setAlpha(int(110 + 120 * pulse))
                p.setPen(QPen(col, 4)); p.setBrush(Qt.NoBrush)
                rr = (34 + 10 * pulse) * sc * 1.3
                p.drawEllipse(c, rr, rr)
                draw_sparkle(p, c.x() + rr * 0.8, c.y() - rr * 0.8, 8 * sc + 3, QColor(255, 244, 205, 230))


class HeartsWidget(GameBase):
    def __init__(self, cfg, ctx, session=None, day_id=None, parent=None, rng=None):
        super().__init__(cfg, ctx, session, day_id, parent)
        self.rng = rng or random.Random()
        spots = active_spots(cfg.get("count", 10), cfg.get("seed", 5))
        saved = session.hearts_found(day_id) if (session is not None and day_id is not None) else []
        self.run = HeartsRun(spots, saved)
        self.hints_left = max(0, int(cfg.get("hints", 3)))
        self._finished = False
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        self.counter = label("", 17, self.pal.bordo, bold=True, align=Qt.AlignLeft)
        self.progress = HeartsProgress(self.run.total, self.pal)
        self.hint_btn = QPushButton()
        self.hint_btn.setCursor(Qt.PointingHandCursor)
        self.hint_btn.setStyleSheet(pill_style(self.pal, outline=True))
        self.hint_btn.clicked.connect(self.use_hint)
        top.addWidget(self.counter)
        top.addWidget(self.progress)
        top.addStretch(1)
        top.addWidget(self.hint_btn)
        lay.addLayout(top)
        self.view = SceneView(self.run, self.pal, ctx.animations)
        self.view.found.connect(self._on_found)
        lay.addWidget(self.view, 1)
        self._refresh_hud()
        if self.run.complete:  # wszystkie znalezione przy poprzednim podejściu, a nagroda jeszcze nie odebrana
            QTimer.singleShot(0, self._finish)

    def _refresh_hud(self):
        self.counter.setText(f"Znalezione: {len(self.run.found)} z {self.run.total}")
        self.progress.set_found(len(self.run.found))
        self.hint_btn.setText(f"Podpowiedź ({self.hints_left})")
        self.hint_btn.setEnabled(self.hints_left > 0 and not self.run.complete)

    def use_hint(self):
        if self.hints_left <= 0 or self.run.complete:
            return None
        spot = self.run.pick_hint(self.rng)
        if spot:
            self.hints_left -= 1
            self.view.show_hint(spot)
            self._refresh_hud()
        return spot

    def _on_found(self, spot_id):
        if self.session is not None and self.day_id is not None:
            self.session.set_hearts_found(self.day_id, list(self.run.found))  # zapis od razu: postęp nie zginie
        self._refresh_hud()
        if self.run.complete:
            QTimer.singleShot(950 if self.ctx.animations else 0, self._finish)

    def _finish(self):
        if not self._finished:
            self._finished = True
            self.completed.emit(f"Znalezione serduszka: {self.run.total} z {self.run.total}")
