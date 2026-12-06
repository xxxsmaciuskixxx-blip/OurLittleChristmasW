"""Zakładka „Gry” w panelu administratora: konfiguracja i test każdej z sześciu gier."""
import copy
import random

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
                               QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidgetItem, QMessageBox,
                               QPlainTextEdit, QPushButton, QRadioButton, QScrollArea, QSpinBox,
                               QTabWidget, QVBoxLayout, QWidget)

from app.admin.block_editor import BlockListEditor
from app.admin.pages import _hint, _scrolled
from app.admin.widgets import Autosaver, MediaPicker, ReorderList
from app.games.maze.model import SIZE_LABELS, maze_for
from app.games.quiz.model import DIFFICULTY
from app.models.blocks import new_id
from app.models.defaults import GAMES
from app.utils.theme import palette_from_settings


# ---------------- uniwersalna lista elementów (pytania, rundy, pola koła) ----------------
class ItemListEditor(QWidget):
    def __init__(self, items, summary, make_new, edit, on_change, noun, parent=None):
        super().__init__(parent)
        self.items, self.summary, self.make_new, self.edit_fn = items, summary, make_new, edit
        self.on_change, self.noun = on_change, noun
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.list = ReorderList()
        self.list.setMinimumHeight(130)
        self.list.orderChanged.connect(self._reordered)
        self.list.itemDoubleClicked.connect(lambda _i: self.edit_selected())
        lay.addWidget(self.list)
        row = QHBoxLayout()
        self.buttons = {}
        for key, text, slot in (("add", f"＋ Dodaj {noun}", self.add), ("edit", "Edytuj", self.edit_selected),
                                ("dup", "Duplikuj", self.duplicate), ("del", "Usuń", self.delete),
                                ("up", "▲", lambda: self.move(-1)), ("down", "▼", lambda: self.move(1))):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, s=slot: s())
            row.addWidget(b)
            self.buttons[key] = b
        row.addStretch(1)
        lay.addLayout(row)
        self.list.currentRowChanged.connect(self._buttons)
        self.reload()

    def reload(self, select_id=None):
        self.list.blockSignals(True)
        self.list.clear()
        for i, it in enumerate(self.items):
            item = QListWidgetItem(f"{i + 1}.  {self.summary(it)}")
            item.setData(Qt.UserRole, it["id"])
            self.list.addItem(item)
            if select_id and it["id"] == select_id:
                self.list.setCurrentItem(item)
        self.list.blockSignals(False)
        self._buttons()

    def _current(self):
        row = self.list.currentRow()
        return row if 0 <= row < len(self.items) else -1

    def _buttons(self, *_):
        has = self._current() >= 0
        for k in ("edit", "dup", "del", "up", "down"):
            self.buttons[k].setEnabled(has)

    def add(self):
        item = self.make_new()
        self.items.append(item)
        self.reload(select_id=item["id"])
        if not self.edit_fn(item):
            self.items.remove(item)
            self.reload()
            return
        self.reload(select_id=item["id"])
        self.on_change()

    def edit_selected(self):
        i = self._current()
        if i >= 0 and self.edit_fn(self.items[i]):
            self.reload(select_id=self.items[i]["id"])
            self.on_change()

    def duplicate(self):
        i = self._current()
        if i < 0:
            return
        clone = copy.deepcopy(self.items[i])
        clone["id"] = new_id()
        for b in clone.get("reward", {}).get("blocks", []):
            from app.models.blocks import regenerate_ids
            regenerate_ids(b)
        self.items.insert(i + 1, clone)
        self.reload(select_id=clone["id"])
        self.on_change()

    def delete(self):
        i = self._current()
        if i >= 0 and QMessageBox.question(self, "Usuń", f"Na pewno usunąć ten element ({self.noun})?") == QMessageBox.Yes:
            del self.items[i]
            self.reload()
            self.on_change()

    def move(self, d):
        i = self._current()
        if i < 0 or not (0 <= i + d < len(self.items)):
            return
        self.items[i], self.items[i + d] = self.items[i + d], self.items[i]
        self.reload(select_id=self.items[i + d]["id"])
        self.on_change()

    def _reordered(self):
        order = [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())]
        by_id = {it["id"]: it for it in self.items}
        self.items[:] = [by_id[i] for i in order if i in by_id]
        self.reload()
        self.on_change()


