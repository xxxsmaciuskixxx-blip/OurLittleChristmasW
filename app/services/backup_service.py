"""Kopie zapasowe: eksport do jednego pliku ZIP, sprawdzanie, bezpieczny import, kopie automatyczne.

Kopia zawiera: ustawienia, dni, gry i nagrody, hasło (hash), opcjonalnie postęp oraz wszystkie media.
Każdy plik ma w manifeście sumę kontrolną SHA-256, więc uszkodzoną kopię da się wykryć przed importem.
"""
import hashlib
import json
import os
import re
import shutil
import zipfile
from datetime import date, datetime
from pathlib import Path

from app.services.media_service import ALLOWED

APP_ID = "OurLittleChristmas"
FORMAT_VERSION = 1
JSON_FILES = ("settings.json", "days.json", "games.json", "progress.json", "admin.json")
MEDIA_KINDS = tuple(ALLOWED)
_NAME_RE = re.compile(
    r"manifest\.json"
    r"|data/(?:settings|days|games|progress|admin)\.json"
    r"|data/media/(?:photos|videos|music|backgrounds)/[^/\\:]+")
_MEDIA_REF = re.compile(r"media/(?:photos|videos|music|backgrounds)/[^\"\\]+")


class BackupError(Exception):
    """Błąd z czytelnym, polskim komunikatem dla użytkownika."""


def _sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _allowed_name(name: str) -> bool:
    if not _NAME_RE.fullmatch(name) or ".." in name.split("/"):
        return False
    parts = name.split("/")
    if len(parts) == 4:  # data/media/<rodzaj>/<plik>
        return Path(parts[3]).suffix.lower() in ALLOWED[parts[2]]
    return True


def _collect(root: Path, include_media: bool, include_progress: bool):
    for name in JSON_FILES:
        if name == "progress.json" and not include_progress:
            continue
        p = root / name
        if p.is_file():
            yield f"data/{name}", p
    if include_media:
        for kind in MEDIA_KINDS:
            folder = root / "media" / kind
            if folder.is_dir():
                for f in sorted(folder.iterdir()):
                    if f.is_file() and f.suffix.lower() in ALLOWED[kind]:
                        yield f"data/media/{kind}/{f.name}", f


# ============================================================ eksport
def export_backup(root, dest, include_media=True, include_progress=True, progress=None) -> dict:
    root, dest = Path(root), Path(dest)
    files = list(_collect(root, include_media, include_progress))
    if not any(a == "data/days.json" for a, _ in files):
        raise BackupError("Brak danych aplikacji do zapisania w kopii.")
    manifest = {"app": APP_ID, "format_version": FORMAT_VERSION,
                "created_at": datetime.now().isoformat(timespec="seconds"),
                "includes_media": include_media, "includes_progress": include_progress, "files": {}}
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".tmp")
    counts = {k: 0 for k in MEDIA_KINDS}
    try:
        with zipfile.ZipFile(tmp, "w", allowZip64=True) as z:
            for i, (arc, path) in enumerate(files):
                info = zipfile.ZipInfo(arc, date_time=datetime.fromtimestamp(max(path.stat().st_mtime, 315532800)).timetuple()[:6])
                info.compress_type = zipfile.ZIP_DEFLATED if arc.endswith(".json") else zipfile.ZIP_STORED
                h, size = hashlib.sha256(), 0
                with open(path, "rb") as src, z.open(info, "w", force_zip64=True) as out:
                    for chunk in iter(lambda: src.read(1024 * 1024), b""):
                        h.update(chunk)
                        size += len(chunk)
                        out.write(chunk)
                manifest["files"][arc] = {"sha256": h.hexdigest(), "size": size}
                parts = arc.split("/")
                if len(parts) == 4:
                    counts[parts[2]] += 1
                if progress:
                    progress(i + 1, len(files))
            z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        os.replace(tmp, dest)
    except BaseException:
        if tmp.exists():
            tmp.unlink()
        raise
    return {"path": str(dest), "files": len(files), "bytes": dest.stat().st_size, **counts}


