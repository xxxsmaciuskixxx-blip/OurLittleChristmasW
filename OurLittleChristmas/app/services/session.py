"""Sesja: łączy dane trwałe z trybem testowym.

W trybie testowym postęp jest trzymany tylko w pamięci i NIGDY nie trafia na dysk,
więc testowanie nie psuje prawdziwego postępu użytkowniczki.
"""
import copy
from datetime import date, datetime

from app.services.media_service import MediaService
from app.services.day_logic import DayState, compute_state, effective_open_date


class Session:
    def __init__(self, store, test_mode=False, test_date=None, unlock_all=False):
        self.store = store
        self.media = MediaService(store.root)
        self.test_mode = test_mode
        self.test_date = test_date
        self.unlock_all = unlock_all and test_mode
        self._temp = copy.deepcopy(store.progress) if test_mode else None

    def start_test(self, test_date=None, unlock_all=False):
        """Włącza tryb testowy: od teraz postęp jest tylko w pamięci i nie trafia na dysk."""
        self.test_mode = True
        self.test_date = test_date
        self.unlock_all = bool(unlock_all)
        self._temp = copy.deepcopy(self.store.progress)

    def stop_test(self):
        self.test_mode = False
        self.test_date = None
        self.unlock_all = False
        self._temp = None

    # ---- data ----
    def today(self) -> date:
        if self.test_mode and self.test_date:
            return self.test_date
        return date.today()

    @property
    def year(self) -> int:
        return int(self.store.settings.get("year") or self.today().year)

    # ---- postęp ----
    @property
    def _progress(self) -> dict:
        return self._temp if self.test_mode else self.store.progress

    def _entry(self, day_id: int) -> dict:
        return self._progress["days"].setdefault(str(day_id), {})

    def _persist(self):
        if not self.test_mode:
            self.store.save_progress()

    def is_opened(self, day_id: int) -> bool:
        return bool(self._progress["days"].get(str(day_id), {}).get("opened"))

    def game_done(self, day_id: int) -> bool:
        return bool(self._progress["days"].get(str(day_id), {}).get("game_done"))

    def mark_opened(self, day_id: int):
        e = self._entry(day_id)
        e["opened"] = True
        e.setdefault("opened_at", datetime.now().isoformat(timespec="seconds"))
        self._persist()

    def mark_game_done(self, day_id: int):
        self._entry(day_id)["game_done"] = True
        self._persist()

    def hearts_found(self, day_id: int) -> list:
        return list(self._progress["days"].get(str(day_id), {}).get("hearts_found", []))

    def set_hearts_found(self, day_id: int, ids: list):
        self._entry(day_id)["hearts_found"] = list(ids)
        self._persist()

    def reset_day(self, day_id: int):
        self._progress["days"].pop(str(day_id), None)
        self._persist()

    def reset_all(self):
        self._progress["days"] = {}
        self._persist()

    def opened_count(self) -> int:
        return sum(1 for d in self.store.visible_days() if self.is_opened(d["id"]))

    # ---- stan okienek ----
    def state(self, day: dict) -> DayState:
        return compute_state(day, self.today(), self.year, self.is_opened(day["id"]),
                             self.game_done(day["id"]), self.unlock_all)

    def open_date(self, day: dict) -> date:
        return effective_open_date(day, self.year)
