"""Samotest: sprawdza, czy zbudowana aplikacja się uruchamia i czy ma wszystko, czego potrzebuje.
Uruchamiany w chmurze po zbudowaniu:  OurLittleChristmas --selftest
Pracuje na tymczasowych danych (nic nie dotyka prawdziwych) i bez okna na ekranie."""
import os
import sys
import tempfile
import traceback
from datetime import date
from pathlib import Path


def run_selftest() -> int:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("OLC_DISABLE_VIDEO", "1")  # bez urządzeń audio na serwerze
    steps = []

    def step(name):
        steps.append(name)
        print(f"[samotest] {name}", flush=True)

    try:
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication(sys.argv[:1])
        step("moduły Qt")
        import PySide6.QtMultimedia  # noqa: F401  (obecność odtwarzacza filmów i muzyki)
        import PySide6.QtMultimediaWidgets  # noqa: F401
        from app import __version__
        from app.admin.admin_dialog import AdminDialog
        from app.games.registry import create_game
        from app.main import MainWindow
        from app.models.defaults import GAMES
        from app.screens.reward_dialog import RewardDialog
        from app.services import backup_service
        from app.services.data_store import DataStore
        from app.services.demo import build_demo_store
        from app.services.session import Session
        from app.utils.icon import make_app_icon
        from app.utils.theme import palette_from_settings
        from app.widgets.reward_view import Ctx

        def settle(n=6):
            for _ in range(n):
                app.processEvents()

        step(f"wersja {__version__}, ikona")
        assert not make_app_icon().isNull()
        root = Path(tempfile.mkdtemp(prefix="olc_selftest_"))
        store = DataStore(root)
        session = Session(store, test_mode=True, test_date=date(2026, 12, 10), unlock_all=True)
        step("okno główne")
        win = MainWindow(session)
        win.resize(1100, 820)
        win.show()
        settle()
        assert len(win.screen_widget.tiles) == 24 and not win.grab().isNull()
        step("wszystkie bloki nagród (demo)")
        demo = build_demo_store()
        dsession = Session(demo, test_mode=True, unlock_all=True)
        pal = palette_from_settings(demo.settings)
        dlg = RewardDialog(dsession, demo.get_day(1)["reward"]["blocks"], pal, "Demo", "Dzień 1")
        dlg.resize(820, 900)
        dlg.show()
        settle()
        assert not dlg.grab().isNull()
        dlg.close()
        for gid in GAMES:
            step(f"gra: {gid}")
            ctx = Ctx(session.media, pal, animations=False)
            w = create_game(gid, store.games[gid], ctx, session, None)
            w.resize(800, 640)
            w.show()
            settle()
            assert not w.grab().isNull()
            w.close()
        step("panel administratora")
        admin = AdminDialog(session, win)
        admin.resize(1100, 800)
        admin.show()
        for i in range(admin.menu.count()):
            admin.menu.setCurrentRow(i)
            settle()
            assert not admin.grab().isNull()
        admin.close()
        step("kopia zapasowa: eksport i import")
        zpath = root / "test.zip"
        backup_service.export_backup(root, zpath)
        other = Path(tempfile.mkdtemp(prefix="olc_selftest_import_"))
        backup_service.import_backup(other, zpath)
        assert DataStore(other).settings["app_name"] == store.settings["app_name"]
        from app.services.bootstrap import bundled_backup_path
        bundled = bundled_backup_path()
        if bundled:
            step("kopia startowa wbudowana w aplikację jest poprawna")
            backup_service.verify_backup(bundled)
        shot = os.environ.get("OLC_SELFTEST_SHOT")
        if shot:
            win.grab().save(shot)
        win.close()
    except BaseException:
        print("[samotest] BŁĄD w kroku:", steps[-1] if steps else "start", flush=True)
        traceback.print_exc()
        return 1
    print(f"SELFTEST OK ({len(steps)} kroków)", flush=True)
    return 0
