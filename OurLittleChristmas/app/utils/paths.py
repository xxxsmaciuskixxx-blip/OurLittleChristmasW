"""Gdzie aplikacja trzyma dane użytkownika (poza plikiem .app)."""
import os
import sys
from pathlib import Path

APP_FOLDER = "OurLittleChristmas"
MEDIA_KINDS = ("photos", "videos", "music", "backgrounds")


def data_dir() -> Path:
    override = os.environ.get("OLC_DATA_DIR")
    if override:
        root = Path(override)
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support" / APP_FOLDER
    elif sys.platform.startswith("win"):
        root = Path(os.environ.get("APPDATA", str(Path.home()))) / APP_FOLDER
    else:
        root = Path.home() / ".local" / "share" / APP_FOLDER
    root.mkdir(parents=True, exist_ok=True)
    for kind in MEDIA_KINDS:
        (root / "media" / kind).mkdir(parents=True, exist_ok=True)
    (root / "backups").mkdir(parents=True, exist_ok=True)
    return root
