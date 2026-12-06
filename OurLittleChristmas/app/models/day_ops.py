"""Operacje na dniach: kopiowanie i zamiana zawartości (bez zależności od interfejsu)."""
import copy

from app.models.blocks import regenerate_ids

# Pola „zawartości”. Data otwarcia, widoczność i ręczne odblokowanie zostają przy okienku.
CONTENT_FIELDS = ("title", "description", "game", "requires_game", "reward")


def _fresh(content: dict) -> dict:
    content = copy.deepcopy(content)
    for block in content.get("reward", {}).get("blocks", []):
        regenerate_ids(block)
    return content


def copy_day_content(store, src_id: int, dst_id: int) -> None:
    src, dst = store.get_day(src_id), store.get_day(dst_id)
    dst.update(_fresh({k: src[k] for k in CONTENT_FIELDS}))
    store.save_days()


def swap_day_content(store, a_id: int, b_id: int) -> None:
    a, b = store.get_day(a_id), store.get_day(b_id)
    ca = copy.deepcopy({k: a[k] for k in CONTENT_FIELDS})
    cb = copy.deepcopy({k: b[k] for k in CONTENT_FIELDS})
    a.update(cb)
    b.update(ca)
    store.save_days()
