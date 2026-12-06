"""Model bloków nagród + operacje (dodaj, usuń, duplikuj, przesuń). Bez zależności od interfejsu."""
import copy
import uuid

BLOCK_LABELS = {
    "text": "Wiadomość tekstowa",
    "photo": "Zdjęcie",
    "gallery": "Galeria zdjęć",
    "video": "Film",
    "voucher": "Voucher",
    "letter": "List miłosny",
    "button": "Dodatkowy przycisk",
    "decoration": "Dekoracja",
    "spotify": "Piosenka (Spotify)",
}
DECORATION_STYLES = {
    "hearts": "Serduszka", "bow": "Kokardka", "envelope": "Koperta",
    "snow": "Śnieżynki", "divider": "Ozdobna linia",
}
BUTTON_ACTIONS = {"message": "Pokaż wiadomość", "reveal": "Odsłoń dodatkową zawartość"}


def new_id() -> str:
    return uuid.uuid4().hex[:10]


_TEMPLATES = {
    "text": lambda: {"title": "Wiadomość", "body": "Tu wpisz swoją wiadomość…", "signature": "Twój ❤️"},
    "photo": lambda: {"image": None, "caption": "", "description": ""},
    "gallery": lambda: {"images": []},
    "video": lambda: {"video": None, "caption": "", "description": ""},
    "voucher": lambda: {
        "name": "Voucher", "description": "Opisz, co dokładnie dostaje Twoja dziewczyna.",
        "image": None, "terms": "Do wykorzystania w dogodnym dla nas terminie.",
        "valid_until": "", "instructions": "Pokaż ten voucher i ciesz się chwilą."},
    "letter": lambda: {"title": "Kochanie", "body": "Najdroższa,\n\nTu wpisz swój list…",
                       "signature": "Na zawsze Twój"},
    "button": lambda: {"label": "Kliknij mnie", "action": "message",
                       "message_title": "Niespodzianka", "message_body": "Tu wpisz dodatkową wiadomość…",
                       "reveal_blocks": []},
    "decoration": lambda: {"style": "hearts", "image": None},
    "spotify": lambda: {"url": "", "title": "", "artist": "", "cover": None,
                        "caption": "Piosenka, która kojarzy mi się z Tobą"},
}


def new_block(btype: str, **overrides) -> dict:
    if btype not in _TEMPLATES:
        raise ValueError(f"Nieznany rodzaj bloku: {btype}")
    block = {"id": new_id(), "type": btype}
    block.update(_TEMPLATES[btype]())
    block.update(overrides)
    return block


def normalize_block(block: dict) -> dict:
    """Uzupełnia brakujące pola (np. po ręcznej edycji plików) i naprawia stare formaty."""
    btype = block.get("type")
    if btype not in _TEMPLATES:
        return block
    for key, value in _TEMPLATES[btype]().items():
        block.setdefault(key, value)
    block.setdefault("id", new_id())
    if btype == "gallery":
        block["images"] = [
            {"path": it, "caption": ""} if isinstance(it, str) else it
            for it in block["images"] if it
        ]
    if btype == "button":
        block["reveal_blocks"] = [normalize_block(b) for b in block["reveal_blocks"]]
    return block


# ---------- operacje na liście bloków ----------
def find_index(blocks: list, block_id: str) -> int:
    for i, b in enumerate(blocks):
        if b.get("id") == block_id:
            return i
    return -1


def add_block(blocks: list, btype: str, index=None, **overrides) -> dict:
    block = new_block(btype, **overrides)
    if index is None or index >= len(blocks):
        blocks.append(block)
    else:
        blocks.insert(max(index, 0), block)
    return block


def remove_block(blocks: list, block_id: str) -> bool:
    i = find_index(blocks, block_id)
    if i < 0:
        return False
    del blocks[i]
    return True


def regenerate_ids(block: dict) -> dict:
    block["id"] = new_id()
    for child in block.get("reveal_blocks", []) or []:
        regenerate_ids(child)
    return block


def duplicate_block(blocks: list, block_id: str):
    i = find_index(blocks, block_id)
    if i < 0:
        return None
    clone = regenerate_ids(copy.deepcopy(blocks[i]))
    blocks.insert(i + 1, clone)
    return clone


def move_block(blocks: list, block_id: str, new_index: int) -> bool:
    i = find_index(blocks, block_id)
    if i < 0:
        return False
    block = blocks.pop(i)
    blocks.insert(max(0, min(new_index, len(blocks))), block)
    return True


# ---------- galeria ----------
def add_gallery_image(block: dict, path: str, caption: str = "") -> None:
    block["images"].append({"path": path, "caption": caption})


def remove_gallery_image(block: dict, index: int) -> bool:
    if 0 <= index < len(block["images"]):
        del block["images"][index]
        return True
    return False


def move_gallery_image(block: dict, old: int, new: int) -> bool:
    imgs = block["images"]
    if not (0 <= old < len(imgs)):
        return False
    item = imgs.pop(old)
    imgs.insert(max(0, min(new, len(imgs))), item)
    return True
