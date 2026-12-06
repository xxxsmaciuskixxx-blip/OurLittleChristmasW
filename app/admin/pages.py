"""Strony panelu administratora."""
import os
import sys
from datetime import date
from pathlib import Path

from PySide6.QtCore import QDate, QLocale, QSize, Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QComboBox, QProgressDialog, QDateEdit, QFileDialog, QFormLayout,
                               QGroupBox, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea,
                               QSpinBox, QTabWidget, QVBoxLayout, QWidget)

from app.admin.block_editor import BlockListEditor
from app.admin.widgets import Autosaver, MediaPicker, file_filter, import_with_message, KIND_TITLES
from app.models.day_ops import copy_day_content, swap_day_content
from app.models.defaults import DEFAULT_SETTINGS, GAMES
from app.services import backup_service as bk
from app.utils.dates import MONTHS_PL, format_date_pl, parse_iso
from app.utils.theme import DEFAULT_COLORS, palette_from_settings


def _scrolled(widget):
    sa = QScrollArea()
    sa.setWidgetResizable(True)
    sa.setFrameShape(QScrollArea.NoFrame)
    sa.setWidget(widget)
    # bez stylów (przerywają dziedziczenie wyglądu panelu): tło ma być przezroczyste, nie szare
    widget.setAutoFillBackground(False)
    sa.viewport().setAutoFillBackground(False)
    return sa


def _polish_date(edit):
    edit.setLocale(QLocale(QLocale.Polish, QLocale.Poland))
    edit.setCalendarPopup(True)


def _hint(text):
    lab = QLabel(text)
    lab.setWordWrap(True)
    lab.setStyleSheet("color:#8a5a68;font-size:12px;")
    return lab


