"""Punkt wejścia aplikacji „Our Little Christmas”."""
import argparse
import sys
from datetime import date

from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox

from app.screens.main_screen import MainScreen
from app.services.music import MusicPlayer
from app.services.data_store import DataStore
from app.services.session import Session
from app.utils.icon import make_app_icon
from app.utils.paths import data_dir


class MainWindow(QMainWindow):
    def __init__(self, session):
        super().__init__()
        self.session = session
        self.setWindowTitle(session.store.settings["app_name"])
        self.resize(1100, 820)
        self.setMinimumSize(560, 520)
        self.music = MusicPlayer(session)
        self.screen_widget = MainScreen(session, self)
        self.setCentralWidget(self.screen_widget)
        QShortcut(QKeySequence("Ctrl+Shift+A"), self, activated=self.open_admin)
        QShortcut(QKeySequence("F11"), self, activated=self.toggle_fullscreen)
        QShortcut(QKeySequence("Ctrl+Meta+F"), self, activated=self.toggle_fullscreen)
        QShortcut(QKeySequence("Esc"), self, activated=self._leave_fullscreen)
        if session.store.settings.get("fullscreen_start"):
            self.showFullScreen()
        self.music.apply_settings()

    def rebuild(self):
        """Odbudowuje ekran główny (po zmianie ustawień, kolorów, trybu testowego itd.)."""
        self.setWindowTitle(self.session.store.settings["app_name"])
        self.screen_widget = MainScreen(self.session, self)
        self.setCentralWidget(self.screen_widget)
        self.music.apply_settings()

    def open_admin(self):
        from app.admin.admin_dialog import AdminDialog, ask_password
        if not ask_password(self, self.session.store):
            return
        if self.session.store.admin.get("must_change"):
            QMessageBox.information(self, "Panel administratora",
                                    "Używasz hasła domyślnego. Ustaw własne w zakładce „Narzędzia i hasło”.")
        AdminDialog(self.session, self).exec()
        self.rebuild()

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def _leave_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()


def parse_args(argv):
    ap = argparse.ArgumentParser(description="Our Little Christmas")
    ap.add_argument("--test-date", help="tryb testowy: udawana data, np. 2026-12-10")
    ap.add_argument("--demo", action="store_true",
                    help="demo: tymczasowe dane z przykładami wszystkich bloków (nic nie jest zapisywane)")
    ap.add_argument("--selftest", action="store_true", help="sprawdza, czy aplikacja działa (do budowania)")
    ap.add_argument("--unlock-all", action="store_true", help="tryb testowy: odblokuj wszystkie dni")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv if argv is not None else sys.argv[1:])
    from app.utils.crashlog import install as install_crashlog
    install_crashlog(show_dialog=not args.selftest)
    if args.selftest:
        from app.selftest import run_selftest
        return run_selftest()
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("Our Little Christmas")
    app.setWindowIcon(make_app_icon())
    try:
        if args.demo:
            from app.services.demo import build_demo_store
            store = build_demo_store()
            args.unlock_all = True
        else:
            root = data_dir()
            from app.services.bootstrap import import_startup_backup
            import_startup_backup(root)  # tylko przy pierwszym uruchomieniu i tylko, gdy kopia jest wbudowana
            store = DataStore(root)
    except Exception as e:  # np. brak uprawnień do katalogu danych
        QMessageBox.critical(None, "Błąd", f"Nie można otworzyć danych aplikacji:\n{e}")
        return 1
    if not args.demo:
        try:  # lekka kopia dzienna; błąd kopii nigdy nie blokuje uruchomienia aplikacji
            from app.services.backup_service import auto_backup
            auto_backup(store.root)
        except Exception:
            pass
    test_date = date.fromisoformat(args.test_date) if args.test_date else None
    test_mode = bool(test_date or args.unlock_all)
    session = Session(store, test_mode=test_mode, test_date=test_date, unlock_all=args.unlock_all)
    window = MainWindow(session)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
