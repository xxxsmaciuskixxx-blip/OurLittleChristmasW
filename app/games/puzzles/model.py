"""Logika puzzli (bez interfejsu)."""
import random

PIECE_CHOICES = {9: 3, 16: 4, 25: 5}


def side_for(pieces) -> int:
    return PIECE_CHOICES.get(int(pieces), 3)


class PuzzleModel:
    """board[pozycja] = numer kawałka. Ułożone, gdy board[i] == i dla każdego i."""

    def __init__(self, side: int, rng=None):
        self.side = side
        self.n = side * side
        self.rng = rng or random.Random()
        self.moves = 0
        self.board = list(range(self.n))
        # losuj, aż układ będzie wyraźnie nieułożony (maks. 1/3 kawałków na swoim miejscu)
        while self.is_solved() or self.correct_count() > self.n // 3:
            self.rng.shuffle(self.board)

    def swap(self, a: int, b: int) -> bool:
        if a == b or not (0 <= a < self.n and 0 <= b < self.n):
            return False
        self.board[a], self.board[b] = self.board[b], self.board[a]
        self.moves += 1
        return True

    def correct_count(self) -> int:
        return sum(1 for i, p in enumerate(self.board) if i == p)

    def is_solved(self) -> bool:
        return self.correct_count() == self.n
