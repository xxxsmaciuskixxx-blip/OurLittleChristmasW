"""Pojedyncze okienko kalendarza."""
import math

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from app.services.day_logic import DayState
from app.widgets.shapes import (draw_envelope_lines, draw_heart, draw_lock, draw_ribbon_cross,
                                draw_sparkle)

ACTIVE = (DayState.AVAILABLE, DayState.NEEDS_GAME)


class DayTile(QWidget):
    clicked = Signal(int)

    def __init__(self, day_id: int, palette, parent=None):
        super().__init__(parent)
        self.day_id = day_id
        self.p = palette
        self.state = DayState.CLOSED
        self.caption = ""
        self.today = False
        self._hover = 0.0
        self._phase = 0.0
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._on_hover)

    def set_info(self, state: DayState, caption: str, tooltip: str, today: bool = False):
        self.state, self.caption, self.today = state, caption, today
        self.setToolTip(tooltip)
        self.update()

    def tick(self, phase: float):
        """Wspólny zegar animacji ekranu głównego: odświeża tylko okienka, które się „świecą”."""
        self._phase = phase
        if self.state in ACTIVE:
            self.update()

    def _on_hover(self, v):
        self._hover = float(v)
        self.update()

    def _animate_to(self, target):
        self._anim.stop()
        self._anim.setStartValue(self._hover)
        self._anim.setEndValue(target)
        self._anim.start()

    def enterEvent(self, e):
        self._animate_to(1.0)

    def leaveEvent(self, e):
        self._animate_to(0.0)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit(self.day_id)

    def _colors(self):
        pal = self.p
        s = self.state
        if s == DayState.COMPLETED:
            return QColor(pal.cream), QColor(pal.light_rose), QColor(pal.gold), QColor(pal.rose)
        if s == DayState.AVAILABLE:
            return QColor("#D4688A"), QColor("#9E3A58"), QColor(pal.gold), QColor(pal.gold)
        if s == DayState.NEEDS_GAME:
            return QColor("#93335A"), QColor(pal.bordo), QColor(pal.gold), QColor(pal.gold)
        return QColor("#7A3049"), QColor("#55192E"), QColor("#8E5266"), QColor("#B88A98")

    @staticmethod
    def _rounded_path(rect, radius):
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)
        return path

    def _snow_cap(self, outer):
        depth = outer.height() * 0.085
        n = 4
        w = outer.width() / n
        x0, y0 = outer.left(), outer.top()
        path = QPainterPath()
        path.moveTo(x0, y0)
        path.lineTo(x0, y0 + depth * 0.8)
        for i in range(n):
            xa = x0 + i * w
            path.quadTo(xa + w / 2, y0 + depth * (1.9 if i % 2 == 0 else 1.2), xa + w, y0 + depth * 0.9)
        path.lineTo(outer.right(), y0)
        path.closeSubpath()
        return path

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        active = self.state in ACTIVE
        pulse = 0.5 + 0.5 * math.sin(self._phase * 2.2)
        grow = 3.0 * self._hover
        outer = QRectF(self.rect()).adjusted(7 - grow, 7 - grow, -7 + grow, -7 + grow)
        radius = outer.width() * 0.14
        top, bottom, border, deco = self._colors()
        clip = self._rounded_path(outer, radius)

        # poświata (tylko okienka do otwarcia) — oddycha; dzisiejsze świeci mocniej
        if active:
            strength = (1.0 if self.today else 0.55) * (0.6 + 0.8 * pulse)
            for i, a in enumerate((44, 28, 14)):
                c = QColor(self.p.gold)
                c.setAlpha(int(a * strength))
                p.setPen(Qt.NoPen)
                p.setBrush(c)
                g = 2 + i * 3
                p.drawRoundedRect(outer.adjusted(-g, -g, g, g), radius + g, radius + g)

        # miękki cień
        p.setPen(Qt.NoPen)
        for i, alpha in enumerate((22, 15, 9)):
            p.setBrush(QColor(0, 0, 0, alpha))
            p.drawRoundedRect(outer.adjusted(-i, 1, i, 4 + i * 2), radius, radius)

        # korpus
        body = QLinearGradient(outer.topLeft(), outer.bottomRight())
        body.setColorAt(0, top)
        body.setColorAt(1, bottom)
        if active:
            gb = QLinearGradient(outer.topLeft(), outer.bottomRight())
            gb.setColorAt(0, QColor("#F1D58F")); gb.setColorAt(0.5, QColor(self.p.gold)); gb.setColorAt(1, QColor("#B8903F"))
            pen = QPen(QBrush(gb), 2.6)
        else:
            pen = QPen(border, 1.3)
        p.setPen(pen)
        p.setBrush(body)
        p.drawRoundedRect(outer, radius, radius)

        p.save()
        p.setClipPath(clip)
        # połysk u góry
        gloss = QLinearGradient(outer.topLeft(), QPointF(outer.left(), outer.top() + outer.height() * 0.55))
        gloss.setColorAt(0, QColor(255, 255, 255, 80 if self.state != DayState.COMPLETED else 110))
        gloss.setColorAt(1, QColor(255, 255, 255, 0))
        p.fillRect(outer, gloss)
        # dekoracja zależna od numeru dnia
        inner = outer.adjusted(8, 8, -8, -8)
        faded = QColor(deco)
        faded.setAlpha(165 if active else 70)
        kind = self.day_id % 4
        if kind == 0:
            draw_ribbon_cross(p, inner, faded)
        elif kind == 1:
            draw_envelope_lines(p, inner, faded)
        elif kind == 2:
            draw_heart(p, inner.center().x(), inner.center().y(), inner.width() * 1.05, faded)
        else:
            draw_ribbon_cross(p, inner, faded)
            draw_heart(p, inner.right() - 14, inner.top() + 22, 14, faded)
        # śnieżna czapeczka
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 235 if active or self.state == DayState.COMPLETED else 150))
        p.drawPath(self._snow_cap(outer))
        p.restore()

        # błyski na okienkach do otwarcia
        if active:
            for k, (fx, fy, r) in enumerate(((0.18, 0.30, 5.5), (0.84, 0.62, 4.5), (0.30, 0.82, 3.5))):
                a = max(0.0, math.sin(self._phase * 1.8 + k * 2.1))
                if a > 0.05:
                    draw_sparkle(p, outer.left() + outer.width() * fx, outer.top() + outer.height() * fy,
                                 r * (0.6 + 0.6 * a), QColor(255, 244, 205, int(235 * a)))

        # medalion z numerem
        cx, cy = outer.center().x(), outer.center().y() - outer.height() * 0.04
        r = outer.width() * 0.25
        medal = QColor(self.p.cream)
        if self.state in (DayState.CLOSED, DayState.DATE_LOCKED):
            medal.setAlpha(190)
        p.setPen(QPen(QColor(self.p.gold), 2.2 if self.state == DayState.COMPLETED else 1.6))
        p.setBrush(medal)
        p.drawEllipse(QPointF(cx, cy), r, r)
        p.setPen(QPen(QColor(self.p.gold), 0.8))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(cx, cy), r * 0.86, r * 0.86)
        font = QFont("Georgia")
        font.setBold(True)
        font.setPixelSize(max(12, int(r * 1.15)))
        p.setFont(font)
        p.setPen(QColor(self.p.bordo))
        p.drawText(QRectF(cx - r, cy - r, 2 * r, 2 * r), Qt.AlignCenter, str(self.day_id))

        # ikona stanu w rogu
        icon_size = max(10.0, outer.width() * 0.11)
        ix, iy = outer.right() - icon_size * 1.25, outer.top() + icon_size * 1.55
        if self.state in (DayState.CLOSED, DayState.DATE_LOCKED):
            draw_lock(p, ix, iy, icon_size, QColor(self.p.light_rose))
        elif self.state == DayState.COMPLETED:
            draw_heart(p, ix, iy, icon_size * 1.5, QColor(self.p.rose))
        elif self.state == DayState.NEEDS_GAME:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(self.p.gold))
            p.drawEllipse(QPointF(ix, iy), icon_size * 0.62, icon_size * 0.62)
            f2 = QFont("Georgia"); f2.setBold(True); f2.setPixelSize(int(icon_size * 0.95))
            p.setFont(f2); p.setPen(QColor(self.p.bordo))
            p.drawText(QRectF(ix - icon_size, iy - icon_size, icon_size * 2, icon_size * 2), Qt.AlignCenter, "?")

        # podpis
        cap_font = QFont("Georgia")
        cap_font.setPixelSize(max(9, int(outer.width() * 0.095)))
        p.setFont(cap_font)
        p.setPen(QColor(self.p.bordo) if self.state == DayState.COMPLETED else QColor(self.p.cream))
        p.drawText(QRectF(outer.left(), cy + r + 3, outer.width(), outer.bottom() - (cy + r + 3) - 3),
                   Qt.AlignHCenter | Qt.AlignVCenter, self.caption)

        # plakietka „DZIŚ”
        if self.today and active:
            bh = max(14.0, outer.width() * 0.13)
            bw = outer.width() * 0.46
            badge = QRectF(outer.left() + 7, outer.top() + outer.height() * 0.11, bw, bh)
            p.setPen(QPen(QColor(self.p.bordo), 1.2))
            p.setBrush(QColor(self.p.gold))
            p.drawRoundedRect(badge, bh / 2, bh / 2)
            bf = QFont("Georgia"); bf.setBold(True); bf.setPixelSize(int(bh * 0.62))
            p.setFont(bf); p.setPen(QColor(self.p.bordo))
            p.drawText(badge, Qt.AlignCenter, "DZIŚ")
