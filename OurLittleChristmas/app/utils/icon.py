"""Ikona aplikacji rysowana programowo (serce w złotym kółku na bordowym tle)."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPen, QPixmap

from app.widgets.shapes import draw_heart, draw_snowflake, draw_sparkle


def make_icon_pixmap(size=512) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    s = size
    g = QLinearGradient(0, 0, 0, s)
    g.setColorAt(0, QColor("#8A2D4C"))
    g.setColorAt(1, QColor("#4A1428"))
    p.setPen(Qt.NoPen)
    p.setBrush(g)
    p.drawRoundedRect(QRectF(s * 0.04, s * 0.04, s * 0.92, s * 0.92), s * 0.22, s * 0.22)
    p.setPen(QPen(QColor("#D8B875"), s * 0.03))
    p.setBrush(QColor(255, 245, 233, 28))
    p.drawEllipse(QRectF(s * 0.17, s * 0.17, s * 0.66, s * 0.66))
    draw_heart(p, s / 2, s * 0.52, s * 0.42, QColor("#E58AA0"))
    draw_heart(p, s / 2, s * 0.5, s * 0.34, QColor("#C95D78"))
    draw_sparkle(p, s * 0.74, s * 0.28, s * 0.07, QColor("#FFF1C9"))
    draw_snowflake(p, s * 0.25, s * 0.74, s * 0.05, QColor(255, 255, 255, 200), s * 0.008)
    p.end()
    return pm


def make_app_icon() -> QIcon:
    icon = QIcon()
    for size in (16, 32, 64, 128, 256, 512):
        icon.addPixmap(make_icon_pixmap(size))
    return icon
