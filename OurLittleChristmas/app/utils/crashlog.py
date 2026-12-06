"""Zapis błędów do pliku „blad.log” w folderze danych (aplikacja okienkowa nie ma konsoli, więc inaczej błąd zniknąłby)."""
import os
import sys
import traceback
from datetime import datetime
from pathlib import Path

_shown = False


def log_file() -> Path:
    from app.utils.paths import data_dir
    return data_dir() / "blad.log"


def write_log(text: str) -> None:
    try:
        with open(log_file(), "a", encoding="utf-8") as f:
            f.write(f"\n===== {datetime.now():%Y-%m-%d %H:%M:%S} =====\n{text}\n")
    except Exception:
        pass


def install(show_dialog=True) -> None:
    """Od tej chwili każdy nieprzechwycony błąd trafia do pliku, a użytkownik widzi jedno spokojne okienko."""
    global _shown
    _shown = False
    for name in ("stdout", "stderr"):  # aplikacja bez konsoli: print() nie może jej wywalić
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w"))

    def hook(exc_type, exc, tb):
        global _shown
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        write_log(text)
        try:
            sys.__stderr__.write(text)
        except Exception:
            pass
        if show_dialog and not _shown:
            _shown = True
            try:
                from PySide6.QtWidgets import QApplication, QMessageBox
                if QApplication.instance():
                    QMessageBox.warning(None, "Coś poszło nie tak",
                                        "Aplikacja napotkała błąd, ale możesz spróbować działać dalej.\n\n"
                                        f"Szczegóły zapisano w pliku:\n{log_file()}\n"
                                        "(Możesz go wysłać osobie, która przygotowała aplikację.)")
            except Exception:
                pass

    sys.excepthook = hook
