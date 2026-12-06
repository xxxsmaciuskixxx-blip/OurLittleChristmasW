"""Trwały zapis: ustawienia, dni, postęp i dane administratora w osobnych plikach."""
import copy
from pathlib import Path

from app.models.defaults import DEFAULT_SETTINGS, default_days, default_progress
from app.models.game_defaults import default_games
from app.services.security import hash_password, verify_password
from app.utils.storage import read_json_safe, write_json_atomic

DEFAULT_ADMIN_PASSWORD = "Christmas"


class DataStore:
    def __init__(self, root: Path):
        self.root = Path(root)
        self._load_all()

    def reload(self):
        """Ponownie wczytuje wszystko z dysku (np. po wczytaniu kopii zapasowej)."""
        self._load_all()

    def _load_all(self):
        self._migrated = False
        self.settings = self._load_settings()
        self.days = self._load_days()
        self.games = self._load_games()
        self.progress = read_json_safe(self.root / "progress.json", default_progress())
        self.progress.setdefault("days", {})
        self.admin = read_json_safe(self.root / "admin.json", None)
        if not self.admin or "hash" not in self.admin.get("password", {}):
            self.admin = {"password": hash_password(DEFAULT_ADMIN_PASSWORD), "must_change": True}
            self.save_admin()
        if self._migrated:
            self.save_days()
        for name in ("settings", "days", "games", "progress"):
            if not (self.root / f"{name}.json").exists():
                getattr(self, f"save_{name}")()

    # ---------- wczytywanie ----------
    def _load_settings(self) -> dict:
        loaded = read_json_safe(self.root / "settings.json", {}) or {}
        merged = copy.deepcopy(DEFAULT_SETTINGS)
        merged.update({k: v for k, v in loaded.items() if k != "colors"})
        merged["colors"].update(loaded.get("colors") or {})
        return merged

    def _load_days(self) -> list:
        loaded = read_json_safe(self.root / "days.json", None)
        defaults = {d["id"]: d for d in default_days()}
        if not isinstance(loaded, list):
            return list(defaults.values())
        by_id = {d.get("id"): d for d in loaded if isinstance(d, dict)}
        result = []
        for day_id, default in defaults.items():
            day = by_id.get(day_id, default)
            for key, value in default.items():
                day.setdefault(key, copy.deepcopy(value))
            if day.get("game") == "wheel":  # koło niespodzianek zastąpiono grą „Znajdź serduszka”
                day["game"] = "hearts"
                if day.get("title") == "Koło niespodzianek":
                    day["title"] = "Znajdź serduszka"
                self._migrated = True
            result.append(day)
        return result

    def _load_games(self) -> dict:
        loaded = read_json_safe(self.root / "games.json", {}) or {}
        games = default_games()
        for gid, default in list(games.items()):
            cfg = loaded.get(gid)
            if isinstance(cfg, dict):
                for key, value in default.items():
                    cfg.setdefault(key, copy.deepcopy(value))
                games[gid] = cfg
        return games

    # ---------- zapis ----------
    def save_games(self):
        write_json_atomic(self.root / "games.json", self.games)

    def save_settings(self):
        write_json_atomic(self.root / "settings.json", self.settings)

    def save_days(self):
        write_json_atomic(self.root / "days.json", self.days)

    def save_progress(self):
        write_json_atomic(self.root / "progress.json", self.progress)

    def save_admin(self):
        write_json_atomic(self.root / "admin.json", self.admin)

    # ---------- dni ----------
    def get_day(self, day_id: int) -> dict:
        for d in self.days:
            if d["id"] == day_id:
                return d
        raise KeyError(day_id)

    def update_day(self, day_id: int, **fields):
        self.get_day(day_id).update(fields)
        self.save_days()

    def visible_days(self) -> list:
        return sorted((d for d in self.days if d.get("visible", True)), key=lambda d: d["order"])

    # ---------- hasło administratora ----------
    def check_admin_password(self, password: str) -> bool:
        return verify_password(password, self.admin["password"])

    def change_admin_password(self, old: str, new: str) -> None:
        if not self.check_admin_password(old):
            raise ValueError("Obecne hasło jest nieprawidłowe.")
        if len(new) < 4:
            raise ValueError("Nowe hasło musi mieć co najmniej 4 znaki.")
        self.admin = {"password": hash_password(new), "must_change": False}
        self.save_admin()
