"""Składanie nagrody dnia: nagroda za grę (jeśli ukończona) + własne bloki dnia."""


def game_reward_blocks(store, session, day) -> list:
    gid = day.get("game")
    if not gid or not session.game_done(day["id"]):
        return []
    return list(store.games.get(gid, {}).get("reward", {}).get("blocks", []))


def day_display_blocks(store, session, day) -> list:
    return game_reward_blocks(store, session, day) + list(day["reward"]["blocks"])
