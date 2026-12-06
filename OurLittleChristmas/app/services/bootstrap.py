"""Uruchamianie „od zera”: opcjonalna kopia startowa wbudowana w aplikację."""
import sys
from pathlib import Path

STARTUP_BACKUP_NAME = "kopia_startowa.zip"


def bundled_backup_path():
    """Plik kopii dołączony do aplikacji przy budowaniu (jeśli istnieje)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    p = base / STARTUP_BACKUP_NAME
    return p if p.is_file() else None


def import_startup_backup(root) -> bool:
    """Przy pierwszym uruchomieniu (brak danych) wczytuje wbudowaną kopię. Błąd nigdy nie blokuje startu."""
    root = Path(root)
    backup = bundled_backup_path()
    if backup is None or (root / "days.json").exists():
        return False
    try:
        from app.services.backup_service import import_backup
        import_backup(root, backup)
        return True
    except Exception:
        return False
