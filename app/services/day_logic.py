"""Logika dostępności okienek (bez zależności od interfejsu)."""
from datetime import date
from enum import Enum

from app.utils.dates import parse_iso


class DayState(str, Enum):
    CLOSED = "closed"            # jeszcze niedostępny
    AVAILABLE = "available"      # można otworzyć
    DATE_LOCKED = "date_locked"  # zablokowany konkretną datą ustawioną przez administratora
    NEEDS_GAME = "needs_game"    # trzeba najpierw ukończyć grę
    COMPLETED = "completed"      # już otwarty


def effective_open_date(day: dict, year: int) -> date:
    explicit = parse_iso(day.get("open_date"))
    if explicit:
        return explicit
    return date(year, 12, min(max(int(day["id"]), 1), 31))


def compute_state(day: dict, today: date, year: int, opened: bool, game_done: bool,
                  unlock_all: bool = False) -> DayState:
    if opened:
        return DayState.COMPLETED
    unlocked = unlock_all or day.get("force_unlocked") or today >= effective_open_date(day, year)
    if not unlocked:
        return DayState.DATE_LOCKED if day.get("open_date") else DayState.CLOSED
    if day.get("requires_game") and day.get("game") and not game_done:
        return DayState.NEEDS_GAME
    return DayState.AVAILABLE
