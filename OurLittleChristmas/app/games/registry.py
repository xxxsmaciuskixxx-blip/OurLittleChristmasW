from app.games.choices.widget import ChoicesWidget
from app.games.maze.widget import MazeWidget
from app.games.puzzles.widget import PuzzleWidget
from app.games.quiz.widget import QuizWidget
from app.games.scratch_card.widget import ScratchWidget
from app.games.hearts.widget import HeartsWidget

GAME_WIDGETS = {"puzzle": PuzzleWidget, "quiz": QuizWidget, "choices": ChoicesWidget,
                "scratch": ScratchWidget, "hearts": HeartsWidget, "maze": MazeWidget}


def create_game(game_id, cfg, ctx, session=None, day_id=None):
    return GAME_WIDGETS[game_id](cfg, ctx, session, day_id)
