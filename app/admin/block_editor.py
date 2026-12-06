"""Edytor bloków nagrody: lista (dodaj, edytuj, duplikuj, usuń, przeciągnij) + okno edycji każdego bloku."""
import copy

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                               QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu,
                               QMessageBox, QPushButton, QToolButton, QVBoxLayout, QWidget)

from app.admin.widgets import (FormatTextEdit, MediaPicker, ReorderList, file_filter,
                               import_with_message)
from app.models.blocks import (BLOCK_LABELS, BUTTON_ACTIONS, DECORATION_STYLES, add_block,
                               add_gallery_image, duplicate_block, find_index, move_block,
                               normalize_block, remove_block)


def summary(block: dict) -> str:
    t = block.get("type")
    def short(x, n=45):
        x = (x or "").replace("\n", " ").strip()
        return x if len(x) <= n else x[:n] + "…"
    detail = {
        "text": lambda: short(block.get("title") or block.get("body")),
        "photo": lambda: short(block.get("caption")) or ("zdjęcie wybrane" if block.get("image") else "brak zdjęcia"),
        "gallery": lambda: f"{len(block.get('images', []))} zdjęć",
        "video": lambda: short(block.get("caption")) or ("film wybrany" if block.get("video") else "brak filmu"),
        "voucher": lambda: short(block.get("name")),
        "letter": lambda: short(block.get("title") or block.get("body")),
        "button": lambda: short(block.get("label")),
        "decoration": lambda: DECORATION_STYLES.get(block.get("style"), ""),
        "spotify": lambda: short(block.get("title") or block.get("caption")),
    }.get(t, lambda: "")()
    return f"{BLOCK_LABELS.get(t, t)} — {detail}" if detail else BLOCK_LABELS.get(t, str(t))


