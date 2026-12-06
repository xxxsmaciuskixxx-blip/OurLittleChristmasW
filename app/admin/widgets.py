"""Małe, wielokrotnego użytku elementy panelu administratora."""
from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QFileDialog, QHBoxLayout, QLabel, QListWidget, QMessageBox,
                               QPlainTextEdit, QPushButton, QVBoxLayout, QWidget)

from app.services.media_service import ALLOWED, MediaError

KIND_TITLES = {"photos": "zdjęcie", "videos": "film", "music": "plik muzyczny", "backgrounds": "tło"}
FILTER_NAMES = {"photos": "Zdjęcia", "videos": "Filmy", "music": "Muzyka", "backgrounds": "Obrazy"}


def file_filter(kind: str) -> str:
    exts = " ".join(f"*{e}" for e in sorted(ALLOWED[kind]))
    return f"{FILTER_NAMES[kind]} ({exts});;Wszystkie pliki (*)"


def import_with_message(parent, media, path, kind):
    """Kopiuje plik do katalogu aplikacji; przy błędzie pokazuje czytelny komunikat."""
    try:
        return media.import_file(path, kind)
    except MediaError as e:
        QMessageBox.warning(parent, "Nie można dodać pliku", str(e))
        return None


class Autosaver:
    """Zapisuje zmiany po krótkiej pauzie od ostatniej edycji (nie przy każdej literze)."""
    def __init__(self, callback, parent=None, delay_ms=500):
        self.callback = callback
        self._timer = QTimer(parent)
        self._timer.setSingleShot(True)
        self._timer.setInterval(delay_ms)
        self._timer.timeout.connect(self.flush)
        self.dirty = False

    def touch(self):
        self.dirty = True
        self._timer.start()

    def flush(self):
        self._timer.stop()
        if self.dirty:
            self.dirty = False
            self.callback()


class ReorderList(QListWidget):
    """Lista z przeciąganiem elementów; po upuszczeniu zgłasza orderChanged."""
    orderChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragDropMode(QListWidget.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)

    def dropEvent(self, event):
        super().dropEvent(event)
        self.orderChanged.emit()


class MediaPicker(QWidget):
    """Wybór pliku z komputera. Plik jest kopiowany do katalogu aplikacji."""
    changed = Signal()

    def __init__(self, media, kind, value=None, parent=None):
        super().__init__(parent)
        self.media, self.kind, self._value = media, kind, value
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.thumb = QLabel()
        self.thumb.setFixedSize(92, 64)
        self.thumb.setAlignment(Qt.AlignCenter)
        self.thumb.setStyleSheet("background:#f0e3e6;border-radius:8px;color:#8a5a68;")
        self.name = QLabel()
        self.name.setWordWrap(True)
        self.choose = QPushButton(f"Wybierz {KIND_TITLES[kind]}…")
        self.remove = QPushButton("Usuń")
        self.choose.clicked.connect(self._choose)
        self.remove.clicked.connect(self._remove)
        lay.addWidget(self.thumb)
        lay.addWidget(self.name, 1)
        lay.addWidget(self.choose)
        lay.addWidget(self.remove)
        self._refresh()

    def value(self):
        return self._value

    def set_value(self, value):
        self._value = value
        self._refresh()

    def _choose(self):
        path, _ = QFileDialog.getOpenFileName(self, f"Wybierz {KIND_TITLES[self.kind]}", "",
                                              file_filter(self.kind))
        if not path:
            return
        rel = import_with_message(self, self.media, path, self.kind)
        if rel:
            self._value = rel
            self._refresh()
            self.changed.emit()

    def _remove(self):
        self._value = None
        self._refresh()
        self.changed.emit()

    def _refresh(self):
        self.remove.setEnabled(bool(self._value))
        self.thumb.setPixmap(QPixmap())
        if not self._value:
            self.thumb.setText("brak")
            self.name.setText("Nie wybrano pliku")
            return
        label = self._value.split("/")[-1].split("_", 1)[-1]
        if not self.media.exists(self._value):
            self.thumb.setText("brak pliku")
            self.name.setText(f"{label}\n(plik zniknął z dysku — wybierz go ponownie)")
            return
        self.name.setText(label)
        if self.kind in ("photos", "backgrounds"):
            pm = QPixmap(str(self.media.absolute(self._value)))
            if not pm.isNull():
                self.thumb.setPixmap(pm.scaled(self.thumb.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
                return
        self.thumb.setText("film" if self.kind == "videos" else "dźwięk")


class FormatTextEdit(QWidget):
    """Pole tekstu z przyciskami formatowania: pogrubienie, kursywa, wyróżnienie."""
    changed = Signal()

    def __init__(self, text="", min_height=140, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        bar = QHBoxLayout()
        for label, mark, tip in (("B", "**", "Pogrubienie"), ("I", "*", "Kursywa"), ("Wyróżnij", "==", "Złote wyróżnienie")):
            b = QPushButton(label)
            b.setToolTip(f"{tip} zaznaczonego tekstu")
            b.clicked.connect(lambda _=False, m=mark: self._wrap(m))
            bar.addWidget(b)
        bar.addStretch(1)
        lay.addLayout(bar)
        self.edit = QPlainTextEdit()
        self.edit.setPlainText(text)
        self.edit.setMinimumHeight(min_height)
        self.edit.textChanged.connect(self.changed)
        lay.addWidget(self.edit)
        hint = QLabel("Zaznacz tekst i kliknij przycisk. Enter = nowa linijka.")
        hint.setStyleSheet("color:#8a5a68;font-size:12px;")
        lay.addWidget(hint)

    def text(self):
        return self.edit.toPlainText()

    def set_text(self, t):
        self.edit.setPlainText(t)

    def _wrap(self, mark):
        c = self.edit.textCursor()
        sel = c.selectedText().replace("\u2029", "\n")
        if sel:
            c.insertText(f"{mark}{sel}{mark}")
        else:
            c.insertText(mark * 2)
            for _ in mark:
                c.movePosition(c.MoveOperation.Left)
            self.edit.setTextCursor(c)
        self.edit.setFocus()
