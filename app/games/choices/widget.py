from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout

from app.games.common import GameBase, label, pill_style


class ChoicesWidget(GameBase):
    def __init__(self, cfg, ctx, session=None, day_id=None, parent=None):
        super().__init__(cfg, ctx, session, day_id, parent)
        self.rounds = [r for r in cfg.get("rounds", []) if r.get("option_a") and r.get("option_b")]
        self.index = 0
        lay = QVBoxLayout(self)
        lay.setSpacing(14)
        self.progress = label("", 14, self.pal.rose, italic=True)
        self.prompt = label("", 28, self.pal.bordo, bold=True)
        lay.addWidget(self.progress)
        lay.addWidget(self.prompt)
        row = QHBoxLayout()
        row.setSpacing(18)
        self.btn_a, self.btn_b = QPushButton(), QPushButton()
        for b, side in ((self.btn_a, "a"), (self.btn_b, "b")):
            b.setCursor(Qt.PointingHandCursor)
            b.setMinimumHeight(150)
            b.setStyleSheet(self._card_style())
            b.clicked.connect(lambda _=False, s=side: self._choose(s))
            row.addWidget(b, 1)
        lay.addLayout(row, 1)
        self.comment = label("", 20, self.pal.bordo, italic=True)
        lay.addWidget(self.comment)
        self.next_btn = QPushButton("Dalej")
        self.next_btn.setStyleSheet(pill_style(self.pal, big=True))
        self.next_btn.clicked.connect(self._next)
        lay.addWidget(self.next_btn, alignment=Qt.AlignCenter)
        if not self.rounds:
            self.prompt.setText("Ta gra nie ma jeszcze rund. Dodaj je w panelu administratora.")
            for w in (self.btn_a, self.btn_b, self.next_btn):
                w.hide()
            return
        self._show()

    def _card_style(self, chosen=False):
        p = self.pal
        bg, fg = (p.rose, p.cream) if chosen else ("white", p.bordo)
        return (f"QPushButton{{background:{bg};color:{fg};border:3px solid {p.gold};border-radius:24px;"
                f"font:bold 22px Georgia;padding:16px;}}QPushButton:hover{{background:{p.light_rose};color:{p.bordo};}}"
                f"QPushButton:disabled{{background:{bg};color:{fg};}}")

    def _show(self):
        r = self.rounds[self.index]
        self.progress.setText(f"Runda {self.index + 1} z {len(self.rounds)}")
        self.prompt.setText(r.get("prompt", "Co wybierasz?"))
        self.btn_a.setText(r["option_a"])
        self.btn_b.setText(r["option_b"])
        for b in (self.btn_a, self.btn_b):
            b.setEnabled(True)
            b.setStyleSheet(self._card_style())
        self.comment.setText("")
        self.next_btn.hide()

    def _choose(self, side):
        r = self.rounds[self.index]
        chosen, other = (self.btn_a, self.btn_b) if side == "a" else (self.btn_b, self.btn_a)
        chosen.setStyleSheet(self._card_style(True))
        for b in (self.btn_a, self.btn_b):
            b.setEnabled(False)
        self.comment.setText(r.get(f"comment_{side}", ""))
        self.next_btn.setText("Zakończ" if self.index + 1 >= len(self.rounds) else "Dalej")
        self.next_btn.show()

    def _next(self):
        self.index += 1
        if self.index >= len(self.rounds):
            self.completed.emit(self.cfg.get("final_message", ""))
        else:
            self._show()