class BlockListEditor(QWidget):
    """Lista bloków jednej nagrody. Pracuje bezpośrednio na liście `blocks` (zmienia ją w miejscu)."""

    def __init__(self, blocks, session, window, preview_title="Podgląd", on_change=None, parent=None):
        super().__init__(parent)
        self.blocks, self.session, self.window_ref = blocks, session, window
        self.preview_title, self.on_change = preview_title, on_change
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.list = ReorderList()
        self.list.setMinimumHeight(150)
        self.list.orderChanged.connect(self._reordered)
        self.list.itemDoubleClicked.connect(lambda _i: self.edit_selected())
        lay.addWidget(self.list)

        row = QHBoxLayout()
        add = QToolButton()
        add.setText("＋ Dodaj blok")
        add.setPopupMode(QToolButton.InstantPopup)
        menu = QMenu(add)
        for btype, label in BLOCK_LABELS.items():
            menu.addAction(label, lambda _=False, t=btype: self.add_of_type(t))
        add.setMenu(menu)
        row.addWidget(add)
        self.btn_edit = self._btn("Edytuj", self.edit_selected, row)
        self.btn_dup = self._btn("Duplikuj", self.duplicate_selected, row)
        self.btn_del = self._btn("Usuń", self.delete_selected, row)
        self.btn_up = self._btn("▲", lambda: self.move_selected(-1), row)
        self.btn_down = self._btn("▼", lambda: self.move_selected(1), row)
        row.addStretch(1)
        self.btn_prev = self._btn("Podgląd nagrody", self.preview, row)
        lay.addLayout(row)
        hint = QLabel("Kolejność zmienisz przeciągając bloki myszką albo strzałkami ▲ ▼. Dwuklik = edycja.")
        hint.setStyleSheet("color:#8a5a68;font-size:12px;")
        lay.addWidget(hint)
        self.list.currentRowChanged.connect(self._update_buttons)
        self.reload()

    def _btn(self, text, slot, row):
        b = QPushButton(text)
        b.clicked.connect(lambda _=False: slot())
        row.addWidget(b)
        return b

    # ---- stan ----
    def set_blocks(self, blocks):
        self.blocks = blocks
        self.reload()

    def reload(self, select_id=None):
        self.list.blockSignals(True)
        self.list.clear()
        for b in self.blocks:
            normalize_block(b)
            item = QListWidgetItem(summary(b))
            item.setData(Qt.UserRole, b["id"])
            self.list.addItem(item)
            if select_id and b["id"] == select_id:
                self.list.setCurrentItem(item)
        self.list.blockSignals(False)
        self._update_buttons()

    def _changed(self):
        if self.on_change:
            self.on_change()

    def _current_id(self):
        item = self.list.currentItem()
        return item.data(Qt.UserRole) if item else None

    def _update_buttons(self, *_):
        has = self._current_id() is not None
        for b in (self.btn_edit, self.btn_dup, self.btn_del, self.btn_up, self.btn_down):
            b.setEnabled(has)
        self.btn_prev.setEnabled(True)

    # ---- akcje ----
    def add_of_type(self, btype, edit=True):
        block = add_block(self.blocks, btype)
        self.reload(select_id=block["id"])
        if edit:
            if not self._edit_block(block):
                remove_block(self.blocks, block["id"])
                self.reload()
                return block
        self._changed()
        return block

    def _edit_block(self, block) -> bool:
        dlg = BlockEditorDialog(block, self.session, self.window_ref, self)
        if dlg.exec() != QDialog.Accepted:
            return False
        new = dlg.result_block()
        block.clear()
        block.update(new)
        return True

    def edit_selected(self):
        bid = self._current_id()
        i = find_index(self.blocks, bid) if bid else -1
        if i < 0:
            return
        if self._edit_block(self.blocks[i]):
            self.reload(select_id=bid)
            self._changed()

    def duplicate_selected(self):
        bid = self._current_id()
        clone = duplicate_block(self.blocks, bid) if bid else None
        if clone:
            self.reload(select_id=clone["id"])
            self._changed()

    def delete_selected(self):
        bid = self._current_id()
        if not bid:
            return
        if QMessageBox.question(self, "Usuń blok", "Na pewno usunąć ten blok?") != QMessageBox.Yes:
            return
        remove_block(self.blocks, bid)
        self.reload()
        self._changed()

    def move_selected(self, delta):
        bid = self._current_id()
        i = find_index(self.blocks, bid) if bid else -1
        if i < 0 or not (0 <= i + delta < len(self.blocks)):
            return
        move_block(self.blocks, bid, i + delta)
        self.reload(select_id=bid)
        self._changed()

    def _reordered(self):
        order = [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())]
        by_id = {b["id"]: b for b in self.blocks}
        self.blocks[:] = [by_id[i] for i in order if i in by_id]
        self._changed()

    def preview(self):
        from app.screens.reward_dialog import RewardDialog
        from app.utils.theme import palette_from_settings
        RewardDialog(self.session, self.blocks, palette_from_settings(self.session.store.settings),
                     self.preview_title, "Podgląd", parent=self.window_ref).exec()


