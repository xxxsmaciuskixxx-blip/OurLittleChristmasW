"""Rysowane ozdoby (serca, kokardki, koperty, prezenty) — bez zewnętrznych grafik."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen


def heart_path(cx: float, cy: float, size: float) -> QPainterPath:
    s = size / 2
    p = QPainterPath()
    p.moveTo(cx, cy + s * 0.9)
    p.cubicTo(cx - s * 1.6, cy - s * 0.1, cx - s * 0.7, cy - s * 1.1, cx, cy - s * 0.35)
    p.cubicTo(cx + s * 0.7, cy - s * 1.1, cx + s * 1.6, cy - s * 0.1, cx, cy + s * 0.9)
    return p


def draw_heart(p, cx, cy, size, color):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawPath(heart_path(cx, cy, size))


def draw_bow(p, cx, cy, w, color):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    for sign in (-1, 1):
        path = QPainterPath()
        path.moveTo(cx, cy)
        path.cubicTo(cx + sign * w * 0.9, cy - w * 0.8, cx + sign * w * 1.2, cy + w * 0.5, cx, cy)
        p.drawPath(path)
    p.drawEllipse(QPointF(cx, cy), w * 0.16, w * 0.16)


def draw_ribbon_cross(p, rect: QRectF, color):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    bw = rect.width() * 0.13
    p.drawRect(QRectF(rect.center().x() - bw / 2, rect.top(), bw, rect.height()))
    p.drawRect(QRectF(rect.left(), rect.center().y() - bw / 2, rect.width(), bw))
    draw_bow(p, rect.center().x(), rect.top() + rect.height() * 0.12, rect.width() * 0.2, color)


def draw_envelope_lines(p, rect: QRectF, color):
    pen = QPen(QColor(color))
    pen.setWidthF(max(1.2, rect.width() * 0.015))
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    c = QPointF(rect.center().x(), rect.top() + rect.height() * 0.55)
    p.drawLine(rect.topLeft() + QPointF(4, 4), c)
    p.drawLine(rect.topRight() + QPointF(-4, 4), c)
    p.drawLine(rect.bottomLeft() + QPointF(4, -4), QPointF(rect.left() + rect.width() * 0.4, rect.center().y() + 4))
    p.drawLine(rect.bottomRight() + QPointF(-4, -4), QPointF(rect.right() - rect.width() * 0.4, rect.center().y() + 4))


def draw_lock(p, cx, cy, size, color):
    c = QColor(color)
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    w, h = size, size * 0.75
    p.drawRoundedRect(QRectF(cx - w / 2, cy - h / 2 + size * 0.2, w, h), size * 0.15, size * 0.15)
    pen = QPen(c)
    pen.setWidthF(max(1.5, size * 0.16))
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(cx - w * 0.3, cy - h * 0.75, w * 0.6, h * 0.9), 0, 180 * 16)


def sparkle_path(cx, cy, r) -> QPainterPath:
    p = QPainterPath()
    p.moveTo(cx, cy - r)
    p.quadTo(cx, cy, cx + r, cy)
    p.quadTo(cx, cy, cx, cy + r)
    p.quadTo(cx, cy, cx - r, cy)
    p.quadTo(cx, cy, cx, cy - r)
    return p


def draw_sparkle(p, cx, cy, r, color):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawPath(sparkle_path(cx, cy, r))


def draw_snowflake(p, cx, cy, r, color, width=1.4):
    import math
    pen = QPen(QColor(color))
    pen.setWidthF(width)
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    for k in range(3):
        a = math.pi * k / 3
        dx, dy = math.cos(a) * r, math.sin(a) * r
        p.drawLine(QPointF(cx - dx, cy - dy), QPointF(cx + dx, cy + dy))
        for s in (-1, 1):  # małe gałązki
            bx, by = cx + s * dx * 0.55, cy + s * dy * 0.55
            for t in (-1, 1):
                a2 = a + t * 0.9
                p.drawLine(QPointF(bx, by), QPointF(bx + s * math.cos(a2) * r * 0.28, by + s * math.sin(a2) * r * 0.28))