# ============================================================ sprawdzanie
def verify_backup(path, progress=None) -> dict:
    """Sprawdza kopię (budowa, nazwy plików, sumy kontrolne). Zwraca manifest albo zgłasza BackupError."""
    path = Path(path)
    if not path.is_file():
        raise BackupError("Nie znaleziono pliku kopii zapasowej.")
    try:
        z = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError):
        raise BackupError("To nie jest poprawny plik kopii zapasowej (jest uszkodzony albo to inny rodzaj pliku).")
    with z:
        names = z.namelist()
        bad = [n for n in names if not _allowed_name(n)]
        if bad:
            raise BackupError(f"Kopia zawiera nieoczekiwany plik („{bad[0]}”), więc nie została utworzona przez tę aplikację.")
        if "manifest.json" not in names:
            raise BackupError("W kopii brakuje pliku opisu (manifest.json). Prawdopodobnie jest uszkodzona.")
        try:
            manifest = json.loads(z.read("manifest.json").decode("utf-8"))
            files = manifest["files"]
        except (ValueError, KeyError, UnicodeDecodeError):
            raise BackupError("Plik opisu kopii jest uszkodzony.")
        if manifest.get("app") != APP_ID:
            raise BackupError("Ten plik nie pochodzi z aplikacji „Our Little Christmas”.")
        if int(manifest.get("format_version", 0)) > FORMAT_VERSION:
            raise BackupError("Kopia pochodzi z nowszej wersji aplikacji. Zaktualizuj aplikację i spróbuj ponownie.")
        extra = set(names) - set(files) - {"manifest.json"}
        if extra:
            raise BackupError("Kopia zawiera pliki, których nie ma w opisie — jest niespójna.")
        for need in ("data/settings.json", "data/days.json"):
            if need not in files:
                raise BackupError("W kopii brakuje podstawowych danych (ustawienia lub dni).")
        for i, (arc, meta) in enumerate(files.items()):
            if arc not in names or not _allowed_name(arc):
                raise BackupError(f"W kopii brakuje pliku „{arc.split('/')[-1]}”.")
            h = hashlib.sha256()
            try:
                with z.open(arc) as f:
                    for chunk in iter(lambda: f.read(1024 * 1024), b""):
                        h.update(chunk)
            except (zipfile.BadZipFile, OSError, RuntimeError):
                raise BackupError(f"Plik „{arc.split('/')[-1]}” w kopii jest uszkodzony.")
            if h.hexdigest() != meta.get("sha256"):
                raise BackupError(f"Plik „{arc.split('/')[-1]}” w kopii jest uszkodzony (nie zgadza się suma kontrolna).")
            if progress:
                progress(i + 1, len(files))
    return manifest


def describe(manifest: dict) -> str:
    files = manifest.get("files", {})
    n = lambda kind: sum(1 for a in files if a.startswith(f"data/media/{kind}/"))
    when = manifest.get("created_at", "?").replace("T", " ")
    return (f"Kopia z: {when}\nZdjęcia: {n('photos')}, filmy: {n('videos')}, muzyka: {n('music')}, tła: {n('backgrounds')}\n"
            f"Postęp w kopii: {'tak' if manifest.get('includes_progress') else 'nie'}"
            f"{'' if manifest.get('includes_media', True) else ' (kopia bez mediów — media zostaną bez zmian)'}")


# ============================================================ import
def find_missing_media(root) -> list:
    """Pliki mediów, do których odwołuje się konfiguracja, ale których brakuje na dysku."""
    root = Path(root)
    refs = set()
    for name in JSON_FILES:
        p = root / name
        if p.is_file() and name != "admin.json":
            refs.update(m.replace("\\/", "/") for m in _MEDIA_REF.findall(p.read_text(encoding="utf-8")))
    return sorted(r for r in refs if not (root / r).is_file())


def _free_bytes(path: Path) -> int:
    return shutil.disk_usage(path).free


