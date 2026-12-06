"""Płyta winylowa z ramieniem gramofonu i unoszącymi się nutami (animacja „gra piosenka”)."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import (QColor, QConicalGradient, QFont, QLinearGradient, QPainter, QPainterPath, QPen,
                           QRadialGradient)
from PySide6.QtWidgets import QWidget

from app.widgets.shapes import draw_heart


def _note(p, x, y, size, color):
    p.setPen(Qt.NoPen)
    p.setBrush(color)
    p.drawEllipse(QPointF(x, y), size * 0.42, size * 0.3)
    stem = QPen(color, max(1.4, size * 0.09))
    p.setPen(stem)
    p.drawLine(QPointF(x + size * 0.38, y), QPointF(x + size * 0.38, y - size * 1.1))
    flag = QPainterPath(QPointF(x + size * 0.38, y - size * 1.1))
    flag.quadTo(x + size * 0.95, y - size * 0.9, x + size * 0.7, y - size * 0.45)
    p.setBrush(Qt.NoBrush)
    p.drawPath(flag)


class RecordWidget(QWidget):
    def __init__(self, pal, cover=None, animate=True, size=250, parent=None):
        super().__init__(parent)
        self.pal, self.cover, self.animate = pal, cover, animate
        self.t = 0.0  # 0..1, jeden pełny obrót
        self.setFixedSize(size, int(size * 0.96))
        self.anim = None
        if animate:
            self.anim = QVariantAnimation(self)
            self.anim.setStartValue(0.0)
            self.anim.setEndValue(1.0)
            self.anim.setDuration(3600)
            self.anim.setLoopCount(-1)
            self.anim.valueChanged.connect(self._tick)
            self.anim.start()

    def _tick(self, v):
        self.t = float(v)
        self.update()

    def rotation(self) -> float:
        return self.t * 360.0

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        w, h = self.width(), self.height()
        R = min(w, h) * 0.40
        cx, cy = w * 0.44, h * 0.50
        pal = self.pal
        # cień pod płytą
        p.setPen(Qt.NoPen)
        for i, a in enumerate((26, 18, 10)):
            p.setBrush(QColor(0, 0, 0, a))
            p.drawEllipse(QPointF(cx + 3, cy + 7 + i), R + 2 + i * 3, R + 2 + i * 3)
        p.save()
        p.translate(cx, cy)
        p.rotate(self.rotation())
        # czarny krążek
        disc = QRadialGradient(QPointF(0, 0), R)
        disc.setColorAt(0, QColor("#2a2a2e")); disc.setColorAt(0.5, QColor("#141416")); disc.setColorAt(1, QColor("#0a0a0b"))
        p.setBrush(disc)
        p.setPen(QPen(QColor(255, 255, 255, 30), 1))
        p.drawEllipse(QPointF(0, 0), R, R)
        # rowki
        p.setBrush(Qt.NoBrush)
        for k in range(14):
            rr = R * (0.40 + k * 0.042)
            p.setPen(QPen(QColor(255, 255, 255, 14 if k % 2 else 26), 1))
            p.drawEllipse(QPointF(0, 0), rr, rr)
        # odblask (obraca się razem z płytą)
        sheen = QConicalGradient(QPointF(0, 0), 35)
        for pos, a in ((0, 0), (0.06, 70), (0.12, 0), (0.5, 0), (0.56, 55), (0.62, 0), (1, 0)):
            sheen.setColorAt(pos, QColor(255, 255, 255, a))
        p.setPen(Qt.NoPen)
        p.setBrush(sheen)
        p.drawEllipse(QPointF(0, 0), R * 0.97, R * 0.97)
        # etykieta w środku: okładka albo różowa z sercem
        lr = R * 0.38
        path = QPainterPath()
        path.addEllipse(QPointF(0, 0), lr, lr)
        p.save()
        p.setClipPath(path)
        if self.cover is not None and not self.cover.isNull():
            side = int(lr * 2)
            sc = self.cover.scaled(side, side, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            p.drawPixmap(QPointF(-lr, -lr), sc, QRectF((sc.width() - side) / 2, (sc.height() - side) / 2, side, side))
        else:
            g = QLinearGradient(-lr, -lr, lr, lr)
            g.setColorAt(0, QColor(pal.rose)); g.setColorAt(1, QColor(pal.bordo))
            p.fillRect(QRectF(-lr, -lr, 2 * lr, 2 * lr), g)
            draw_heart(p, 0, -lr * 0.1, lr * 0.9, QColor(pal.cream))
            f = QFont("Georgia"); f.setPixelSize(max(8, int(lr * 0.2))); f.setItalic(True)
            p.setFont(f); p.setPen(QColor(pal.gold))
            p.drawText(QRectF(-lr, lr * 0.35, 2 * lr, lr * 0.5), Qt.AlignCenter, "dla Ciebie")
        p.restore()
        p.setPen(QPen(QColor(pal.gold), 2))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(0, 0), lr, lr)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(pal.cream))
        p.drawEllipse(QPointF(0, 0), R * 0.04, R * 0.04)
        p.restore()
        self._paint_arm(p, cx, cy, R)
        if self.animate:
            self._paint_notes(p, cx, cy, R)

    def _paint_arm(self, p, cx, cy, R):
        """Ramię gramofonu opuszczone na płytę, gdy gra; uniesione, gdy animacje są wyłączone."""
        pal = self.pal
        pivot = QPointF(cx + R * 1.08, cy - R * 0.78)
        needle = QPointF(cx + R * 0.30, cy - R * 0.42) if self.animate else QPointF(cx + R * 1.02, cy - R * 0.12)
        elbow = QPointF(pivot.x() - (pivot.x() - needle.x()) * 0.15, pivot.y() + (needle.y() - pivot.y()) * 0.8)
        pen = QPen(QColor(pal.gold), max(3.0, R * 0.04), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        p.setPen(QPen(QColor(0, 0, 0, 60), pen.widthF() + 1.5, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(pivot + QPointF(2, 3), elbow + QPointF(2, 3))
        p.setPen(pen)
        p.drawLine(pivot, elbow)
        p.drawLine(elbow, needle)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(pal.cream))
        p.drawEllipse(pivot, R * 0.09, R * 0.09)
        p.setBrush(QColor(pal.bordo))
        p.drawEllipse(pivot, R * 0.04, R * 0.04)
        p.setBrush(QColor("#E9E2D0"))  # główka z igłą
        p.drawRoundedRect(QRectF(needle.x() - R * 0.07, needle.y() - R * 0.035, R * 0.14, R * 0.09), 3, 3)

    def _paint_notes(self, p, cx, cy, R):
        for k in range(3):
            tt = (self.t + k / 3.0) % 1.0
            x = cx + R * 0.95 + math.sin(tt * 6.283 * 1.4 + k) * 9
            y = cy - R * 0.05 - tt * R * 0.95
            a = math.sin(tt * math.pi)
            c = QColor(self.pal.gold if k % 2 == 0 else self.pal.rose)
            c.setAlphaF(0.9 * a)
            _note(p, x, y, R * (0.13 + 0.05 * a), c)
