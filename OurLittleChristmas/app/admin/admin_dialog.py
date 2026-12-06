"""Okno panelu administratora (zabezpieczone hasłem)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget,
                               QMessageBox, QPushButton, QStackedWidget, QVBoxLayout)

from app.admin.games_page import GamesPage
from app.admin.pages import DaysPage, LookPage, MediaPage, ToolsPage

STYLE = """
QDialog{background:#FFF5E9;}
QLabel{color:#6F233D;}
QLineEdit,QPlainTextEdit,QComboBox,QDateEdit,QSpinBox{background:white;color:#3a1a24;border:1px solid #C95D78;border-radius:8px;padding:5px;}
QListWidget{background:white;color:#3a1a24;border:1px solid #F4DDE2;border-radius:8px;}
QListWidget::item{padding:6px;}
QListWidget::item:selected{background:#C95D78;color:white;}
QListWidget::item:selected:!active{background:#E7C4CC;color:#3a1a24;}
QPushButton,QToolButton{background:#C95D78;color:white;border:none;border-radius:12px;padding:7px 14px;}
QPushButton:hover,QToolButton:hover{background:#B04A66;}
QPushButton:disabled{background:#d9b8c1;}
QCheckBox{color:#6F233D;}
QGroupBox{border:1px solid #E7C4CC;border-radius:10px;margin-top:14px;padding:12px 8px 8px 8px;color:#6F233D;font-weight:bold;}
QGroupBox::title{subcontrol-origin:margin;left:12px;padding:0 5px;}
QTabWidget::pane{border:1px solid #F4DDE2;border-radius:8px;}
QTabBar::tab{background:#F4DDE2;color:#6F233D;padding:7px 16px;border-top-left-radius:8px;border-top-right-radius:8px;}
QTabBar::tab:selected{background:#C95D78;color:white;}
QMessageBox,QInputDialog{background:#FFF5E9;}
"""


def ask_password(window, store) -> bool:
    for attempt in range(3):
        pw, ok = QInputDialog.getText(window, "Panel administratora", "Podaj hasło:" if attempt == 0
                                      else "Nieprawidłowe hasło. Spróbuj jeszcze raz:", QLineEdit.Password)
        if not ok:
            return False
        if store.check_admin_password(pw):
            return True
    QMessageBox.warning(window, "Panel administratora", "Trzy błędne próby. Spróbuj ponownie później.")
    return False


class AdminDialog(QDialog):
    PAGES = (("Dni i nagrody", DaysPage), ("Gry", GamesPage), ("Wygląd i teksty", LookPage),
             ("Media", MediaPage), ("Narzędzia i hasło", ToolsPage))

    def __init__(self, session, window):
        super().__init__(window)
        self.setWindowTitle("Panel administratora")
        self.setStyleSheet(STYLE)
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, True)
        self.resize(1100, 760)
        root = QVBoxLayout(self)
        body = QHBoxLayout()
        side = QVBoxLayout()
        self.menu = QListWidget()
        self.menu.setFixedWidth(190)
        self.stack = QStackedWidget()
        self.pages = []
        for name, cls in self.PAGES:
            page = cls(session, window)
            self.pages.append(page)
            self.menu.addItem(name)
            self.stack.addWidget(page)
        self.menu.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.menu.setCurrentRow(0)
        side.addWidget(self.menu, 1)
        note = QLabel("Zmiany zapisują się automatycznie.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#8a5a68;font-size:12px;")
        side.addWidget(note)
        body.addLayout(side)
        body.addWidget(self.stack, 1)
        root.addLayout(body, 1)
        close = QPushButton("Zamknij panel")
        close.clicked.connect(self.accept)
        root.addWidget(close, alignment=Qt.AlignRight)

    def flush_all(self):
        for p in self.pages:
            if hasattr(p, "flush"):
                p.flush()

    def done(self, result):
        self.flush_all()
        super().done(result)
