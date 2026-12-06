from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton, QVBoxLayout

from app.games.common import GameBase, label, pill_style
from app.games.quiz.model import QuizRun


class QuizWidget(GameBase):
    def __init__(self, cfg, ctx, session=None, day_id=None, parent=None):
        super().__init__(cfg, ctx, session, day_id, parent)
        self.lay = QVBoxLayout(self)
        self.lay.setSpacing(12)
        self.progress = label("", 14, self.pal.rose, italic=True)
        self.question = label("", 26, self.pal.bordo, bold=True)
        self.feedback = label("", 18, self.pal.bordo, italic=True)
        self.next_btn = QPushButton("Dalej")
        self.next_btn.setStyleSheet(pill_style(self.pal, big=True))
        self.next_btn.clicked.connect(self._next)
        self.answer_buttons = []
        self.lay.addWidget(self.progress)
        self.lay.addWidget(self.question)
        self.answers_box = QVBoxLayout()
        self.lay.addLayout(self.answers_box)
        self.lay.addWidget(self.feedback)
        self.lay.addWidget(self.next_btn, alignment=Qt.AlignCenter)
        self.lay.addStretch(1)
        self._start()

    def _start(self):
        self.run = QuizRun(self.cfg)
        self._last = None
        if self.run.total == 0:
            self.question.setText("Ten quiz nie ma jeszcze poprawnych pytań. Dodaj je w panelu administratora.")
            self.progress.setText("")
            self.next_btn.hide()
            return
        self._show()

    def _clear_buttons(self):
        for b in self.answer_buttons:
            self._discard(b)
        self.answer_buttons = []

    def _discard(self, b):
        """Bezpieczne usunięcie przycisku: najpierw odpięcie od rodzica (inaczej crash przy zwalnianiu pamięci)."""
        self.answers_box.removeWidget(b)
        b.hide()
        b.setParent(None)
        b.deleteLater()

    def _show(self):
        q = self.run.current()
        self._clear_buttons()
        self.progress.setText(f"Pytanie {self.run.index + 1} z {self.run.total}")
        self.question.setText(q["text"])
        self.feedback.setText("")
        self.next_btn.hide()
        for i, text in enumerate(q["answers"]):
            b = QPushButton(text)
            b.setCursor(Qt.PointingHandCursor)
            b.setStyleSheet(pill_style(self.pal, big=True, outline=True))
            b.clicked.connect(lambda _=False, idx=i: self._answer(idx))
            self.answers_box.addWidget(b)
            b.show()
            self.answer_buttons.append(b)

    def _answer(self, idx):
        r = self.run.answer(idx)
        self._last = r
        color = "#2e7d4f" if r["correct"] else "#a03048"
        self.feedback.setStyleSheet(f"color:{color};background:transparent;")
        self.feedback.setText(r["message"] or ("Dobrze!" if r["correct"] else "To nie ta odpowiedź."))
        if r["advance"]:
            for b in self.answer_buttons:
                b.setEnabled(False)
            last = self.run.index + 1 >= self.run.total
            self.next_btn.setText("Zakończ" if last else "Dalej")
            self.next_btn.show()
        else:
            self.answer_buttons[idx].setEnabled(False)  # tryb łatwy: można spróbować innej odpowiedzi

    def _next(self):
        self.run.advance()
        if not self.run.finished:
            self._show()
            return
        self._clear_buttons()
        self.next_btn.hide()
        if self.run.passed():
            self.completed.emit(f"Wynik: {self.run.percent()}%")
            return
        self.progress.setText("")
        self.question.setText(f"Wynik: {self.run.percent()}%. Tym razem nie wystarczy — spróbujmy jeszcze raz!")
        self.feedback.setText("")
        again = QPushButton("Spróbuj jeszcze raz")
        again.setStyleSheet(pill_style(self.pal, big=True))
        again.clicked.connect(lambda: self._retry(again))
        self.answers_box.addWidget(again)
        self.answer_buttons.append(again)
        again.show()

    def _retry(self, again):
        self.answer_buttons = [b for b in self.answer_buttons if b is not again]
        self._discard(again)
        self._start()
