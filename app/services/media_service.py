"""Kopiowanie mediów do katalogu danych aplikacji i bezpieczne usuwanie."""
import hashlib
import json
import re
import shutil
from pathlib import Path

ALLOWED = {
    "photos": {".jpg", ".jpeg", ".png", ".webp"},
    "videos": {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"},
    "music": {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"},
    "backgrounds": {".jpg", ".jpeg", ".png", ".webp"},
}


class MediaError(Exception):
    pass


class MediaService:
    def __init__(self, root: Path):
        self.root = Path(root)

    def _file_hash(self, path: Path) -> str:
        h = hashlib.sha1()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()[:12]

    def import_file(self, source, kind: str) -> str:
        """Kopiuje plik do media/<kind>/ i zwraca ścieżkę względną (zapisywaną w konfiguracji)."""
        if kind not in ALLOWED:
            raise MediaError(f"Nieznany rodzaj mediów: {kind}")
        source = Path(source)
        if not source.is_file():
            raise MediaError(f"Nie znaleziono pliku: {source}")
        ext = source.suffix.lower()
        if ext not in ALLOWED[kind]:
            raise MediaError(
                f"Format {ext or '(brak)'} nie jest obsługiwany. "
                f"Dozwolone: {', '.join(sorted(ALLOWED[kind]))}")
        safe_stem = re.sub(r"[^A-Za-z0-9_-]+", "_", source.stem)[:40] or "plik"
        name = f"{self._file_hash(source)}_{safe_stem}{ext}"
        target = self.root / "media" / kind / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            try:
                shutil.copy2(source, target)
            except OSError as e:
                raise MediaError(f"Nie udało się skopiować pliku: {e}")
        return f"media/{kind}/{name}"

    def absolute(self, relative):
        if not relative:
            return None
        path = (self.root / relative).resolve()
        if self.root.resolve() not in path.parents:
            return None
        return path

    def exists(self, relative) -> bool:
        p = self.absolute(relative)
        return bool(p and p.is_file())

    def is_used(self, relative: str, *config_objects) -> bool:
        return any(relative in json.dumps(obj, ensure_ascii=False) for obj in config_objects)

    def delete_if_unused(self, relative: str, *config_objects) -> bool:
        """Usuwa plik tylko wtedy, gdy żadna konfiguracja już go nie używa."""
        if self.is_used(relative, *config_objects):
            return False
        p = self.absolute(relative)
        if p and p.is_file():
            p.unlink()
            return True
        return False

    def list_files(self, kind: str) -> list:
        folder = self.root / "media" / kind
        if not folder.is_dir():
            return []
        return [f"media/{kind}/{p.name}" for p in sorted(folder.iterdir())
                if p.is_file() and p.suffix.lower() in ALLOWED.get(kind, ())]

    def usage(self, relative: str, days: list, settings: dict) -> list:
        """Gdzie plik jest używany: numery dni oraz 'ustawienia' (tło, muzyka)."""
        places = [d["id"] for d in days if relative in json.dumps(d, ensure_ascii=False)]
        if relative in json.dumps(settings, ensure_ascii=False):
            places.append("ustawienia")
        return places
