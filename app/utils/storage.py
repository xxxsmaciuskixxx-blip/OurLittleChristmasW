"""Bezpieczny zapis JSON: zapis atomowy + automatyczna kopia .bak."""
import json
import os
import shutil
from pathlib import Path


def write_json_atomic(path: Path, data) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    if path.exists():
        shutil.copy2(path, path.with_suffix(path.suffix + ".bak"))
    os.replace(tmp, path)


def read_json_safe(path: Path, default=None):
    """Czyta plik; gdy uszkodzony, próbuje kopii .bak; w ostateczności zwraca default."""
    path = Path(path)
    for candidate in (path, path.with_suffix(path.suffix + ".bak")):
        if candidate.exists():
            try:
                with open(candidate, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, OSError):
                continue
    return default
