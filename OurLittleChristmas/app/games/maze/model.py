"""Logika labiryntu: generowanie (zawsze to samo dla danego numeru układu), kolizje, najkrótsza ścieżka."""
import random
from collections import deque

DIRS = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
SIZES = {"easy": (8, 8), "normal": (12, 12), "hard": (16, 16)}
SIZE_LABELS = {"easy": "Łatwy (8×8)", "normal": "Średni (12×12)", "hard": "Trudny (16×16)"}


class Maze:
    def __init__(self, cols: int, rows: int, seed: int = 1):
        self.cols, self.rows = cols, rows
        self.open = {(x, y): set() for x in range(cols) for y in range(rows)}
        rng = random.Random(seed)
        stack, seen = [(0, 0)], {(0, 0)}
        while stack:
            x, y = stack[-1]
            options = [(d, (x + dx, y + dy)) for d, (dx, dy) in DIRS.items()
                       if (x + dx, y + dy) in self.open and (x + dx, y + dy) not in seen]
            if not options:
                stack.pop()
                continue
            d, nxt = rng.choice(options)
            self.open[(x, y)].add(d)
            self.open[nxt].add({"N": "S", "S": "N", "E": "W", "W": "E"}[d])
            seen.add(nxt)
            stack.append(nxt)
        self.start, self.goal = (0, 0), (cols - 1, rows - 1)

    def can_move(self, cell, d) -> bool:
        return cell in self.open and d in self.open[cell]

    def step(self, cell, d):
        """Nowa pozycja po próbie ruchu; ściana = zostajesz w miejscu (kolizja)."""
        if not self.can_move(cell, d):
            return cell
        dx, dy = DIRS[d]
        return (cell[0] + dx, cell[1] + dy)

    def path(self, a, b) -> list:
        """Najkrótsza ścieżka z a do b (bez a), tylko przez przejścia. Pusta, gdy a == b."""
        prev, q = {a: None}, deque([a])
        while q:
            cur = q.popleft()
            if cur == b:
                break
            for d in self.open[cur]:
                nxt = self.step(cur, d)
                if nxt not in prev:
                    prev[nxt] = cur
                    q.append(nxt)
        if b not in prev:
            return []
        out, cur = [], b
        while cur != a:
            out.append(cur)
            cur = prev[cur]
        return out[::-1]

    def direction_between(self, a, b):
        for d, (dx, dy) in DIRS.items():
            if (a[0] + dx, a[1] + dy) == b:
                return d
        return None


def maze_for(cfg) -> Maze:
    cols, rows = SIZES.get(cfg.get("difficulty"), SIZES["easy"])
    return Maze(cols, rows, int(cfg.get("seed", 1)))