# =====================================================================
class DaysPage(QWidget):
    def __init__(self, session, window, parent=None):
        super().__init__(parent)
        self.session, self.window_ref = session, window
        self.store = session.store
        self.current = None
        self._loading = False
        self.saver = Autosaver(self.store.save_days, self)

        root = QHBoxLayout(self)
        self.list = QListWidget()
        self.list.setFixedWidth(250)
        self.list.currentRowChanged.connect(self._select)
        root.addWidget(self.list)

        body = QWidget()
        lay = QVBoxLayout(body)
        box = QGroupBox("Ustawienia dnia")
        form = QFormLayout(box)
        self.title = QLineEdit()
        self.desc = QLineEdit()
        self.desc.setPlaceholderText("Krótki podpis pod tytułem w oknie nagrody (opcjonalnie)")
        self.visible = QCheckBox("Pokaż to okienko w kalendarzu")
        self.force = QCheckBox("Odblokuj ręcznie (otwiera się niezależnie od daty)")
        self.use_date = QCheckBox("Własna data otwarcia:")
        self.date = QDateEdit()
        _polish_date(self.date)
        self.date.setDisplayFormat("d MMMM yyyy")
        self.default_hint = QLabel()
        self.default_hint.setStyleSheet("color:#8a5a68;")
        drow = QHBoxLayout()
        drow.addWidget(self.use_date)
        drow.addWidget(self.date)
        drow.addWidget(self.default_hint, 1)
        self.game = QComboBox()
        self.game.addItem("Brak gry", None)
        for key, name in GAMES.items():
            self.game.addItem(name, key)
        self.requires = QCheckBox("Żeby otworzyć nagrodę, trzeba najpierw ukończyć grę")
        form.addRow("Tytuł:", self.title)
        form.addRow("Opis:", self.desc)
        form.addRow("", self.visible)
        form.addRow("", self.force)
        form.addRow("Data:", drow)
        form.addRow("Gra:", self.game)
        form.addRow("", self.requires)
        form.addRow("", _hint("Samą grę (pytania, zdjęcie do puzzli itd.) i nagrodę za jej ukończenie ustawisz w zakładce "
                              "„Gry”. Bloki poniżej pokażą się po nagrodzie za grę."))
        lay.addWidget(box)

        row = QHBoxLayout()
        for text, slot in (("Podgląd dnia", self.preview_day), ("Zresetuj postęp tego dnia", self.reset_day),
                           ("Skopiuj z dnia…", self.copy_from), ("Zamień z dniem…", self.swap_with)):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, s=slot: s())
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)

        rbox = QGroupBox("Nagroda w tym dniu (bloki)")
        rl = QVBoxLayout(rbox)
        self.blocks = BlockListEditor([], self.session, self.window_ref, on_change=self.saver.touch)
        rl.addWidget(self.blocks)
        lay.addWidget(rbox, 1)
        root.addWidget(_scrolled(body), 1)

        for w in (self.title, self.desc):
            w.textChanged.connect(self._edited)
        for w in (self.visible, self.force, self.use_date, self.requires):
            w.toggled.connect(self._edited)
        self.date.dateChanged.connect(self._edited)
        self.game.currentIndexChanged.connect(self._edited)
        self.reload_list()
        self.list.setCurrentRow(0)

    # ---- lista ----
    def reload_list(self, keep=None):
        row = self.list.currentRow() if keep is None else keep
        self.list.blockSignals(True)
        self.list.clear()
        for d in self.store.days:
            mark = "  ✓" if self.session.is_opened(d["id"]) else ""
            hidden = "  (ukryty)" if not d.get("visible", True) else ""
            self.list.addItem(f"{d['id']}.  {d['title']}{mark}{hidden}")
        self.list.blockSignals(False)
        self.list.setCurrentRow(max(0, row))

    def _select(self, row):
        if row < 0:
            return
        self.saver.flush()
        self.current = self.store.days[row]
        d = self.current
        self._loading = True
        self.title.setText(d["title"])
        self.desc.setText(d.get("description", ""))
        self.visible.setChecked(d.get("visible", True))
        self.force.setChecked(d.get("force_unlocked", False))
        parsed = parse_iso(d.get("open_date"))
        self.use_date.setChecked(bool(parsed))
        default = date(self.session.year, 12, min(d["id"], 31))
        self.date.setDate(QDate(parsed or default))
        self.default_hint.setText("" if parsed else f"(bez własnej daty: {d['id']} grudnia)")
        self.game.setCurrentIndex(max(0, self.game.findData(d.get("game"))))
        self.requires.setChecked(d.get("requires_game", False))
        self.blocks.preview_title = d["title"]
        self.blocks.set_blocks(d["reward"]["blocks"])
        self._loading = False
        self.date.setEnabled(self.use_date.isChecked())

    def _edited(self, *_):
        if self._loading or not self.current:
            return
        d = self.current
        d["title"] = self.title.text()
        d["description"] = self.desc.text()
        d["visible"] = self.visible.isChecked()
        d["force_unlocked"] = self.force.isChecked()
        d["open_date"] = self.date.date().toString("yyyy-MM-dd") if self.use_date.isChecked() else None
        d["game"] = self.game.currentData()
        d["requires_game"] = self.requires.isChecked() and d["game"] is not None
        self.date.setEnabled(self.use_date.isChecked())
        self.default_hint.setText("" if self.use_date.isChecked() else f"(bez własnej daty: {d['id']} grudnia)")
        row = self.list.currentRow()
        item = self.list.item(row)
        if item:
            mark = "  ✓" if self.session.is_opened(d["id"]) else ""
            hidden = "  (ukryty)" if not d["visible"] else ""
            item.setText(f"{d['id']}.  {d['title']}{mark}{hidden}")
        self.saver.touch()

    # ---- akcje ----
    def preview_day(self):
        if not self.current:
            return
        from app.screens.reward_dialog import RewardDialog
        d = self.current
        RewardDialog(self.session, d["reward"]["blocks"], palette_from_settings(self.store.settings),
                     d["title"], f"Podgląd — dzień {d['id']}", parent=self.window_ref,
                     description=d.get("description", "")).exec()

    def reset_day(self):
        if not self.current:
            return
        if QMessageBox.question(self, "Reset dnia",
                                f"Zresetować postęp dnia {self.current['id']}? Okienko znów będzie nieotwarte.") == QMessageBox.Yes:
            self.session.reset_day(self.current["id"])
            self.reload_list()

    def _pick_other_day(self, title, text):
        names = [f"{d['id']}. {d['title']}" for d in self.store.days if d is not self.current]
        name, ok = QInputDialog.getItem(self, title, text, names, 0, False)
        if not ok:
            return None
        return int(name.split(".")[0])

    def copy_from(self):
        if not self.current:
            return
        src = self._pick_other_day("Skopiuj zawartość", "Skopiuj zawartość z dnia:")
        if src and QMessageBox.question(self, "Skopiuj",
                f"Zawartość dnia {src} zastąpi obecną zawartość dnia {self.current['id']}. Kontynuować?") == QMessageBox.Yes:
            self.saver.flush()
            copy_day_content(self.store, src, self.current["id"])
            self.reload_list()

    def swap_with(self):
        if not self.current:
            return
        other = self._pick_other_day("Zamień dni", "Zamień zawartość z dniem:")
        if other and QMessageBox.question(self, "Zamień",
                f"Zamienić zawartość dnia {self.current['id']} z dniem {other}? Daty i numery okienek zostają.") == QMessageBox.Yes:
            self.saver.flush()
            swap_day_content(self.store, self.current["id"], other)
            self.reload_list()

    def flush(self):
        self.saver.flush()