class BlockEditorDialog(QDialog):
    """Okno edycji jednego bloku. „Anuluj” nie zmienia niczego."""

    def __init__(self, block, session, window, parent=None):
        super().__init__(parent)
        self.session, self.window_ref = session, window
        self.block = copy.deepcopy(normalize_block(block))
        self.setWindowTitle(BLOCK_LABELS.get(self.block["type"], "Blok"))
        self.resize(640, 560)
        self.form = QFormLayout()
        self.form.setLabelAlignment(Qt.AlignRight | Qt.AlignTop)
        self.form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self._collect = lambda: {}
        getattr(self, f"_build_{self.block['type']}")()
        lay = QVBoxLayout(self)
        lay.addLayout(self.form, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Gotowe")
        buttons.button(QDialogButtonBox.Cancel).setText("Anuluj")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def accept(self):
        problem = getattr(self, "_validate", lambda: "")()
        if problem:
            QMessageBox.warning(self, "Uzupełnij dane", problem)
            return
        super().accept()

    def result_block(self) -> dict:
        out = dict(self.block)
        out.update(self._collect())
        return out

    def _media(self):
        return self.session.media

    # ---- formularze ----
    def _build_text(self):
        b = self.block
        self.title = QLineEdit(b["title"])
        self.body = FormatTextEdit(b["body"], 200)
        self.sign = QLineEdit(b["signature"])
        self.form.addRow("Tytuł:", self.title)
        self.form.addRow("Treść:", self.body)
        self.form.addRow("Podpis:", self.sign)
        self._collect = lambda: {"title": self.title.text(), "body": self.body.text(), "signature": self.sign.text()}

    def _build_letter(self):
        self._build_text()

    def _build_photo(self):
        b = self.block
        self.pick = MediaPicker(self._media(), "photos", b["image"])
        self.caption = QLineEdit(b["caption"])
        self.desc = FormatTextEdit(b["description"], 90)
        self.form.addRow("Zdjęcie:", self.pick)
        self.form.addRow("Podpis:", self.caption)
        self.form.addRow("Opis:", self.desc)
        self._collect = lambda: {"image": self.pick.value(), "caption": self.caption.text(),
                                 "description": self.desc.text()}

    def _build_video(self):
        b = self.block
        self.pick = MediaPicker(self._media(), "videos", b["video"])
        self.caption = QLineEdit(b["caption"])
        self.desc = FormatTextEdit(b["description"], 90)
        self.form.addRow("Film:", self.pick)
        note = QLabel("Najlepiej działają pliki MP4 (H.264). Inne formaty zależą od komputera.")
        note.setStyleSheet("color:#8a5a68;font-size:12px;")
        self.form.addRow("", note)
        self.form.addRow("Podpis:", self.caption)
        self.form.addRow("Opis:", self.desc)
        self._collect = lambda: {"video": self.pick.value(), "caption": self.caption.text(),
                                 "description": self.desc.text()}

    def _build_gallery(self):
        self.images = [dict(i) for i in self.block["images"]]
        self.glist = ReorderList()
        self.glist.setIconSize(QSize(72, 54))
        self.glist.setMinimumHeight(220)
        self.glist.orderChanged.connect(self._gallery_reordered)
        self.glist.currentRowChanged.connect(self._gallery_selected)
        row = QHBoxLayout()
        add = QPushButton("Dodaj zdjęcia…")
        rem = QPushButton("Usuń zaznaczone")
        add.clicked.connect(self._gallery_add)
        rem.clicked.connect(self._gallery_remove)
        row.addWidget(add)
        row.addWidget(rem)
        row.addStretch(1)
        self.gcap = QLineEdit()
        self.gcap.setPlaceholderText("Podpis zaznaczonego zdjęcia")
        self.gcap.textChanged.connect(self._gallery_caption)
        box = QVBoxLayout()
        box.addWidget(self.glist)
        box.addLayout(row)
        box.addWidget(self.gcap)
        holder = QWidget()
        holder.setLayout(box)
        box.setContentsMargins(0, 0, 0, 0)
        self.form.addRow("Zdjęcia:", holder)
        self._gallery_fill()
        self._collect = lambda: {"images": self.images}

    def _gallery_fill(self, select=None):
        self.glist.blockSignals(True)
        self.glist.clear()
        for i, img in enumerate(self.images):
            item = QListWidgetItem(img.get("caption") or f"Zdjęcie {i + 1}")
            item.setData(Qt.UserRole, i)
            p = self._media().absolute(img["path"])
            if p and p.is_file():
                pm = QPixmap(str(p))
                if not pm.isNull():
                    item.setIcon(QIcon(pm.scaled(72, 54, Qt.KeepAspectRatio, Qt.SmoothTransformation)))
            self.glist.addItem(item)
        if select is not None and 0 <= select < self.glist.count():
            self.glist.setCurrentRow(select)
        self.glist.blockSignals(False)
        self._gallery_selected(self.glist.currentRow())

    def _gallery_add(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Wybierz zdjęcia", "", file_filter("photos"))
        for path in paths:
            rel = import_with_message(self, self._media(), path, "photos")
            if rel:
                self.images.append({"path": rel, "caption": ""})
        self._gallery_fill(select=len(self.images) - 1)

    def _gallery_remove(self):
        row = self.glist.currentRow()
        if 0 <= row < len(self.images):
            del self.images[row]
            self._gallery_fill(select=min(row, len(self.images) - 1))

    def _gallery_reordered(self):
        order = [self.glist.item(i).data(Qt.UserRole) for i in range(self.glist.count())]
        self.images = [self.images[i] for i in order]
        self._gallery_fill(select=self.glist.currentRow())

    def _gallery_selected(self, row):
        self.gcap.blockSignals(True)
        self.gcap.setEnabled(0 <= row < len(self.images))
        self.gcap.setText(self.images[row].get("caption", "") if 0 <= row < len(self.images) else "")
        self.gcap.blockSignals(False)

    def _gallery_caption(self, text):
        row = self.glist.currentRow()
        if 0 <= row < len(self.images):
            self.images[row]["caption"] = text
            self.glist.item(row).setText(text or f"Zdjęcie {row + 1}")

    def _build_voucher(self):
        b = self.block
        self.name = QLineEdit(b["name"])
        self.desc = FormatTextEdit(b["description"], 90)
        self.pick = MediaPicker(self._media(), "photos", b["image"])
        self.terms = QLineEdit(b["terms"])
        self.valid = QLineEdit(b["valid_until"])
        self.valid.setPlaceholderText("np. 31.03.2027 albo „bezterminowo” (zostaw puste, jeśli nie dotyczy)")
        self.instr = QLineEdit(b["instructions"])
        self.form.addRow("Nazwa vouchera:", self.name)
        self.form.addRow("Opis:", self.desc)
        self.form.addRow("Grafika:", self.pick)
        self.form.addRow("Warunki:", self.terms)
        self.form.addRow("Ważny do:", self.valid)
        self.form.addRow("Jak zrealizować:", self.instr)
        self._collect = lambda: {"name": self.name.text(), "description": self.desc.text(),
                                 "image": self.pick.value(), "terms": self.terms.text(),
                                 "valid_until": self.valid.text().strip(), "instructions": self.instr.text()}

    def _build_button(self):
        b = self.block
        self.label = QLineEdit(b["label"])
        self.action = QComboBox()
        for key, text in BUTTON_ACTIONS.items():
            self.action.addItem(text, key)
        self.action.setCurrentIndex(max(0, self.action.findData(b["action"])))
        self.mtitle = QLineEdit(b["message_title"])
        self.mbody = FormatTextEdit(b["message_body"], 110)
        self.reveal_blocks = b["reveal_blocks"]
        self.reveal = BlockListEditor(self.reveal_blocks, self.session, self.window_ref, "Odsłonięta zawartość")
        self.form.addRow("Tekst przycisku:", self.label)
        self.form.addRow("Po kliknięciu:", self.action)
        self.row_mt = self._row("Tytuł wiadomości:", self.mtitle)
        self.row_mb = self._row("Wiadomość:", self.mbody)
        self.row_rv = self._row("Odsłaniana zawartość:", self.reveal)
        self.action.currentIndexChanged.connect(self._button_mode)
        self._button_mode()
        self._collect = lambda: {"label": self.label.text(), "action": self.action.currentData(),
                                 "message_title": self.mtitle.text(), "message_body": self.mbody.text(),
                                 "reveal_blocks": self.reveal_blocks}

    def _row(self, label, widget):
        lab = QLabel(label)
        self.form.addRow(lab, widget)
        return lab, widget

    def _button_mode(self):
        msg = self.action.currentData() == "message"
        for (lab, w), show in ((self.row_mt, msg), (self.row_mb, msg), (self.row_rv, not msg)):
            lab.setVisible(show)
            w.setVisible(show)

    def _build_decoration(self):
        b = self.block
        self.style_box = QComboBox()
        for key, text in DECORATION_STYLES.items():
            self.style_box.addItem(text, key)
        self.style_box.setCurrentIndex(max(0, self.style_box.findData(b["style"])))
        self.pick = MediaPicker(self._media(), "photos", b["image"])
        self.form.addRow("Ozdoba:", self.style_box)
        self.form.addRow("Własna grafika (opcjonalnie):", self.pick)
        self._collect = lambda: {"style": self.style_box.currentData(), "image": self.pick.value()}

    def _build_spotify(self):
        from app.services.spotify import SpotifyError, fetch_track_info, normalize_spotify_url
        b = self.block
        self.url = QLineEdit(b["url"])
        self.url.setPlaceholderText("Wklej link ze Spotify, np. https://open.spotify.com/track/…")
        self.fetch_btn = QPushButton("Pobierz tytuł i okładkę ze Spotify")
        self.title = QLineEdit(b["title"])
        self.artist = QLineEdit(b["artist"])
        self.caption = QLineEdit(b["caption"])
        self.pick = MediaPicker(self._media(), "photos", b["cover"])
        self.form.addRow("Link do piosenki:", self.url)
        self.form.addRow("", self.fetch_btn)
        note = QLabel("Przycisk powyżej jest opcjonalny (wymaga internetu): uzupełni tytuł i okładkę. "
                      "Zawsze możesz wpisać je ręcznie i wybrać własne zdjęcie.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#8a5a68;font-size:12px;")
        self.form.addRow("", note)
        self.form.addRow("Tytuł piosenki:", self.title)
        self.form.addRow("Wykonawca:", self.artist)
        self.form.addRow("Podpis nad płytą:", self.caption)
        self.form.addRow("Okładka na płycie:", self.pick)
        tip = QLabel("Płyta kręci się w aplikacji, a muzyka gra w Spotify po kliknięciu „Posłuchaj”. "
                     "Na jej komputerze musi być internet i Spotify (aplikacja albo przeglądarka).")
        tip.setWordWrap(True)
        tip.setStyleSheet("color:#8a5a68;font-size:12px;")
        self.form.addRow("", tip)

        def fetch():
            link = normalize_spotify_url(self.url.text())
            if not link:
                QMessageBox.warning(self, "Link Spotify", "Wklej najpierw poprawny link ze Spotify.")
                return
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                info = fetch_track_info(link)
            except SpotifyError as e:
                QApplication.restoreOverrideCursor()
                QMessageBox.warning(self, "Spotify", str(e))
                return
            QApplication.restoreOverrideCursor()
            if info["title"] and not self.title.text().strip():
                self.title.setText(info["title"])
            if info["thumbnail"] and not self.pick.value():
                import tempfile
                from pathlib import Path
                with tempfile.TemporaryDirectory() as d:
                    tmp = Path(d) / "okladka.jpg"
                    tmp.write_bytes(info["thumbnail"])
                    rel = import_with_message(self, self._media(), tmp, "photos")
                if rel:
                    self.pick.set_value(rel)
            QMessageBox.information(self, "Spotify", "Gotowe — uzupełniłem to, co udało się pobrać. "
                                                     "Wykonawcę wpisz ręcznie.")
        self.fetch_btn.clicked.connect(fetch)

        def validate():
            if self.url.text().strip() and not normalize_spotify_url(self.url.text()):
                return ("To nie wygląda na link ze Spotify. Skopiuj go w Spotify: prawy przycisk na piosence → "
                        "Udostępnij → Kopiuj link do utworu. Albo zostaw pole puste.")
            return ""
        self._validate = validate
        self._collect = lambda: {"url": normalize_spotify_url(self.url.text()) or "", "title": self.title.text(),
                                 "artist": self.artist.text(), "caption": self.caption.text(),
                                 "cover": self.pick.value()}
