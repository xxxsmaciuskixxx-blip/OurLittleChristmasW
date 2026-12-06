"""Warstwa dekoracyjna: śnieg w kilku warstwach, miękkie światła (bokeh), błyski i girlanda ze światełkami."""
import math
import random

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

from app.widgets.shapes import draw_sparkle

BULB_COLORS = ["#FFD98A", "#FFB3C1", "#FFF1C9", "#F7A8B8", "#FFC27A"]
BOKEH_COLORS = ["#D8B875", "#C95D78", "#F4DDE2", "#E58AA0"]


def _bezier(p0, p1, p2, t):
    a = (1 - t) ** 2
    b = 2 * (1 - t) * t
    c = t ** 2
    return QPointF(a * p0.x() + b * p1.x() + c * p2.x(), a * p0.y() + b * p1.y() + c * p2.y())


class AmbientLayer(QWidget):
    def __init__(self, parent=None, animations=True):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self._flakes, self._bokeh, self._sparks = [], [], []
        self._t = 0.0
        self._animations = animations
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._step)
        if animations:
            self._timer.start()

    def set_animations(self, enabled: bool):
        self._animations = enabled
        if enabled:
            self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def _populate(self):
        w, h = max(self.width(), 1), max(self.height(), 1)
        area = w * h
        layers = (  # (udział, promień, prędkość, jasność) — daleka, średnia, bliska warstwa
            (0.50, (1.0, 1.9), (0.35, 0.7), (70, 130)),
            (0.35, (1.9, 3.2), (0.8, 1.4), (120, 200)),
            (0.15, (3.2, 5.2), (1.5, 2.3), (150, 230)),
        )
        total = int(min(190, max(50, area / 8000)))
        self._flakes = []
        for share, rr, vv, aa in layers:
            for _ in range(int(total * share)):
                self._flakes.append({
                    "x": random.uniform(0, w), "y": random.uniform(0, h), "r": random.uniform(*rr),
                    "v": random.uniform(*vv), "ph": random.uniform(0, 6.28), "a": random.randint(*aa)})
        self._bokeh = [{"x": random.uniform(0, w), "y": random.uniform(0, h), "r": random.uniform(28, 80),
                        "c": random.choice(BOKEH_COLORS), "a": random.uniform(0.05, 0.12),
                        "ph": random.uniform(0, 6.28), "sp": random.uniform(0.15, 0.4)}
                       for _ in range(max(5, int(area / 90000)))]
        self._sparks = [{"x": random.uniform(0.05, 0.95) * w, "y": random.uniform(0.12, 0.95) * h,
                         "r": random.uniform(4, 9), "ph": random.uniform(0, 6.28), "sp": random.uniform(1.2, 2.6)}
                        for _ in range(max(4, int(area / 120000)))]

    def resizeEvent(self, event):
        self._populate()
        super().resizeEvent(event)

    def _step(self):
        self._t += 0.033
        w, h = self.width(), self.height()
        for f in self._flakes:
            f["y"] += f["v"]
            f["x"] += math.sin(self._t * 1.1 + f["ph"]) * (0.25 + f["r"] * 0.1)
            if f["y"] > h + 6:
                f["y"] = -6
                f["x"] = random.uniform(0, w)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self._animations:
            self._paint_bokeh(p)
        self._paint_garland(p)
        if self._animations:
            self._paint_sparkles(p)
            self._paint_snow(p)

    def _paint_bokeh(self, p):
        p.setPen(Qt.NoPen)
        for b in self._bokeh:
            x = b["x"] + math.sin(self._t * b["sp"] + b["ph"]) * 26
            y = b["y"] + math.cos(self._t * b["sp"] * 0.8 + b["ph"]) * 18
            glow = QRadialGradient(QPointF(x, y), b["r"])
            c0 = QColor(b["c"]); c0.setAlphaF(b["a"] * (0.7 + 0.3 * math.sin(self._t + b["ph"])))
            c1 = QColor(b["c"]); c1.setAlphaF(0)
            glow.setColorAt(0, c0); glow.setColorAt(1, c1)
            p.setBrush(glow)
            p.drawEllipse(QPointF(x, y), b["r"], b["r"])

    def _paint_sparkles(self, p):
        for s in self._sparks:
            k = max(0.0, math.sin(self._t * s["sp"] + s["ph"]))
            if k > 0.05:
                c = QColor("#FFF1C9"); c.setAlphaF(0.85 * k)
                draw_sparkle(p, s["x"], s["y"], s["r"] * (0.5 + 0.5 * k), c)

    def _paint_snow(self, p):
        p.setPen(Qt.NoPen)
        for f in self._flakes:
            if f["r"] > 3.2:  # bliskie płatki: miękkie, rozmyte brzegi
                g = QRadialGradient(QPointF(f["x"], f["y"]), f["r"] * 1.4)
                g.setColorAt(0, QColor(255, 255, 255, f["a"])); g.setColorAt(1, QColor(255, 255, 255, 0))
                p.setBrush(g)
                p.drawEllipse(QPointF(f["x"], f["y"]), f["r"] * 1.4, f["r"] * 1.4)
            else:
                p.setBrush(QColor(255, 255, 255, f["a"]))
                p.drawEllipse(QPointF(f["x"], f["y"]), f["r"], f["r"])

    def _paint_garland(self, p):
        w = self.width()
        seg = 150
        wire = QPen(QColor(35, 8, 18, 190))
        wire.setWidthF(1.7)
        p.setPen(wire)
        p.setBrush(Qt.NoBrush)
        bulbs = []
        n = int(w / seg) + 2
        for i in range(n):
            a = QPointF(i * seg - 20, 4 + (3 if i % 2 else 0))
            b = QPointF((i + 1) * seg - 20, 4 + (3 if (i + 1) % 2 else 0))
            ctrl = QPointF((a.x() + b.x()) / 2, max(a.y(), b.y()) + 30)
            path = QPainterPath(a)
            path.quadTo(ctrl, b)
            p.drawPath(path)
            for t in (0.2, 0.4, 0.6, 0.8):
                bulbs.append(_bezier(a, ctrl, b, t))
        for i, pt in enumerate(bulbs):
            twinkle = 0.65 + 0.35 * math.sin(self._t * 2.2 + i * 1.3) if self._animations else 0.9
            color = QColor(BULB_COLORS[i % len(BULB_COLORS)])
            cy = pt.y() + 9
            glow = QRadialGradient(QPointF(pt.x(), cy), 26)
            c0 = QColor(color); c0.setAlphaF(0.6 * twinkle)
            c1 = QColor(color); c1.setAlphaF(0)
            glow.setColorAt(0, c0); glow.setColorAt(1, c1)
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawEllipse(QPointF(pt.x(), cy), 26, 26)
            p.setBrush(QColor("#8A6A2E"))  # oprawka
            p.drawRoundedRect(pt.x() - 2.6, pt.y() - 1, 5.2, 6, 1.5, 1.5)
            bulb = QColor(color); bulb.setAlphaF(0.6 + 0.4 * twinkle)
            p.setBrush(bulb)
            p.drawEllipse(QPointF(pt.x(), pt.y() + 10), 4.6, 6.2)
            p.setBrush(QColor(255, 255, 255, int(150 * twinkle)))
            p.drawEllipse(QPointF(pt.x() - 1.4, pt.y() + 8), 1.3, 1.9)