# =====================================================================
class LookPage(QWidget):
    COLOR_NAMES = {"bordo": "Bordo (tło)", "rose": "Róż", "light_rose": "Jasny róż",
                   "cream": "Krem", "gold": "Złoto"}

    def __init__(self, session, window, parent=None):
        super().__init__(parent)
        self.session, self.window_ref = session, window
        self.store = session.store
        s = self.store.settings
        self.saver = Autosaver(self.store.save_settings, self)
        self._loading = True
        body = QWidget()
        lay = QVBoxLayout(body)

        texts = QGroupBox("Teksty")
        f = QFormLayout(texts)
        self.app_name = QLineEdit(s["app_name"])
        self.headline = QLineEdit(s["headline"])
        self.welcome = QPlainTextEdit(s["welcome_text"])
        self.welcome.setMinimumHeight(110)
        f.addRow("Nazwa aplikacji:", self.app_name)
        f.addRow("Nagłówek:", self.headline)
        f.addRow("Tekst powitalny:", self.welcome)
        lay.addWidget(texts)

        cal = QGroupBox("Kalendarz")
        f = QFormLayout(cal)
        self.year = QSpinBox()
        self.year.setRange(2000, 2100)
        self.year.setValue(int(s["year"]))
        self.animations = QCheckBox("Animacje (padający śnieg, migające światełka)")
        self.animations.setChecked(s.get("animations", True))
        self.fullscreen = QCheckBox("Uruchamiaj na pełnym ekranie")
        self.fullscreen.setChecked(s.get("fullscreen_start", False))
        f.addRow("Rok kalendarza:", self.year)
        f.addRow("", _hint("Rok decyduje, kiedy otwierają się okienka (okienko 5 = 5 grudnia tego roku)."))
        f.addRow("", self.animations)
        f.addRow("", self.fullscreen)
        lay.addWidget(cal)

        look = QGroupBox("Kolory i tło")
        v = QVBoxLayout(look)
        row = QHBoxLayout()
        self.swatches = {}
        for key, name in self.COLOR_NAMES.items():
            b = QPushButton(name)
            b.clicked.connect(lambda _=False, k=key: self._pick_color(k))
            self.swatches[key] = b
            row.addWidget(b)
        v.addLayout(row)
        reset = QPushButton("Przywróć domyślne kolory")
        reset.clicked.connect(self._reset_colors)
        v.addWidget(reset, alignment=Qt.AlignLeft)
        self.bg = MediaPicker(session.media, "backgrounds", s.get("background"))
        bf = QFormLayout()
        bf.addRow("Zdjęcie w tle:", self.bg)
        v.addLayout(bf)
        lay.addWidget(look)

        music = QGroupBox("Muzyka")
        f = QFormLayout(music)
        self.music = MediaPicker(session.media, "music", s.get("music_file"))
        self.music_on = QCheckBox("Włącz muzykę w tle")
        self.music_on.setChecked(s.get("music_enabled", False))
        f.addRow("Plik muzyczny:", self.music)
        f.addRow("", self.music_on)
        lay.addWidget(music)
        lay.addStretch(1)
        lay.addWidget(_hint("Zmiany zapisują się same. Kolory, tło i teksty pojawią się na ekranie głównym po zamknięciu panelu."))

        outer = QVBoxLayout(self)
        outer.addWidget(_scrolled(body))
        for w in (self.app_name, self.headline):
            w.textChanged.connect(self._edited)
        self.welcome.textChanged.connect(self._edited)
        self.year.valueChanged.connect(self._edited)
        for w in (self.animations, self.fullscreen, self.music_on):
            w.toggled.connect(self._edited)
        self.bg.changed.connect(self._edited)
        self.music.changed.connect(self._edited)
        self._loading = False
        self._paint_swatches()

    def _paint_swatches(self):
        colors = {**DEFAULT_COLORS, **self.store.settings.get("colors", {})}
        for key, b in self.swatches.items():
            c = QColor(colors[key])
            fg = "#000" if c.lightness() > 140 else "#fff"
            b.setStyleSheet(f"background:{c.name()};color:{fg};border:2px solid #999;border-radius:12px;padding:8px 12px;")

    def _pick_color(self, key):
        cur = QColor(self.store.settings["colors"].get(key, DEFAULT_COLORS[key]))
        c = QColorDialog.getColor(cur, self, f"Wybierz kolor: {self.COLOR_NAMES[key]}")
        if c.isValid():
            self.store.settings["colors"][key] = c.name().upper()
            self._paint_swatches()
            self.saver.touch()

    def _reset_colors(self):
        self.store.settings["colors"] = dict(DEFAULT_COLORS)
        self._paint_swatches()
        self.saver.touch()

    def _edited(self, *_):
        if self._loading:
            return
        s = self.store.settings
        s["app_name"] = self.app_name.text()
        s["headline"] = self.headline.text()
        s["welcome_text"] = self.welcome.toPlainText()
        s["year"] = self.year.value()
        s["animations"] = self.animations.isChecked()
        s["fullscreen_start"] = self.fullscreen.isChecked()
        s["background"] = self.bg.value()
        s["music_file"] = self.music.value()
        s["music_enabled"] = self.music_on.isChecked() and bool(self.music.value())
        self.saver.touch()

    def flush(self):
        self.saver.flush()