# ---------------- okna edycji elementów ----------------
class _FormDialog(QDialog):
    def __init__(self, title, parent=None, size=(600, 420)):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(*size)
        self.form = QFormLayout()
        self.form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.lay = QVBoxLayout(self)
        self.lay.addLayout(self.form, 1)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Ok).setText("Gotowe")
        self.buttons.button(QDialogButtonBox.Cancel).setText("Anuluj")
        self.buttons.accepted.connect(self._try_accept)
        self.buttons.rejected.connect(self.reject)
        self.lay.addWidget(self.buttons)

    def validate(self) -> str:
        return ""

    def _try_accept(self):
        problem = self.validate()
        if problem:
            QMessageBox.warning(self, "Uzupełnij dane", problem)
            return
        self.accept()


class QuestionDialog(_FormDialog):
    def __init__(self, q, parent=None):
        super().__init__("Pytanie quizu", parent, (640, 460))
        self.q = q
        self.text = QLineEdit(q.get("text", ""))
        self.form.addRow("Pytanie:", self.text)
        self.answers, self.group = [], QButtonGroup(self)
        answers = list(q.get("answers", [])) + [""] * 4
        for i in range(4):
            row = QHBoxLayout()
            edit = QLineEdit(answers[i])
            edit.setPlaceholderText("Odpowiedź (puste = nie używaj)")
            radio = QRadioButton("poprawna")
            self.group.addButton(radio, i)
            row.addWidget(edit, 1)
            row.addWidget(radio)
            self.answers.append(edit)
            self.form.addRow(f"Odpowiedź {i + 1}:", row)
        self.group.button(min(max(q.get("correct", 0), 0), 3)).setChecked(True)
        self.ok_msg = QLineEdit(q.get("msg_correct", ""))
        self.ok_msg.setPlaceholderText("puste = komunikat domyślny quizu")
        self.bad_msg = QLineEdit(q.get("msg_wrong", ""))
        self.bad_msg.setPlaceholderText("puste = komunikat domyślny quizu")
        self.form.addRow("Po dobrej odpowiedzi:", self.ok_msg)
        self.form.addRow("Po błędnej odpowiedzi:", self.bad_msg)

    def validate(self):
        if not self.text.text().strip():
            return "Wpisz treść pytania."
        filled = [i for i, e in enumerate(self.answers) if e.text().strip()]
        if len(filled) < 2:
            return "Wpisz co najmniej dwie odpowiedzi."
        if self.group.checkedId() not in filled:
            return "Zaznaczona jako poprawna odpowiedź jest pusta — wybierz poprawną spośród wpisanych."
        return ""

    def result(self):
        return {"text": self.text.text().strip(), "answers": [e.text().strip() for e in self.answers],
                "correct": self.group.checkedId(), "msg_correct": self.ok_msg.text(), "msg_wrong": self.bad_msg.text()}


class RoundDialog(_FormDialog):
    def __init__(self, r, parent=None):
        super().__init__("Runda „Co wybierasz?”", parent, (600, 380))
        self.fields = {}
        for key, label, ph in (("prompt", "Pytanie / hasło:", "np. Wieczór we dwoje:"),
                               ("option_a", "Opcja A:", ""), ("comment_a", "Komentarz po wyborze A:", ""),
                               ("option_b", "Opcja B:", ""), ("comment_b", "Komentarz po wyborze B:", "")):
            e = QLineEdit(r.get(key, ""))
            e.setPlaceholderText(ph)
            self.fields[key] = e
            self.form.addRow(label, e)

    def validate(self):
        if not self.fields["option_a"].text().strip() or not self.fields["option_b"].text().strip():
            return "Wpisz obie opcje (A i B)."
        return ""

    def result(self):
        return {k: e.text() for k, e in self.fields.items()}


