from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QVBoxLayout, QWidget

from app.games.common import GameBase, label
from app.games.scratch_card.model import ScratchTracker
from app.widgets.shapes import draw_heart

COVER_W, COVER_H = 900, 560


class ScratchCanvas(QWidget):
    def __init__(self, cfg, ctx, on_threshold):
        super().__init__()
        self.cfg, self.ctx, self.on_threshold = cfg, ctx, on_threshold
        self.pal = ctx.pal
        self.tracker = ScratchTracker()
        self.threshold = max(10, min(95, int(cfg.get("threshold", 55)))) / 100
        self.hidden_pm = ctx.pixmap(cfg.get("hidden_image"))
        self.done = False
        self._last = None
        self.cover = self._make_cover()
        self.setMinimumSize(360, 240)
        self.setCursor(Qt.CrossCursor)

    def _make_cover(self):
        img = QImage(COVER_W, COVER_H, QImage.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        g = QLinearGradient(0, 0, COVER_W, COVER_H)
        for pos, c in ((0, "#C9CBD1"), (0.35, "#F2F3F6"), (0.7, "#B9BCC5"), (1, "#E4E5EA")):
            g.setColorAt(pos, QColor(c))
        p.fillRect(0, 0, COVER_W, COVER_H, g)
        for i in range(14):  # delikatny wzór serduszek
            draw_heart(p, 60 + (i % 7) * 130, 80 + (i // 7) * 400, 34, QColor(255, 255, 255, 90))
        f = QFont("Georgia"); f.setPixelSize(64); f.setBold(True)
        p.setFont(f); p.setPen(QColor("#7C7F8A"))
        p.drawText(QRectF(0, 0, COVER_W, COVER_H), Qt.AlignCenter, self.cfg.get("cover_text") or "Zdrap mnie")
        p.end()
        return img

    def area(self) -> QRectF:
        w, h = self.width() - 16, self.height() - 16
        ratio = COVER_W / COVER_H
        aw, ah = (w, w / ratio) if w / ratio <= h else (h * ratio, h)
        return QRectF((self.width() - aw) / 2, (self.height() - ah) / 2, aw, ah)

    def _to_cover(self, pt) -> QPointF:
        a = self.area()
        return QPointF((pt.x() - a.left()) / a.width() * COVER_W, (pt.y() - a.top()) / a.height() * COVER_H)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        a = self.area()
        p.setPen(QPen(QColor(self.pal.gold), 3))
        p.setBrush(QColor("#FFFBF2"))
        p.drawRoundedRect(a, 22, 22)
        inner = a.adjusted(14, 14, -14, -14)
        if self.hidden_pm:
            p.drawPixmap(inner, self.hidden_pm.scaled(inner.size().toSize(), Qt.KeepAspectRatioByExpanding,
                                                      Qt.SmoothTransformation), inner.translated(-inner.left(), -inner.top()))
            if self.cfg.get("hidden_text"):
                p.fillRect(QRectF(inner.left(), inner.bottom() - 84, inner.width(), 84), QColor(60, 12, 30, 150))
                self._text(p, QRectF(inner.left(), inner.bottom() - 84, inner.width(), 84), QColor("white"), 26)
        else:
            self._text(p, inner, QColor(self.pal.bordo), 38)
        p.save()
        from PySide6.QtGui import QPainterPath
        path = QPainterPath(); path.addRoundedRect(a, 22, 22)
        p.setClipPath(path)
        p.drawImage(a, self.cover)
        p.restore()

    def _text(self, p, rect, color, size):
        f = QFont("Georgia"); f.setPixelSize(size); f.setBold(True); f.setItalic(True)
        p.setFont(f); p.setPen(color)
        p.drawText(rect.adjusted(20, 6, -20, -6), Qt.AlignCenter | Qt.TextWordWrap, self.cfg.get("hidden_text", ""))

    # ---- zdrapywanie ----
    def _scratch_to(self, pt):
        if self.done:
            return
        cp = self._to_cover(pt)
        painter = QPainter(self.cover)
        painter.setCompositionMode(QPainter.CompositionMode_Clear)
        pen = QPen(Qt.black, 56, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.setPen(pen)
        last = self._last or cp
        painter.drawLine(last, cp)
        painter.end()
        steps = max(1, int((cp - last).manhattanLength() // 14))
        frac = 0.0
        for i in range(steps + 1):
            q = last + (cp - last) * (i / steps)
            frac = self.tracker.scratch(q.x(), q.y(), 28, COVER_W, COVER_H)
        self._last = cp
        self.update()
        if frac >= self.threshold:
            self.reveal_all()

    def reveal_all(self):
        if self.done:
            return
        self.done = True
        self.cover.fill(Qt.transparent)
        self.update()
        QTimer.singleShot(900, self.on_threshold)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._last = None
            self._scratch_to(e.position())

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.LeftButton:
            self._scratch_to(e.position())

    def mouseReleaseEvent(self, e):
        self._last = None


class ScratchWidget(GameBase):
    def __init__(self, cfg, ctx, session=None, day_id=None, parent=None):
        super().__init__(cfg, ctx, session, day_id, parent)
        lay = QVBoxLayout(self)
        self.percent = label("Odsłonięto: 0%", 14, self.pal.rose, italic=True)
        self.canvas = ScratchCanvas(cfg, ctx, lambda: self.completed.emit(""))
        orig = self.canvas._scratch_to
        def tracked(pt):
            orig(pt)
            self.percent.setText(f"Odsłonięto: {min(100, int(self.canvas.tracker.fraction() * 100))}%")
        self.canvas._scratch_to = tracked
        lay.addWidget(self.percent)
        lay.addWidget(self.canvas, 1)
