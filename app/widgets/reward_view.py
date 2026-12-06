"""Widok nagrody: wyświetla dowolną listę bloków (wiadomość, zdjęcie, galeria, film,
voucher, list, przycisk, dekoracja)."""
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QUrl, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QDialog, QFrame, QGraphicsDropShadowEffect, QGridLayout, QHBoxLayout, QLabel, QPushButton,
                               QScrollArea, QSizePolicy, QSlider, QVBoxLayout, QWidget)

from app.models.blocks import normalize_block
from app.utils.dates import format_date_pl, parse_iso
from app.services.spotify import normalize_spotify_url
from app.utils.richtext import to_html
from app.widgets.record import RecordWidget
from app.widgets import shapes


class Ctx:
    """Wspólne dane potrzebne przy rysowaniu bloków."""
    def __init__(self, media, palette, animations=True):
        self.media, self.pal, self.animations = media, palette, animations

    def font(self, size, bold=False, italic=False):
        f = QFont("Georgia")
        f.setPixelSize(size)
        f.setBold(bold)
        f.setItalic(italic)
        return f

    def html(self, text):
        return to_html(text, self.pal.gold, self.pal.bordo)

    def path(self, rel):
        return self.media.absolute(rel) if rel else None

    def pixmap(self, rel):
        p = self.path(rel)
        if not p or not p.is_file():
            return None
        pm = QPixmap(str(p))
        return None if pm.isNull() else pm


def _label(ctx, text, size, color, bold=False, italic=False, align=Qt.AlignLeft, rich=False):
    lab = QLabel()
    lab.setWordWrap(True)
    lab.setFont(ctx.font(size, bold, italic))
    if rich:
        lab.setTextFormat(Qt.RichText)
        lab.setText(f'<div style="line-height:150%;">{ctx.html(text)}</div>')
    else:
        lab.setText(text)
    lab.setAlignment(align)
    lab.setStyleSheet(f"color:{color};background:transparent;")
    lab.setTextInteractionFlags(Qt.NoTextInteraction)
    return lab


def _card(fill, border, radius=18, dashed=False, width=1):
    f = QFrame()
    f.setObjectName("card")
    style = "dashed" if dashed else "solid"
    f.setStyleSheet(f"QFrame#card{{background:{fill};border:{width}px {style} {border};border-radius:{radius}px;}}")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(26, 22, 26, 22)
    lay.setSpacing(10)
    shadow = QGraphicsDropShadowEffect(f)  # miękki cień pod kartą
    shadow.setBlurRadius(26)
    shadow.setOffset(0, 5)
    shadow.setColor(QColor(111, 35, 61, 70))
    f.setGraphicsEffect(shadow)
    return f, lay