# ---------------- zakładka Gry ----------------
class GamesPage(QWidget):
    def __init__(self, session, window, parent=None):
        super().__init__(parent)
        self.session, self.window_ref = session, window
        self.store = session.store
        self.saver = Autosaver(self.store.save_games, self)
        lay = QVBoxLayout(self)
        lay.addWidget(_hint("Tu ustawiasz sześć gier. Każda ma własną konfigurację i własną nagrodę za ukończenie. "
                            "Którą grę ma dany dzień, wybierasz w zakładce „Dni i nagrody”."))
        self.tabs = QTabWidget()
        builders = {"puzzle": self._puzzle, "quiz": self._quiz, "choices": self._choices,
                    "scratch": self._scratch, "hearts": self._hearts, "maze": self._maze}
        for gid, name in GAMES.items():
            self.tabs.addTab(_scrolled(self._build_tab(gid, builders[gid])), name)
        lay.addWidget(self.tabs, 1)

    # ---- wspólny szkielet zakładki ----
    def _build_tab(self, gid, specific):
        cfg = self.store.games[gid]
        body = QWidget()
        lay = QVBoxLayout(body)
        common = QGroupBox("Teksty")
        f = QFormLayout(common)
        intro = QLineEdit(cfg.get("intro", ""))
        success = QLineEdit(cfg.get("success_message", ""))
        intro.textChanged.connect(lambda t: self._set(cfg, "intro", t))
        success.textChanged.connect(lambda t: self._set(cfg, "success_message", t))
        f.addRow("Wskazówka nad grą:", intro)
        f.addRow("Komunikat po wygranej:", success)
        lay.addWidget(common)
        settings = QGroupBox("Ustawienia gry")
        sl = QVBoxLayout(settings)
        specific(cfg, sl)
        lay.addWidget(settings)
        reward = QGroupBox("Nagroda za ukończenie gry (bloki)")
        rl = QVBoxLayout(reward)
        blocks = cfg.setdefault("reward", {"blocks": []}).setdefault("blocks", [])
        rl.addWidget(BlockListEditor(blocks, self.session, self.window_ref, f"Nagroda: {GAMES[gid]}",
                                     on_change=self.saver.touch))
        lay.addWidget(reward)
        row = QHBoxLayout()
        test = QPushButton("▶ Przetestuj grę")
        test.clicked.connect(lambda: self.test_game(gid))
        row.addWidget(test)
        row.addWidget(_hint("Test niczego nie zapisuje w postępie."), 1)
        lay.addLayout(row)
        lay.addStretch(1)
        return body

    def _set(self, cfg, key, value):
        cfg[key] = value
        self.saver.touch()

    def test_game(self, gid):
        from app.games.common import GameDialog
        from app.screens.reward_dialog import RewardDialog
        self.saver.flush()
        pal = palette_from_settings(self.store.settings)
        dlg = GameDialog(self.session, gid, self.store.games[gid], pal, preview=True, parent=self.window_ref)
        if dlg.exec() == QDialog.Accepted and dlg.finished_ok:
            blocks = list(self.store.games[gid].get("reward", {}).get("blocks", []))
            RewardDialog(self.session, blocks, pal, GAMES[gid], "Podgląd nagrody", parent=self.window_ref).exec()

    def _combo(self, cfg, key, options, sl, label, current=None):
        row = QFormLayout()
        box = QComboBox()
        for value, text in options:
            box.addItem(text, value)
        box.setCurrentIndex(max(0, box.findData(cfg.get(key) if current is None else current)))
        box.currentIndexChanged.connect(lambda _i: self._set(cfg, key, box.currentData()))
        row.addRow(label, box)
        sl.addLayout(row)
        return box

    # ---- poszczególne gry ----
    def _puzzle(self, cfg, sl):
        pick = MediaPicker(self.session.media, "photos", cfg.get("photo"))
        pick.changed.connect(lambda: self._set(cfg, "photo", pick.value()))
        f = QFormLayout()
        f.addRow("Zdjęcie do ułożenia:", pick)
        sl.addLayout(f)
        self._combo(cfg, "pieces", [(9, "9 elementów (łatwe)"), (16, "16 elementów"), (25, "25 elementów (trudne)")],
                    sl, "Liczba elementów:")
        sl.addWidget(_hint("Bez zdjęcia gra używa ozdobnego obrazka zastępczego. Najlepiej wybierz wasze wspólne zdjęcie."))

    def _quiz(self, cfg, sl):
        self._combo(cfg, "difficulty", [(k, v["label"]) for k, v in DIFFICULTY.items()], sl, "Poziom trudności:")
        f = QFormLayout()
        n = QSpinBox()
        n.setRange(0, 50)
        n.setValue(int(cfg.get("num_questions", 0)))
        n.setSpecialValueText("wszystkie pytania")
        n.valueChanged.connect(lambda v: self._set(cfg, "num_questions", v))
        ok = QLineEdit(cfg.get("msg_correct", ""))
        bad = QLineEdit(cfg.get("msg_wrong", ""))
        ok.textChanged.connect(lambda t: self._set(cfg, "msg_correct", t))
        bad.textChanged.connect(lambda t: self._set(cfg, "msg_wrong", t))
        f.addRow("Ile pytań zadać:", n)
        f.addRow("Komunikat po dobrej odpowiedzi:", ok)
        f.addRow("Komunikat po błędnej odpowiedzi:", bad)
        sl.addLayout(f)
        sl.addWidget(_hint("Jeśli zadajesz mniej pytań, niż masz w puli, każdy raz losowane są inne."))

        def edit(q):
            d = QuestionDialog(q, self)
            if d.exec() != QDialog.Accepted:
                return False
            q.update(d.result())
            return True
        sl.addWidget(ItemListEditor(
            cfg["questions"], lambda q: q.get("text", "") or "(puste pytanie)",
            lambda: {"id": new_id(), "text": "", "answers": ["", ""], "correct": 0, "msg_correct": "", "msg_wrong": ""},
            edit, self.saver.touch, "pytanie"))

    def _choices(self, cfg, sl):
        f = QFormLayout()
        fin = QLineEdit(cfg.get("final_message", ""))
        fin.textChanged.connect(lambda t: self._set(cfg, "final_message", t))
        f.addRow("Komunikat końcowy:", fin)
        sl.addLayout(f)

        def edit(r):
            d = RoundDialog(r, self)
            if d.exec() != QDialog.Accepted:
                return False
            r.update(d.result())
            return True
        sl.addWidget(ItemListEditor(
            cfg["rounds"], lambda r: f"{r.get('prompt', '')}  [{r.get('option_a', '')}  /  {r.get('option_b', '')}]",
            lambda: {"id": new_id(), "prompt": "", "option_a": "", "option_b": "", "comment_a": "", "comment_b": ""},
            edit, self.saver.touch, "rundę"))

    def _scratch(self, cfg, sl):
        f = QFormLayout()
        text = QPlainTextEdit(cfg.get("hidden_text", ""))
        text.setMinimumHeight(80)
        text.textChanged.connect(lambda: self._set(cfg, "hidden_text", text.toPlainText()))
        img = MediaPicker(self.session.media, "photos", cfg.get("hidden_image"))
        img.changed.connect(lambda: self._set(cfg, "hidden_image", img.value()))
        cover = QLineEdit(cfg.get("cover_text", ""))
        cover.textChanged.connect(lambda t: self._set(cfg, "cover_text", t))
        thr = QSpinBox()
        thr.setRange(20, 90)
        thr.setSuffix(" %")
        thr.setValue(int(cfg.get("threshold", 55)))
        thr.valueChanged.connect(lambda v: self._set(cfg, "threshold", v))
        f.addRow("Ukryty tekst:", text)
        f.addRow("Ukryte zdjęcie (opcjonalnie):", img)
        f.addRow("Napis na zdrapce:", cover)
        f.addRow("Ile trzeba zdrapać:", thr)
        sl.addLayout(f)
        sl.addWidget(_hint("Gdy zdrapie się tyle procent powierzchni, zdrapka odsłania się do końca i pokazuje nagrodę."))

    def _hearts(self, cfg, sl):
        from app.games.hearts.model import MAX_COUNT, MIN_COUNT, HeartsRun, active_spots, clamp_count
        from app.games.hearts.widget import SceneView
        pal = palette_from_settings(self.store.settings)
        f = QFormLayout()
        count = QSpinBox()
        count.setRange(MIN_COUNT, MAX_COUNT)
        count.setValue(clamp_count(cfg.get("count", 10)))
        hints = QSpinBox()
        hints.setRange(0, 10)
        hints.setValue(int(cfg.get("hints", 3)))
        seed = QSpinBox()
        seed.setRange(1, 99999)
        seed.setValue(int(cfg.get("seed", 5)))
        rnd = QPushButton("Losuj nowy układ")
        rnd.clicked.connect(lambda: seed.setValue(random.randint(1, 99999)))
        seed_row = QHBoxLayout()
        seed_row.addWidget(seed)
        seed_row.addWidget(rnd)
        seed_row.addStretch(1)
        f.addRow(f"Ile serduszek ukryć (od {MIN_COUNT} do {MAX_COUNT}):", count)
        f.addRow("Ile podpowiedzi dostanie:", hints)
        f.addRow("Numer układu (które kryjówki):", seed_row)
        sl.addLayout(f)
        run = HeartsRun(active_spots(count.value(), seed.value()))
        preview = SceneView(run, pal, animate=False, reveal=True)
        preview.setFixedSize(620, 392)
        self.hearts_preview = preview
        where = QLabel()
        where.setWordWrap(True)
        where.setStyleSheet("color:#8a5a68;")

        def refresh(*_):
            cfg["count"], cfg["hints"], cfg["seed"] = count.value(), hints.value(), seed.value()
            spots = active_spots(cfg["count"], cfg["seed"])
            preview.set_run(HeartsRun(spots))
            where.setText("Ukryte: " + ", ".join(s["where"] for s in spots) + ".")
            self.saver.touch()
        for w in (count, hints, seed):
            w.valueChanged.connect(refresh)
        sl.addWidget(_hint("Podgląd kryjówek (żółte kółka widzisz tylko Ty — ona zobaczy sam obrazek):"))
        sl.addWidget(preview, alignment=Qt.AlignLeft)
        sl.addWidget(where)
        where.setText("Ukryte: " + ", ".join(s["where"] for s in run.spots) + ".")
        sl.addWidget(_hint("Ten sam numer układu daje zawsze te same kryjówki. Znalezione serduszka zapisują się "
                           "od razu, więc zamknięcie gry w połowie niczego nie traci."))

    def _maze(self, cfg, sl):
        size_box = self._combo(cfg, "difficulty", list(SIZE_LABELS.items()), sl, "Rozmiar labiryntu:")
        row = QHBoxLayout()
        seed = QSpinBox()
        seed.setRange(1, 99999)
        seed.setValue(int(cfg.get("seed", 1)))
        seed.valueChanged.connect(lambda v: self._set(cfg, "seed", v))
        rnd = QPushButton("Losuj nowy układ")
        rnd.clicked.connect(lambda: seed.setValue(random.randint(1, 99999)))
        row.addWidget(QLabel("Numer układu:"))
        row.addWidget(seed)
        row.addWidget(rnd)
        row.addStretch(1)
        sl.addLayout(row)
        from app.games.maze.widget import MazeBoard
        pal = palette_from_settings(self.store.settings)
        preview = MazeBoard(maze_for(cfg), pal, lambda: None, interactive=False, animate=False)
        preview.setFixedSize(300, 300)
        sl.addWidget(preview, alignment=Qt.AlignLeft)

        def refresh(*_):
            from PySide6.QtCore import QPointF
            preview.maze = maze_for(cfg)
            preview.pos = preview.maze.start
            preview.draw_pos = QPointF(*preview.maze.start)
            preview.update()
        seed.valueChanged.connect(refresh)
        size_box.currentIndexChanged.connect(refresh)
        self.maze_preview = preview
        sl.addWidget(_hint("Ten sam numer układu daje zawsze ten sam labirynt. Podgląd pokazuje, jak wygląda."))

    def flush(self):
        self.saver.flush()