# =====================================================================
class MediaPage(QWidget):
    KINDS = (("photos", "Zdjęcia"), ("videos", "Filmy"), ("music", "Muzyka"), ("backgrounds", "Tła"))

    def __init__(self, session, window, parent=None):
        super().__init__(parent)
        self.session, self.window_ref = session, window
        lay = QVBoxLayout(self)
        lay.addWidget(_hint("Tu widzisz wszystkie pliki dodane do aplikacji. Każdy plik ma własną kopię w katalogu "
                            "danych, więc możesz spokojnie usunąć oryginał z pulpitu. Plik używany w jakimś dniu "
                            "lub w ustawieniach jest chroniony przed usunięciem."))
        self.tabs = QTabWidget()
        self.lists = {}
        for kind, title in self.KINDS:
            w = QWidget()
            wl = QVBoxLayout(w)
            lst = QListWidget()
            lst.setIconSize(QSize(96, 64))
            info = QLabel("")
            info.setWordWrap(True)
            lst.currentRowChanged.connect(lambda _r, k=kind: self._show_usage(k))
            row = QHBoxLayout()
            add = QPushButton("Dodaj…")
            rem = QPushButton("Usuń zaznaczony")
            add.clicked.connect(lambda _=False, k=kind: self.add(k))
            rem.clicked.connect(lambda _=False, k=kind: self.remove(k))
            row.addWidget(add)
            row.addWidget(rem)
            row.addStretch(1)
            wl.addWidget(lst)
            wl.addWidget(info)
            wl.addLayout(row)
            self.lists[kind] = (lst, info)
            self.tabs.addTab(w, title)
            self.refresh(kind)
        lay.addWidget(self.tabs, 1)

    def refresh(self, kind):
        lst, info = self.lists[kind]
        lst.clear()
        for rel in self.session.media.list_files(kind):
            item = QListWidgetItem(rel.split("/")[-1].split("_", 1)[-1])
            item.setData(Qt.UserRole, rel)
            if kind in ("photos", "backgrounds"):
                pm = QPixmap(str(self.session.media.absolute(rel)))
                if not pm.isNull():
                    item.setIcon(QIcon(pm.scaled(96, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)))
            lst.addItem(item)
        info.setText(f"Plików: {lst.count()}")

    def _usage_text(self, rel):
        places = self.session.media.usage(rel, self.session.store.days, self.session.store.settings)
        if not places:
            return "Nieużywany — można usunąć."
        parts = [f"dzień {p}" if p != "ustawienia" else "ustawienia (tło/muzyka)" for p in places]
        return "Używany w: " + ", ".join(parts)

    def _show_usage(self, kind):
        lst, info = self.lists[kind]
        item = lst.currentItem()
        info.setText(self._usage_text(item.data(Qt.UserRole)) if item else f"Plików: {lst.count()}")

    def add(self, kind):
        paths, _ = QFileDialog.getOpenFileNames(self, f"Dodaj: {KIND_TITLES[kind]}", "", file_filter(kind))
        for p in paths:
            import_with_message(self, self.session.media, p, kind)
        self.refresh(kind)

    def remove(self, kind):
        lst, _ = self.lists[kind]
        item = lst.currentItem()
        if not item:
            return
        rel = item.data(Qt.UserRole)
        if self.session.media.is_used(rel, self.session.store.days, self.session.store.settings):
            QMessageBox.warning(self, "Plik jest w użyciu", self._usage_text(rel) +
                                "\n\nNajpierw usuń go z tego miejsca, potem będzie można skasować plik.")
            return
        if QMessageBox.question(self, "Usuń plik", "Na pewno usunąć ten plik z aplikacji?") == QMessageBox.Yes:
            self.session.media.delete_if_unused(rel, self.session.store.days, self.session.store.settings)
            self.refresh(kind)


