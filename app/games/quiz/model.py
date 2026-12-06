"""Logika quizu „Jak dobrze mnie znasz?”."""
import random

DIFFICULTY = {
    "easy": {"label": "Łatwy — błędną odpowiedź można poprawić", "retry": True, "pass": 0},
    "normal": {"label": "Normalny — jedna próba, trzeba mieć co najmniej 60% dobrych", "retry": False, "pass": 60},
    "hard": {"label": "Trudny — jedna próba, wszystkie odpowiedzi muszą być dobre", "retry": False, "pass": 100},
}


def clean_questions(cfg) -> list:
    """Tylko poprawne pytania: tekst, min. 2 niepuste odpowiedzi, poprawna odpowiedź w zakresie."""
    out = []
    for q in cfg.get("questions", []):
        answers = [a for a in q.get("answers", []) if str(a).strip()]
        if not str(q.get("text", "")).strip() or len(answers) < 2:
            continue
        original = q.get("answers", [])
        correct_text = original[q["correct"]] if 0 <= q.get("correct", 0) < len(original) else None
        if correct_text is None or correct_text not in answers:
            continue
        out.append({**q, "answers": answers, "correct": answers.index(correct_text)})
    return out


class QuizRun:
    def __init__(self, cfg, rng=None):
        self.cfg = cfg
        self.rng = rng or random.Random()
        self.level = DIFFICULTY.get(cfg.get("difficulty"), DIFFICULTY["easy"])
        pool = clean_questions(cfg)
        n = int(cfg.get("num_questions") or 0)
        if 0 < n < len(pool):
            picked = sorted(self.rng.sample(range(len(pool)), n))
            pool = [pool[i] for i in picked]
        self.questions = pool
        self.index = 0
        self.first_try_correct = 0
        self._attempts = 0

    @property
    def total(self) -> int:
        return len(self.questions)

    @property
    def finished(self) -> bool:
        return self.index >= self.total

    def current(self):
        return None if self.finished else self.questions[self.index]

    def answer(self, i: int) -> dict:
        q = self.current()
        correct = i == q["correct"]
        if correct and self._attempts == 0:
            self.first_try_correct += 1
        if not correct:
            self._attempts += 1
        default = self.cfg.get("msg_correct" if correct else "msg_wrong", "")
        message = q.get("msg_correct" if correct else "msg_wrong") or default
        advance = correct or not self.level["retry"]
        return {"correct": correct, "message": message, "advance": advance}

    def advance(self):
        self.index += 1
        self._attempts = 0

    def percent(self) -> int:
        return round(100 * self.first_try_correct / self.total) if self.total else 100

    def passed(self) -> bool:
        return self.finished and self.percent() >= self.level["pass"]
