"""Śledzenie, jaka część zdrapki została odsłonięta (siatka komórek — szybkie i dokładne)."""


class ScratchTracker:
    def __init__(self, cols=36, rows=22):
        self.cols, self.rows = cols, rows
        self.cleared = set()

    def scratch(self, x, y, radius, width, height) -> float:
        """Odsłania komórki w promieniu `radius` wokół punktu (x, y) na powierzchni width×height."""
        cw, ch = width / self.cols, height / self.rows
        for cy in range(self.rows):
            for cx in range(self.cols):
                mx, my = (cx + 0.5) * cw, (cy + 0.5) * ch
                if (mx - x) ** 2 + (my - y) ** 2 <= radius ** 2:
                    self.cleared.add((cx, cy))
        return self.fraction()

    def fraction(self) -> float:
        return len(self.cleared) / (self.cols * self.rows)
