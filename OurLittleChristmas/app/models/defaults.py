"""Domyślna (przykładowa) konfiguracja. Całość da się zmienić w panelu administratora."""
from datetime import date

from app.models.blocks import new_block

GAMES = {
    "puzzle": "Puzzle z naszego zdjęcia",
    "quiz": "Jak dobrze mnie znasz?",
    "choices": "Co wybierasz?",
    "scratch": "Zdrapka miłosna",
    "hearts": "Znajdź serduszka",
    "maze": "Labirynt miłości",
}

DEFAULT_SETTINGS = {
    "schema_version": 1,
    "app_name": "Our Little Christmas ❤️",
    "headline": "24 dni pełne miłości",
    "welcome_text": ("Kochanie, przygotowałem dla Ciebie 24 małe niespodzianki. "
                     "Otwieraj jedną dziennie i pamiętaj, że każda z nich jest pełna miłości."),
    "year": date.today().year,
    "animations": True,
    "music_enabled": False,
    "music_file": None,
    "background": None,
    "fullscreen_start": False,
    "colors": {
        "bordo": "#6F233D", "rose": "#C95D78", "light_rose": "#F4DDE2",
        "cream": "#FFF5E9", "gold": "#D8B875",
    },
}


def text_block(title="Wiadomość", body="Tu wpisz swoją wiadomość…", signature="Twój ❤️"):
    return new_block("text", title=title, body=body, signature=signature)


def voucher_block(name):
    return new_block("voucher", name=name)


def letter_block(title):
    return new_block("letter", title=title)


def photo_block(title):
    return new_block("photo", caption=title)


def video_block(title):
    return new_block("video", caption=title)


def gallery_block():
    return new_block("gallery")


# (numer, tytuł, rodzaj, gra)
_PLAN = [
    (1, "Wiadomość powitalna", "text", None),
    (2, "Zdjęcie wspólne", "photo", None),
    (3, "Quiz „Jak dobrze mnie znasz?”", "game", "quiz"),
    (4, "Voucher na masaż", "voucher", None),
    (5, "Krótki filmik", "video", None),
    (6, "Puzzle z naszego zdjęcia", "game", "puzzle"),
    (7, "10 rzeczy, które w Tobie uwielbiam", "text", None),
    (8, "Voucher „Dzień na TAK”", "voucher", None),
    (9, "Labirynt miłości", "game", "maze"),
    (10, "Wspomnienie", "photo", None),
    (11, "List z podziękowaniami", "letter", None),
    (12, "Zdrapka miłosna", "game", "scratch"),
    (13, "Voucher na wieczór filmowy", "voucher", None),
    (14, "Galeria zdjęć i filmik", "gallery", None),
    (15, "Co wybierasz?", "game", "choices"),
    (16, "Nasza historia", "text", None),
    (17, "Voucher na śniadanie", "voucher", None),
    (18, "Osobista wiadomość", "text", None),
    (19, "Romantyczne zdjęcie", "photo", None),
    (20, "Znajdź serduszka", "game", "hearts"),
    (21, "Voucher na randkę", "voucher", None),
    (22, "List miłosny", "letter", None),
    (23, "Filmik z życzeniami", "video", None),
    (24, "Wielka niespodzianka", "text", None),
]


def _blocks_for(kind, title):
    if kind == "game":
        return []  # nagroda za grę jest konfigurowana osobno, przy grze
    if kind == "voucher":
        return [voucher_block(title.replace("Voucher ", "").capitalize())]
    if kind == "letter":
        return [letter_block(title)]
    if kind == "photo":
        return [photo_block(title)]
    if kind == "video":
        return [video_block(title)]
    if kind == "gallery":
        return [gallery_block(), video_block("Filmik")]
    return [text_block(title)]


def default_days():
    days = []
    for number, title, kind, game in _PLAN:
        days.append({
            "id": number, "order": number, "title": title, "description": "",
            "visible": True, "open_date": None, "force_unlocked": False,
            "game": game, "requires_game": bool(game),
            "reward": {"blocks": _blocks_for(kind, title)},
        })
    return days


def default_progress():
    return {"days": {}}
