"""Logika gry „Znajdź serduszka” (bez interfejsu).

Scena ma stałą listę kryjówek. Administrator wybiera, ile serduszek jest ukrytych (`count`)
i numer układu (`seed`), który decyduje, które kryjówki zostaną użyte."""
import math
import random

W, H = 1200, 760  # rozmiar sceny (współrzędne logiczne)

# id, środek (x, y), rozmiar, kolor (dopasowany do otoczenia, żeby serduszko było „ukryte”), przezroczystość
SPOTS = [
    {"id": "starheart", "x": 410, "y": 96, "size": 15, "color": "#F6DE96", "alpha": 235, "where": "wśród gwiazd"},
    {"id": "moon", "x": 968, "y": 112, "size": 26, "color": "#DCC7A4", "alpha": 255, "where": "na księżycu"},
    {"id": "mountain", "x": 590, "y": 345, "size": 30, "color": "#2B1F4F", "alpha": 255, "where": "na górze"},
    {"id": "smoke", "x": 500, "y": 336, "size": 30, "color": "#BDB0D2", "alpha": 215, "where": "w dymie z komina"},
    {"id": "window", "x": 348, "y": 521, "size": 26, "color": "#8C2B4B", "alpha": 255, "where": "w oknie domku"},
    {"id": "sign", "x": 566, "y": 586, "size": 20, "color": "#4C2B22", "alpha": 255, "where": "na drewnianej tabliczce"},
    {"id": "bigtree", "x": 62, "y": 450, "size": 24, "color": "#D14B72", "alpha": 255, "where": "na dużej choince po lewej"},
    {"id": "tree2", "x": 1128, "y": 450, "size": 24, "color": "#D14B72", "alpha": 255, "where": "na choince po prawej"},
    {"id": "behindtree", "x": 974, "y": 594, "size": 26, "color": "#D8486F", "alpha": 255, "where": "za drzewem"},
    {"id": "birdhouse", "x": 1005, "y": 526, "size": 18, "color": "#1B1020", "alpha": 255, "where": "w budce dla ptaków"},
    {"id": "snowman", "x": 782, "y": 520, "size": 16, "color": "#C9446A", "alpha": 255, "where": "na bałwanku"},
    {"id": "lamp", "x": 845, "y": 458, "size": 15, "color": "#FFF2C4", "alpha": 255, "where": "w latarni"},
    {"id": "gift", "x": 300, "y": 600, "size": 14, "color": "#C9446A", "alpha": 255, "where": "na kartce przy prezencie"},
    {"id": "sled", "x": 1028, "y": 649, "size": 16, "color": "#F4DDE2", "alpha": 255, "where": "na sankach"},
    {"id": "ice", "x": 520, "y": 682, "size": 30, "color": "#C7B5EA", "alpha": 150, "where": "pod lodem na stawie"},
    {"id": "berries", "x": 70, "y": 648, "size": 16, "color": "#D1385E", "alpha": 255, "where": "wśród jagód w krzaku"},
    {"id": "snowprint", "x": 650, "y": 735, "size": 40, "color": "#D9C6E6", "alpha": 170, "where": "odcisk w śniegu"},
]
SPOT_BY_ID = {s["id"]: s for s in SPOTS}
MIN_COUNT, MAX_COUNT = 3, len(SPOTS)


def clamp_count(count) -> int:
    try:
        return max(MIN_COUNT, min(MAX_COUNT, int(count)))
    except (TypeError, ValueError):
        return 10


def active_spots(count, seed) -> list:
    """Kryjówki użyte w grze: zawsze te same dla tej samej pary (count, seed); kolejność jak na liście."""
    count = clamp_count(count)
    try:
        seed = int(seed)
    except (TypeError, ValueError):
        seed = 1
    chosen = set(random.Random(seed).sample([s["id"] for s in SPOTS], count))
    return [s for s in SPOTS if s["id"] in chosen]


def hit_radius(spot) -> float:
    """Hojna strefa kliknięcia, żeby małe serduszka dało się trafić myszką i gładzikiem."""
    return max(36.0, spot["size"] * 1.2)


class HeartsRun:
    def __init__(self, spots, found=()):
        self.spots = list(spots)
        ids = {s["id"] for s in self.spots}
        self.found = []
        for i in found:
            if i in ids and i not in self.found:
                self.found.append(i)

    @property
    def total(self) -> int:
        return len(self.spots)

    @property
    def remaining(self) -> int:
        return self.total - len(self.found)

    @property
    def complete(self) -> bool:
        return self.total > 0 and not self.remaining

    def unfound(self) -> list:
        return [s for s in self.spots if s["id"] not in self.found]

    def hit(self, x, y):
        """Najbliższe jeszcze nieznalezione serduszko w zasięgu kliknięcia albo None."""
        best, best_d = None, None
        for s in self.unfound():
            d = math.hypot(s["x"] - x, s["y"] - y)
            if d <= hit_radius(s) and (best is None or d < best_d):
                best, best_d = s, d
        return best

    def click(self, x, y):
        s = self.hit(x, y)
        if s:
            self.found.append(s["id"])
        return s

    def pick_hint(self, rng=None):
        rest = self.unfound()
        return (rng or random.Random()).choice(rest) if rest else None
