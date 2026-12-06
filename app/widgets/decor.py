"""Wspólne dekoracje: tło okien, ozdobny separator, pasek postępu, fruwające serduszka, płynne pojawianie się."""
import math
import random

from PySide6.QtCore import QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

from app.widgets.shapes import draw_heart, draw_snowflake, draw_sparkle


def paint_soft_background(p, rect, pal, dark=False):
    """Gradient + ciepła poświata u góry + delikatne ozdoby w rogach. Jasny wariant dla okien nagród i gier."""
    w, h = rect.width(), rect.height()
    g = QLinearGradient(0, 0, 0, h)
    if dark:
        g.setColorAt(0, QColor("#4A1428")); g.setColorAt(0.5, QColor(pal.bordo)); g.setColorAt(1, QColor("#3A0F20"))
    else:
        g.setColorAt(0, QColor(pal.cream)); g.setColorAt(1, QColor(pal.light_rose))
    p.fillRect(rect, g)
    glow = QRadialGradient(QPointF(w / 2, -h * 0.05), max(w, h) * 0.75)
    c0 = QColor(pal.gold); c0.setAlpha(70 if dark else 55)
    c1 = QColor(pal.gold); c1.setAlpha(0)
    glow.setColorAt(0, c0); glow.setColorAt(1, c1)
    p.fillRect(rect, glow)
    if dark:  # winieta
        v = QRadialGradient(QPointF(w / 2, h / 2), max(w, h) * 0.75)
        v.setColorAt(0.6, QColor(0, 0, 0, 0)); v.setColorAt(1, QColor(20, 4, 12, 130))
        p.fillRect(rect, v)
    else:
        p.setRenderHint(QPainter.Antialiasing)
        col = QColor(pal.rose); col.setAlpha(34)
        for x, y, s in ((26, 26, 18), (w - 30, 34, 14), (22, h - 30, 14), (w - 28, h - 26, 18)):
            draw_heart(p, x, y, s, col)
        snow = QColor(pal.gold); snow.setAlpha(120)
        draw_snowflake(p, 56, 62, 9, snow)
        draw_snowflake(p, w - 58, h - 60, 9, snow)


class OrnamentDivider(QWidget):
    """Złota linia z sercem pośrodku."""
    def __init__(self, pal, parent=None):
        super().__init__(parent)
        self.pal = pal
        self.setFixedHeight(26)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, cy, w = self.width() / 2, self.height() / 2, min(self.width(), 460)
        for sign in (-1, 1):
            g = QLinearGradient(cx, 0, cx + sign * w / 2, 0)
            gold = QColor(self.pal.gold)
            gold.setAlpha(230); g.setColorAt(0, gold)
            gold2 = QColor(self.pal.gold); gold2.setAlpha(0); g.setColorAt(1, gold2)
            p.setPen(QPen(g, 1.6))
            p.drawLine(QPointF(cx + sign * 22, cy), QPointF(cx + sign * w / 2, cy))
            draw_sparkle(p, cx + sign * 44, cy, 4, QColor(self.pal.gold))
        draw_heart(p, cx, cy, 15, QColor(self.pal.rose))


class ProgressHearts(QWidget):
    """Pasek postępu z napisem „Otwarte dni: X z Y”."""
    def __init__(self, pal, parent=None):
        super().__init__(parent)
        self.pal = pal
        self._text, self._frac = "", 0.0
        self.setFixedHeight(34)
        self.setMinimumWidth(240)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def set_progress(self, opened, total):
        self._frac = (opened / total) if total else 0.0
        self._text = f"Otwarte dni: {opened} z {total}"
        self.update()

    def text(self):
        return self._text

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = min(self.width(), 420)
        r = QRectF((self.width() - w) / 2, 3, w, self.height() - 6)
        track = QColor(self.pal.cream); track.setAlpha(36)
        p.setPen(QPen(QColor(self.pal.gold), 1.2)); p.setBrush(track)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        if self._frac > 0:
            fw = max(r.height(), r.width() * self._frac)
            g = QLinearGradient(r.left(), 0, r.left() + fw, 0)
            g.setColorAt(0, QColor(self.pal.rose)); g.setColorAt(1, QColor(self.pal.gold))
            p.setPen(Qt.NoPen); p.setBrush(g)
            p.drawRoundedRect(QRectF(r.left(), r.top(), fw, r.height()), r.height() / 2, r.height() / 2)
        f = QFont("Georgia"); f.setPixelSize(14); f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(0, 0, 0, 90)); p.drawText(r.translated(0, 1), Qt.AlignCenter, self._text)
        p.setPen(QColor(self.pal.cream)); p.drawText(r, Qt.AlignCenter, self._text)


class HeartsBurst(QWidget):
    """Unoszące się serduszka (radosny efekt po wygranej). Znika sam po kilku sekundach."""
    def __init__(self, pal, parent=None, count=70, duration_ms=3200):
        super().__init__(parent)
        self.pal = pal
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.items = []
        self.count, self.duration = count, duration_ms
        self.elapsed = 0
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._step)

    def start(self):
        w, h = max(self.width(), 200), max(self.height(), 200)
        cols = [self.pal.rose, self.pal.gold, "#F4DDE2", "#E58AA0"]
        self.items = [{"x": random.uniform(0.1, 0.9) * w, "y": h + random.uniform(0, h * 0.6),
                       "s": random.uniform(14, 40), "v": random.uniform(2.2, 5.2),
                       "ph": random.uniform(0, 6.28), "c": random.choice(cols)} for _ in range(self.count)]
        self.elapsed = 0
        self.show()
        self.raise_()
        self._timer.start()

    def _step(self):
        self.elapsed += 33
        for it in self.items:
            it["y"] -= it["v"]
        if self.elapsed >= self.duration:
            self._timer.stop()
            self.hide()
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        fade = 1.0 if self.elapsed < self.duration * 0.6 else max(0.0, 1 - (self.elapsed - self.duration * 0.6) / (self.duration * 0.4))
        for it in self.items:
            c = QColor(it["c"]); c.setAlphaF(0.85 * fade)
            sway = math.sin(self.elapsed / 380 + it["ph"]) * 16
            draw_heart(p, it["x"] + sway, it["y"], it["s"], c)


def fade_in(widget, ms=260):
    """Płynne pojawienie się okna (jeśli system to wspiera, inaczej po prostu się pokaże)."""
    from PySide6.QtGui import QGuiApplication
    if QGuiApplication.platformName() in ("offscreen", "minimal"):
        return  # te platformy nie obsługują przezroczystości okien
    try:
        widget.setWindowOpacity(0.0)
        anim = QPropertyAnimation(widget, b"windowOpacity", widget)
        anim.setDuration(ms)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        widget._fade_anim = anim
        anim.start()
    except Exception:
        widget.setWindowOpacity(1.0)