class ScaledImage(QWidget):
    clicked = Signal()

    def __init__(self, pixmap, max_h=520, parent=None):
        super().__init__(parent)
        self._pm, self._max_h = pixmap, max_h
        pol = QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        pol.setHeightForWidth(True)
        self.setSizePolicy(pol)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return max(40, min(self._max_h, int(w * self._pm.height() / max(1, self._pm.width()))))

    def sizeHint(self):
        return QSize(400, self.heightForWidth(400))

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        scaled = self._pm.scaled(self.size() * self.devicePixelRatioF(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        scaled.setDevicePixelRatio(self.devicePixelRatioF())
        w, h = scaled.width() / self.devicePixelRatioF(), scaled.height() / self.devicePixelRatioF()
        x, y = (self.width() - w) / 2, (self.height() - h) / 2
        path = QPainterPath()
        path.addRoundedRect(QRectF(x, y, w, h), 14, 14)
        p.setClipPath(path)
        p.drawPixmap(QPointF(x, y), scaled)


class Lightbox(QDialog):
    def __init__(self, ctx, images, start, parent=None):
        super().__init__(parent)
        self.ctx, self.images, self.i = ctx, images, start
        self.setWindowTitle("Galeria")
        self.resize(900, 700)
        self.setStyleSheet(f"QDialog{{background:{ctx.pal.bordo};}}")
        lay = QVBoxLayout(self)
        self.host = QVBoxLayout()
        lay.addLayout(self.host, 1)
        self.caption = _label(ctx, "", 16, ctx.pal.cream, italic=True, align=Qt.AlignCenter)
        lay.addWidget(self.caption)
        nav = QHBoxLayout()
        for text, step in (("‹ Poprzednie", -1), ("Następne ›", 1)):
            b = QPushButton(text)
            b.setStyleSheet(f"background:{ctx.pal.rose};color:{ctx.pal.cream};border-radius:14px;padding:8px 20px;")
            b.clicked.connect(lambda _=False, s=step: self.step(s))
            nav.addWidget(b)
        close = QPushButton("Zamknij")
        close.setStyleSheet(f"background:{ctx.pal.gold};color:{ctx.pal.bordo};border-radius:14px;padding:8px 20px;")
        close.clicked.connect(self.accept)
        nav.insertStretch(1)
        nav.addWidget(close)
        lay.addLayout(nav)
        self.show_current()

    def show_current(self):
        while self.host.count():
            w = self.host.takeAt(0).widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        item = self.images[self.i]
        pm = self.ctx.pixmap(item["path"])
        if pm:
            self.host.addWidget(ScaledImage(pm, max_h=2000))
        else:
            self.host.addWidget(_label(self.ctx, "Nie udało się wczytać zdjęcia.", 16, self.ctx.pal.cream,
                                       align=Qt.AlignCenter))
        self.caption.setText(f"{item.get('caption', '')}   ({self.i + 1}/{len(self.images)})")

    def step(self, d):
        self.i = (self.i + d) % len(self.images)
        self.show_current()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Left:
            self.step(-1)
        elif e.key() == Qt.Key_Right:
            self.step(1)
        else:
            super().keyPressEvent(e)


# ---------------- bloki ----------------
def _placeholder(ctx, text):
    card, lay = _card("rgba(255,255,255,0.35)", ctx.pal.rose, dashed=True)
    lay.addWidget(_label(ctx, text, 15, ctx.pal.bordo, italic=True, align=Qt.AlignCenter))
    return card


def build_text(b, ctx):
    card, lay = _card("rgba(255,255,255,0.65)", ctx.pal.light_rose)
    if b["title"]:
        lay.addWidget(_label(ctx, b["title"], 24, ctx.pal.bordo, bold=True))
    lay.addWidget(_label(ctx, b["body"], 17, ctx.pal.bordo, rich=True))
    if b["signature"]:
        lay.addWidget(_label(ctx, b["signature"], 17, ctx.pal.rose, italic=True, align=Qt.AlignRight))
    return card


def build_photo(b, ctx):
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    pm = ctx.pixmap(b["image"])
    if pm:
        lay.addWidget(ScaledImage(pm))
    else:
        msg = "Nie udało się wczytać tego zdjęcia." if b["image"] else "Tu pojawi się zdjęcie ❤️"
        lay.addWidget(_placeholder(ctx, msg))
    if b["caption"]:
        lay.addWidget(_label(ctx, b["caption"], 18, ctx.pal.bordo, bold=True, italic=True, align=Qt.AlignCenter))
    if b["description"]:
        lay.addWidget(_label(ctx, b["description"], 15, ctx.pal.bordo, align=Qt.AlignCenter, rich=True))
    return w


def build_gallery(b, ctx):
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    images = b["images"]
    if not images:
        lay.addWidget(_placeholder(ctx, "Tu pojawią się zdjęcia ❤️"))
        return w
    grid = QGridLayout()
    grid.setSpacing(14)
    cols = 1 if len(images) == 1 else 2
    for i, item in enumerate(images):
        cell = QWidget()
        cl = QVBoxLayout(cell)
        cl.setContentsMargins(0, 0, 0, 0)
        pm = ctx.pixmap(item["path"])
        if pm:
            img = ScaledImage(pm, max_h=300 if cols == 2 else 520)
            img.setCursor(Qt.PointingHandCursor)
            img.clicked.connect(lambda idx=i: Lightbox(ctx, images, idx, w.window()).exec())
            cl.addWidget(img)
        else:
            cl.addWidget(_placeholder(ctx, "Nie udało się wczytać zdjęcia."))
        if item.get("caption"):
            cl.addWidget(_label(ctx, item["caption"], 14, ctx.pal.bordo, italic=True, align=Qt.AlignCenter))
        grid.addWidget(cell, i // cols, i % cols, Qt.AlignTop)
    lay.addLayout(grid)
    return w


class VideoBlock(QWidget):
    """Film odtwarzany w aplikacji. Przy nieobsługiwanym formacie pokazuje czytelny komunikat."""

    def __init__(self, b, ctx):
        super().__init__()
        self.ctx = ctx
        self.player = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.error = _label(ctx, "", 15, ctx.pal.bordo, italic=True, align=Qt.AlignCenter)
        self.error.hide()
        path = ctx.path(b["video"])
        if not b["video"]:
            lay.addWidget(_placeholder(ctx, "Tu pojawi się film ❤️"))
        elif not path or not path.is_file():
            lay.addWidget(_placeholder(ctx, "Nie znaleziono pliku filmu."))
        else:
            self._build_player(lay, path)
        lay.addWidget(self.error)
        if b["caption"]:
            lay.addWidget(_label(ctx, b["caption"], 18, ctx.pal.bordo, bold=True, italic=True, align=Qt.AlignCenter))
        if b["description"]:
            lay.addWidget(_label(ctx, b["description"], 15, ctx.pal.bordo, align=Qt.AlignCenter, rich=True))

    def _build_player(self, lay, path):
        import os
        if os.environ.get("OLC_DISABLE_VIDEO"):
            lay.addWidget(_placeholder(self.ctx, "Odtwarzanie filmów jest wyłączone na tym komputerze."))
            return
        try:
            from PySide6.QtMultimedia import QAudioOutput, QMediaDevices, QMediaPlayer
            from PySide6.QtMultimediaWidgets import QVideoWidget
        except ImportError:
            lay.addWidget(_placeholder(self.ctx, "Ten komputer nie obsługuje odtwarzania filmów."))
            return
        self._QMediaPlayer = QMediaPlayer
        self.player = QMediaPlayer(self)
        # bez urządzenia audio utworzenie QAudioOutput potrafi zawiesić program — wtedy film bez dźwięku
        self.audio = None
        if QMediaDevices.audioOutputs():
            self.audio = QAudioOutput(self)
            self.player.setAudioOutput(self.audio)
        self.video = QVideoWidget()
        self.video.setMinimumHeight(300)
        self.video.setStyleSheet("background:#1d0a12;")
        self.player.setVideoOutput(self.video)
        self.player.errorOccurred.connect(self._on_error)
        self.player.setSource(QUrl.fromLocalFile(str(path)))
        lay.addWidget(self.video)
        row = QHBoxLayout()
        self.btn = QPushButton("▶  Odtwórz")
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.setStyleSheet(f"background:{self.ctx.pal.rose};color:{self.ctx.pal.cream};"
                               "border-radius:16px;padding:7px 22px;font-size:15px;")
        self.btn.clicked.connect(self.toggle)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.sliderMoved.connect(self.player.setPosition)
        self.player.positionChanged.connect(self.slider.setValue)
        self.player.durationChanged.connect(lambda d: self.slider.setRange(0, d))
        row.addWidget(self.btn)
        row.addWidget(self.slider, 1)
        lay.addLayout(row)

    def toggle(self):
        if not self.player:
            return
        if self.player.playbackState() == self._QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
            self.btn.setText("▶  Odtwórz")
        else:
            self.player.play()
            self.btn.setText("❚❚  Pauza")

    def _on_error(self, error, text=""):
        self.error.setText("Nie udało się odtworzyć tego filmu. Najlepiej działają pliki MP4 (H.264) "
                           "lub MOV. Spróbuj przekonwertować film do MP4 i dodać go ponownie.")
        self.error.show()

    def stop(self):
        if self.player:
            self.player.stop()


def build_video(b, ctx):
    return VideoBlock(b, ctx)


def build_voucher(b, ctx):
    pal = ctx.pal
    card, lay = _card("#FFFBF2", pal.gold, radius=20, dashed=True, width=3)
    tag = _label(ctx, "❤  VOUCHER  ❤", 13, pal.rose, bold=True, align=Qt.AlignCenter)
    lay.addWidget(tag)
    lay.addWidget(_label(ctx, b["name"], 28, pal.bordo, bold=True, align=Qt.AlignCenter))
    pm = ctx.pixmap(b["image"])
    if pm:
        lay.addWidget(ScaledImage(pm, max_h=300))
    if b["description"]:
        lay.addWidget(_label(ctx, b["description"], 17, pal.bordo, align=Qt.AlignCenter, rich=True))
    sep = QFrame()
    sep.setFixedHeight(1)
    sep.setStyleSheet(f"background:{pal.gold};")
    lay.addWidget(sep)
    if b["terms"]:
        lay.addWidget(_label(ctx, f"Warunki: {b['terms']}", 14, pal.bordo, align=Qt.AlignCenter))
    if b["valid_until"]:
        d = parse_iso(b["valid_until"])
        lay.addWidget(_label(ctx, f"Ważny do: {format_date_pl(d) if d else b['valid_until']}", 14, pal.bordo,
                             bold=True, align=Qt.AlignCenter))
    if b["instructions"]:
        lay.addWidget(_label(ctx, f"Jak zrealizować: {b['instructions']}", 14, pal.rose, italic=True,
                             align=Qt.AlignCenter))
    return card


def build_letter(b, ctx):
    pal = ctx.pal
    card, lay = _card("#FFFBF2", pal.light_rose, radius=10, width=2)
    lay.setContentsMargins(40, 32, 40, 32)
    lay.setSpacing(14)
    if b["title"]:
        lay.addWidget(_label(ctx, b["title"], 28, pal.bordo, italic=True, align=Qt.AlignHCenter))
    lay.addWidget(_label(ctx, b["body"], 18, "#4A2B35", rich=True))
    if b["signature"]:
        lay.addWidget(_label(ctx, b["signature"], 20, pal.rose, italic=True, align=Qt.AlignRight))
    return card


class ButtonBlock(QWidget):
    """Dodatkowy przycisk. Wykonuje wyłącznie bezpieczne akcje: pokazanie wiadomości
    lub odsłonięcie dodatkowych bloków. Żadnych poleceń systemowych."""

    def __init__(self, b, ctx):
        super().__init__()
        self.b, self.ctx = b, ctx
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(12)
        self.button = QPushButton(b["label"] or "Kliknij")
        self.button.setCursor(Qt.PointingHandCursor)
        self.button.setFont(ctx.font(18, bold=True))
        self.button.setStyleSheet(
            f"QPushButton{{background:{ctx.pal.rose};color:{ctx.pal.cream};border:2px solid {ctx.pal.gold};"
            f"border-radius:22px;padding:12px 34px;}}QPushButton:hover{{background:#B04A66;}}")
        self.button.clicked.connect(self.toggle)
        self.lay.addWidget(self.button, alignment=Qt.AlignHCenter)
        self.content = None

    def _build_content(self):
        if self.b["action"] == "reveal":
            box = QWidget()
            bl = QVBoxLayout(box)
            bl.setContentsMargins(0, 0, 0, 0)
            bl.setSpacing(18)
            fill_layout(bl, self.b["reveal_blocks"], self.ctx)
            return box
        card, lay = _card("rgba(255,255,255,0.75)", self.ctx.pal.gold)
        if self.b["message_title"]:
            lay.addWidget(_label(self.ctx, self.b["message_title"], 22, self.ctx.pal.bordo, bold=True,
                                 align=Qt.AlignCenter))
        lay.addWidget(_label(self.ctx, self.b["message_body"], 17, self.ctx.pal.bordo, align=Qt.AlignCenter,
                             rich=True))
        return card

    def toggle(self):
        if self.content is None:
            self.content = self._build_content()
            self.lay.addWidget(self.content)
            self.content.show()  # widget dodany do już widocznego okna trzeba pokazać jawnie
        else:
            self.content.setVisible(self.content.isHidden())


def build_button(b, ctx):
    return ButtonBlock(b, ctx)


class DecorationBlock(QWidget):
    def __init__(self, b, ctx):
        super().__init__()
        self.ctx, self.style_name = ctx, b["style"]
        self.pm = ctx.pixmap(b["image"]) if b.get("image") else None
        self.setFixedHeight(90 if self.pm else (40 if self.style_name == "divider" else 76))
        self._phase = 0.0
        if ctx.animations:
            self.anim = QVariantAnimation(self)
            self.anim.setStartValue(0.0)
            self.anim.setEndValue(1.0)
            self.anim.setDuration(2400)
            self.anim.setLoopCount(-1)
            self.anim.valueChanged.connect(self._tick)
            self.anim.start()

    def _tick(self, v):
        self._phase = float(v)
        self.update()

    def paintEvent(self, e):
        import math
        pal = self.ctx.pal
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, cy, w = self.width() / 2, self.height() / 2, self.width()
        if self.pm:
            sc = self.pm.scaledToHeight(self.height(), Qt.SmoothTransformation)
            p.drawPixmap(int(cx - sc.width() / 2), 0, sc)
            return
        pulse = lambda i: 1 + 0.14 * math.sin(2 * math.pi * (self._phase + i * 0.15))
        if self.style_name == "hearts":
            sizes, cols = [14, 20, 28, 20, 14], [pal.gold, pal.rose, pal.bordo, pal.rose, pal.gold]
            for i, (s, c) in enumerate(zip(sizes, cols)):
                shapes.draw_heart(p, cx + (i - 2) * 46, cy, s * pulse(i), c)
        elif self.style_name == "bow":
            shapes.draw_bow(p, cx, cy, 30 * pulse(0), pal.gold)
        elif self.style_name == "envelope":
            r = QRectF(cx - 36, cy - 24, 72, 48)
            p.setPen(QPen(QColor(pal.gold), 2.5))
            p.setBrush(QColor(pal.cream))
            p.drawRoundedRect(r, 6, 6)
            shapes.draw_envelope_lines(p, r, pal.gold)
            shapes.draw_heart(p, cx, cy + 4, 16 * pulse(0), pal.rose)
        elif self.style_name == "snow":
            pen = QPen(QColor(pal.light_rose), 2)
            p.setPen(pen)
            for i in range(-4, 5):
                x, y, r = cx + i * 40, cy + (8 if i % 2 else -8) + 3 * math.sin(self._phase * 6.28 + i), 7 + (i % 3) * 2
                for k in range(3):
                    a = math.pi * k / 3
                    p.drawLine(QPointF(x - r * math.cos(a), y - r * math.sin(a)),
                               QPointF(x + r * math.cos(a), y + r * math.sin(a)))
        else:  # divider
            p.setPen(QPen(QColor(pal.gold), 1.6))
            p.drawLine(QPointF(w * 0.12, cy), QPointF(cx - 22, cy))
            p.drawLine(QPointF(cx + 22, cy), QPointF(w * 0.88, cy))
            shapes.draw_heart(p, cx, cy, 16 * pulse(0), pal.rose)


def build_decoration(b, ctx):
    return DecorationBlock(b, ctx)


class SpotifyBlock(QWidget):
    """Piosenka: kręcąca się płyta, tytuł, podpis i przycisk otwierający link w Spotify."""

    def __init__(self, b, ctx):
        super().__init__()
        self.ctx = ctx
        self.url = normalize_spotify_url(b["url"])
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        card, lay = _card("rgba(255,255,255,0.65)", ctx.pal.light_rose)
        lay.setSpacing(12)
        if b["caption"]:
            lay.addWidget(_label(ctx, b["caption"], 20, ctx.pal.rose, italic=True, align=Qt.AlignCenter, rich=True))
        self.record = RecordWidget(ctx.pal, ctx.pixmap(b["cover"]), animate=ctx.animations)
        lay.addWidget(self.record, alignment=Qt.AlignHCenter)
        if b["title"]:
            lay.addWidget(_label(ctx, b["title"], 26, ctx.pal.bordo, bold=True, align=Qt.AlignCenter))
        if b["artist"]:
            lay.addWidget(_label(ctx, b["artist"], 18, ctx.pal.rose, italic=True, align=Qt.AlignCenter))
        self.open_btn = QPushButton("▶  Posłuchaj w Spotify")
        self.open_btn.setCursor(Qt.PointingHandCursor)
        self.open_btn.setFont(ctx.font(17, bold=True))
        self.open_btn.setStyleSheet(
            f"QPushButton{{background:{ctx.pal.rose};color:{ctx.pal.cream};border:2px solid {ctx.pal.gold};"
            f"border-radius:22px;padding:11px 30px;}}QPushButton:hover{{background:#B04A66;}}")
        self.open_btn.clicked.connect(self.open_link)
        self.hint = _label(ctx, "Otworzy się Spotify (potrzebny internet).", 13, ctx.pal.bordo, italic=True,
                           align=Qt.AlignCenter)
        if self.url:
            lay.addWidget(self.open_btn, alignment=Qt.AlignHCenter)
            lay.addWidget(self.hint)
        elif not b["title"]:
            lay.addWidget(_label(ctx, "Tu pojawi się piosenka ♪", 16, ctx.pal.bordo, italic=True, align=Qt.AlignCenter))
        outer.addWidget(card)

    def open_link(self):
        if self.url:  # adres jest sprawdzony i zawsze należy do Spotify
            QDesktopServices.openUrl(QUrl(self.url))


def build_spotify(b, ctx):
    return SpotifyBlock(b, ctx)


BUILDERS = {
    "text": build_text, "photo": build_photo, "gallery": build_gallery, "video": build_video,
    "voucher": build_voucher, "letter": build_letter, "button": build_button,
    "decoration": build_decoration, "spotify": build_spotify,
}


def fill_layout(layout, blocks, ctx):
    for block in blocks:
        block = normalize_block(block)
        builder = BUILDERS.get(block.get("type"))
        if builder:
            layout.addWidget(builder(block, ctx))


class RewardView(QScrollArea):
    def __init__(self, blocks, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        pal = ctx.pal
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setStyleSheet(
            "QScrollArea{background:transparent;}"
            f"QScrollBar:vertical{{background:rgba(111,35,61,0.10);width:14px;border-radius:7px;margin:2px;}}"
            f"QScrollBar::handle:vertical{{background:{pal.rose};border-radius:7px;min-height:50px;}}"
            "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}"
            "QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:transparent;}")
        self.viewport().setStyleSheet("background:transparent;")
        holder = QWidget()
        holder.setStyleSheet("background:transparent;")
        outer = QVBoxLayout(holder)
        outer.setContentsMargins(24, 12, 24, 24)
        column = QWidget()
        column.setMaximumWidth(700)
        column.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.col = QVBoxLayout(column)
        self.col.setContentsMargins(0, 0, 0, 0)
        self.col.setSpacing(18)
        # Kolumna dostaje szerokość od układu poziomego (a nie z „ideału” etykiety), dzięki czemu
        # wysokość zawiniętego tekstu jest liczona dla tej samej szerokości, w jakiej tekst jest rysowany.
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.addStretch(1)
        row.addWidget(column, 1000)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(1)
        self.setWidget(holder)
        if blocks:
            fill_layout(self.col, blocks, ctx)
        else:
            self.col.addWidget(_placeholder(ctx, "Ta niespodzianka jest jeszcze w przygotowaniu ❤️"))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        lay = self.widget().layout() if self.widget() else None
        if lay:  # przeliczenie wysokości zawiniętych tekstów po zmianie szerokości okna
            lay.invalidate()
            lay.activate()

    def stop_media(self):
        for v in self.findChildren(VideoBlock):
            v.stop()
