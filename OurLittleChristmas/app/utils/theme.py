from dataclasses import dataclass

DEFAULT_COLORS = {
    "bordo": "#6F233D",
    "rose": "#C95D78",
    "light_rose": "#F4DDE2",
    "cream": "#FFF5E9",
    "gold": "#D8B875",
}


@dataclass
class Palette:
    bordo: str
    rose: str
    light_rose: str
    cream: str
    gold: str


def palette_from_settings(settings: dict) -> Palette:
    colors = {**DEFAULT_COLORS, **(settings.get("colors") or {})}
    return Palette(**{k: colors[k] for k in DEFAULT_COLORS})