# =====================================================================
class ToolsPage(QWidget):
    def __init__(self, session, window, parent=None):
        super().__init__(parent)
        self.session, self.window_ref = session, window
        self.store = session.store
        body = QWidget()
        lay = QVBoxLayout(body)

        test = QGroupBox("Tryb testowy")
        tl = QVBoxLayout(test)
        tl.addWidget(_hint("W trybie testowym możesz oglądać kalendarz przy innej dacie i otwierać dni bez ograniczeń. "
                           "Nic z tego nie zapisuje się jako prawdziwy postęp — po wyłączeniu wszystko wraca do normy."))
        row = QHBoxLayout()
        self.test_date = QDateEdit()
        _polish_date(self.test_date)
        self.test_date.setDisplayFormat("d MMMM yyyy")
        self.test_date.setDate(QDate(date(self.session.year, 12, 10)))
        self.test_unlock = QCheckBox("Odblokuj wszystkie dni")
        row.addWidget(QLabel("Udawana data:"))
        row.addWidget(self.test_date)
        row.addWidget(self.test_unlock)
        row.addStretch(1)
        tl.addLayout(row)
        row = QHBoxLayout()
        on = QPushButton("Włącz tryb testowy")
        off = QPushButton("Wyłącz tryb testowy")
        on.clicked.connect(self.start_test)
        off.clicked.connect(self.stop_test)
        row.addWidget(on)
        row.addWidget(off)
        row.addStretch(1)
        tl.addLayout(row)
        self.test_status = QLabel()
        tl.addWidget(self.test_status)
        lay.addWidget(test)

        prog = QGroupBox("Postęp")
        pl = QVBoxLayout(prog)
        pl.addWidget(_hint("Reset otwiera wszystkie okienka od nowa (jakby nikt jeszcze niczego nie otwierał)."))
        b = QPushButton("Zresetuj cały postęp")
        b.clicked.connect(self.reset_all)
        pl.addWidget(b, alignment=Qt.AlignLeft)
        lay.addWidget(prog)

        backup = QGroupBox("Kopie zapasowe")
        bl = QVBoxLayout(backup)
        bl.addWidget(_hint("Kopia to jeden plik ZIP ze wszystkim: teksty, zdjęcia, filmy, muzyka, gry, nagrody, hasło "
                           "administratora i (jeśli zaznaczysz) postęp. Dzięki niej przeniesiesz całą aplikację na inny "
                           "komputer — na nowym wybierz „Importuj kopię”."))
        self.bk_progress = QCheckBox("Dołącz postęp (które okienka są już otwarte)")
        self.bk_progress.setChecked(True)
        bl.addWidget(self.bk_progress)
        row = QHBoxLayout()
        b1 = QPushButton("Eksportuj pełną kopię…")
        b2 = QPushButton("Importuj kopię…")
        b1.clicked.connect(lambda: self.export_backup())
        b2.clicked.connect(lambda: self.import_backup())
        row.addWidget(b1)
        row.addWidget(b2)
        row.addStretch(1)
        bl.addLayout(row)
        arow = QHBoxLayout()
        self.auto_combo = QComboBox()
        self.auto_btn = QPushButton("Przywróć wybraną kopię automatyczną")
        self.auto_btn.clicked.connect(self.restore_auto)
        folder = QPushButton("Otwórz folder kopii")
        folder.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.store.root / "backups"))))
        arow.addWidget(self.auto_combo, 1)
        arow.addWidget(self.auto_btn)
        arow.addWidget(folder)
        bl.addLayout(arow)
        bl.addWidget(_hint("Aplikacja sama zapisuje raz dziennie lekką kopię ustawień (bez zdjęć i filmów, te i tak leżą "
                           "w folderze danych) i trzyma 7 ostatnich. Przed każdym importem powstaje też kopia "
                           "bezpieczeństwa Twoich obecnych danych."))
        self._fill_auto()
        lay.addWidget(backup)

        pw = QGroupBox("Hasło administratora")
        f = QFormLayout(pw)
        self.old = QLineEdit(); self.new = QLineEdit(); self.new2 = QLineEdit()
        for w in (self.old, self.new, self.new2):
            w.setEchoMode(QLineEdit.Password)
        f.addRow("Obecne hasło:", self.old)
        f.addRow("Nowe hasło:", self.new)
        f.addRow("Powtórz nowe hasło:", self.new2)
        chg = QPushButton("Zmień hasło")
        chg.clicked.connect(self.change_password)
        f.addRow("", chg)
        self.pw_info = QLabel()
        self.pw_info.setWordWrap(True)
        f.addRow("", self.pw_info)
        lay.addWidget(pw)

        data = QGroupBox("Dane aplikacji")
        dl = QVBoxLayout(data)
        dl.addWidget(_hint(f"Wszystkie Twoje dane leżą tutaj:\n{self.store.root}"))
        op = QPushButton("Otwórz folder z danymi")
        op.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.store.root))))
        dl.addWidget(op, alignment=Qt.AlignLeft)
        lay.addWidget(data)
        lay.addStretch(1)
        outer = QVBoxLayout(self)
        outer.addWidget(_scrolled(body))
        self._status()
        if self.store.admin.get("must_change"):
            self.pw_info.setText("⚠ Używasz hasła domyślnego. Ustaw własne!")

    # ---- kopie zapasowe ----
    def _fill_auto(self):
        self.auto_combo.clear()
        for p in bk.list_auto_backups(self.store.root):
            self.auto_combo.addItem(p.stem.replace("auto_", "Kopia z dnia "), str(p))
        self.auto_btn.setEnabled(self.auto_combo.count() > 0)

    def _progress_dialog(self, text):
        dlg = QProgressDialog(text, None, 0, 100, self)
        dlg.setWindowTitle("Kopia zapasowa")
        dlg.setMinimumDuration(0)
        dlg.setWindowModality(Qt.WindowModal)
        dlg.setValue(0)

        def cb(done, total):
            dlg.setMaximum(max(total, 1))
            dlg.setValue(done)
            QApplication.processEvents()
        return dlg, cb

    def _flush_panel(self):
        host = self.window()
        if hasattr(host, "flush_all"):
            host.flush_all()

    def export_backup(self, path=None):
        self._flush_panel()
        if path is None:
            default = str(Path.home() / f"OurLittleChristmas_kopia_{date.today():%Y-%m-%d}.zip")
            path, _ = QFileDialog.getSaveFileName(self, "Zapisz kopię zapasową", default, "Kopia zapasowa (*.zip)")
        if not path:
            return
        if not path.lower().endswith(".zip"):
            path += ".zip"
        dlg, cb = self._progress_dialog("Zapisuję kopię zapasową…")
        try:
            info = bk.export_backup(self.store.root, path, include_media=True,
                                    include_progress=self.bk_progress.isChecked(), progress=cb)
        except (bk.BackupError, OSError) as e:
            dlg.close()
            QMessageBox.warning(self, "Kopia zapasowa", f"Nie udało się zapisać kopii:\n{e}")
            return
        dlg.close()
        extra = ""
        if self.bk_progress.isChecked() and not self.session.test_mode and self.session.opened_count():
            extra = (f"\n\nUwaga: kopia zawiera postęp ({self.session.opened_count()} otwartych okienek). "
                     "Jeśli kopia ma trafić do dziewczyny, najpierw zresetuj postęp albo odznacz „Dołącz postęp”.")
        QMessageBox.information(
            self, "Kopia zapasowa gotowa",
            f"Zapisano: {path}\nPliki: {info['files']} (zdjęcia: {info['photos']}, filmy: {info['videos']}, "
            f"muzyka: {info['music']}, tła: {info['backgrounds']})\nRozmiar: {info['bytes'] / 1048576:.1f} MB{extra}")

    def import_backup(self, path=None):
        self._flush_panel()
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, "Wybierz kopię zapasową", str(Path.home()),
                                                  "Kopia zapasowa (*.zip)")
        if not path:
            return
        dlg, cb = self._progress_dialog("Sprawdzam kopię…")
        try:
            manifest = bk.verify_backup(path, progress=cb)
        except bk.BackupError as e:
            dlg.close()
            QMessageBox.warning(self, "Kopia zapasowa", str(e))
            return
        dlg.close()
        if QMessageBox.question(
                self, "Wczytać kopię?",
                bk.describe(manifest) + "\n\nObecne dane zostaną ZASTĄPIONE danymi z kopii. Przed zmianą aplikacja "
                "automatycznie zapisze kopię bezpieczeństwa obecnych danych (w folderze kopii).\n\nKontynuować?") != QMessageBox.Yes:
            return
        if self.session.test_mode:
            self.session.stop_test()
        dlg, cb = self._progress_dialog("Wczytuję kopię…")
        try:
            result = bk.import_backup(self.store.root, path, progress=cb)
        except (bk.BackupError, OSError) as e:
            dlg.close()
            QMessageBox.warning(self, "Kopia zapasowa", f"Nie wczytano kopii — Twoje dane są nietknięte.\n{e}")
            return
        dlg.close()
        self.store.reload()
        text = "Kopia została wczytana. Wszystkie dane, zdjęcia i filmy są na miejscu."
        if result["missing_media"]:
            text += (f"\n\nUwaga: {len(result['missing_media'])} plik(ów) wskazanych w ustawieniach nie ma w kopii "
                     "(np. kopia bez mediów). Sprawdź zakładkę „Media”.")
        text += (f"\n\nRok kalendarza: {self.store.settings['year']}. Panel zamknie się, żeby odświeżyć ekran główny.")
        QMessageBox.information(self, "Gotowe", text)
        host = self.window()
        if hasattr(host, "accept"):
            host.accept()

    def restore_auto(self):
        path = self.auto_combo.currentData()
        if path:
            self.import_backup(path)

    def _status(self):
        s = self.session
        if s.test_mode:
            when = f", data: {format_date_pl(s.test_date)}" if s.test_date else ""
            self.test_status.setText(f"Tryb testowy jest WŁĄCZONY{when}.")
        else:
            self.test_status.setText("Tryb testowy jest wyłączony.")

    def start_test(self):
        d = self.test_date.date()
        self.session.start_test(date(d.year(), d.month(), d.day()), self.test_unlock.isChecked())
        self._status()
        self.window_ref.rebuild()

    def stop_test(self):
        self.session.stop_test()
        self._status()
        self.window_ref.rebuild()

    def reset_all(self):
        real = "" if self.session.test_mode else "\n\nTo usunie PRAWDZIWY postęp."
        if QMessageBox.question(self, "Reset postępu", "Na pewno zresetować cały postęp?" + real) == QMessageBox.Yes:
            self.session.reset_all()
            QMessageBox.information(self, "Gotowe", "Postęp został zresetowany.")

    def change_password(self):
        if self.new.text() != self.new2.text():
            QMessageBox.warning(self, "Hasło", "Nowe hasło i powtórzenie różnią się.")
            return
        try:
            self.store.change_admin_password(self.old.text(), self.new.text())
        except ValueError as e:
            QMessageBox.warning(self, "Hasło", str(e))
            return
        for w in (self.old, self.new, self.new2):
            w.clear()
        self.pw_info.setText("Hasło zostało zmienione.")