def import_backup(root, backup, progress=None) -> dict:
    """Bezpiecznie wczytuje kopię: najpierw sprawdza ją, robi kopię bezpieczeństwa obecnych danych,
    wypakowuje do katalogu tymczasowego i dopiero wtedy podmienia dane. Przy błędzie przywraca stan sprzed importu."""
    root, backup = Path(root), Path(backup)
    manifest = verify_backup(backup)
    files = manifest["files"]
    need = sum(m.get("size", 0) for m in files.values())
    if _free_bytes(root) < need * 2 + 50 * 1024 * 1024:
        raise BackupError("Za mało wolnego miejsca na dysku, żeby wczytać tę kopię.")
    includes_media = bool(manifest.get("includes_media", True))
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    safety = None
    if (root / "days.json").is_file():
        safety_path, n = root / "backups" / f"przed_importem_{stamp}.zip", 2
        while safety_path.exists():  # kopia bezpieczeństwa nigdy nie nadpisuje żadnej innej kopii
            safety_path = root / "backups" / f"przed_importem_{stamp}_{n}.zip"
            n += 1
        safety = export_backup(root, safety_path, include_media=includes_media, include_progress=True)["path"]
    tmp = root / ".import_tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    swapped, olds = [], []
    try:
        with zipfile.ZipFile(backup) as z:
            for i, arc in enumerate(files):
                target = tmp / arc[len("data/"):]
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(arc) as src, open(target, "wb") as out:
                    shutil.copyfileobj(src, out, 1024 * 1024)
                if progress:
                    progress(i + 1, len(files))
        for name in JSON_FILES:  # poprawny JSON zanim cokolwiek podmienimy
            p = tmp / name
            if p.is_file():
                try:
                    json.loads(p.read_text(encoding="utf-8"))
                except ValueError:
                    raise BackupError(f"Plik „{name}” w kopii jest uszkodzony.")
        if not (tmp / "progress.json").exists():
            (tmp / "progress.json").write_text(json.dumps({"days": {}}), encoding="utf-8")
        replace = [n for n in JSON_FILES if (tmp / n).is_file()]
        remove_only = [n for n in ("games.json",) if n not in replace]  # starsza kopia: wróć do gier domyślnych
        if includes_media:
            (tmp / "media").mkdir(exist_ok=True)
            for kind in MEDIA_KINDS:
                (tmp / "media" / kind).mkdir(exist_ok=True)
            replace.append("media")
        for name in replace + remove_only:
            cur = root / name
            if cur.exists():
                old = root / f".old_{name}"
                if old.exists():
                    shutil.rmtree(old) if old.is_dir() else old.unlink()
                cur.rename(old)
                olds.append((cur, old))
        for name in replace:
            (tmp / name).rename(root / name)
            swapped.append(root / name)
    except BaseException:
        for p in swapped:  # cofnij: usuń częściowo wstawione i przywróć stare
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
            elif p.exists():
                p.unlink()
        for cur, old in olds:
            if old.exists() and not cur.exists():
                old.rename(cur)
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    for _cur, old in olds:
        shutil.rmtree(old, ignore_errors=True) if old.is_dir() else old.unlink(missing_ok=True)
    shutil.rmtree(tmp, ignore_errors=True)
    for kind in MEDIA_KINDS:
        (root / "media" / kind).mkdir(parents=True, exist_ok=True)
    return {"manifest": manifest, "safety_backup": safety, "missing_media": find_missing_media(root)}


# ============================================================ kopie automatyczne
def auto_backup(root, keep=7, today=None):
    """Raz dziennie zapisuje lekką kopię konfiguracji (bez mediów, te mają własne kopie w folderze danych)."""
    root = Path(root)
    today = today or date.today()
    folder = root / "backups"
    dest = folder / f"auto_{today:%Y-%m-%d}.zip"
    if dest.exists() or not (root / "days.json").is_file():
        return None
    export_backup(root, dest, include_media=False, include_progress=True)
    for old in list_auto_backups(root)[keep:]:
        old.unlink(missing_ok=True)
    return dest


def list_auto_backups(root) -> list:
    folder = Path(root) / "backups"
    if not folder.is_dir():
        return []
    return sorted(folder.glob("auto_*.zip"), reverse=True)
