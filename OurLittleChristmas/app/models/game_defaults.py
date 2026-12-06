"""Domyślne konfiguracje sześciu gier (do zmiany w panelu administratora)."""
from app.models.blocks import new_block, new_id


def _reward(title, body):
    return {"blocks": [new_block("text", title=title, body=body, signature="Twój ❤️")]}


def default_games() -> dict:
    return {
        "puzzle": {
            "photo": None, "pieces": 9,
            "intro": "Ułóż nasze zdjęcie! Kliknij dwa kawałki albo przeciągnij jeden na drugi, żeby je zamienić.",
            "success_message": "Brawo! Udało Ci się ułożyć nasze zdjęcie ❤️",
            "reward": _reward("Nagroda za puzzle", "Tu wpisz nagrodę za ułożenie puzzli."),
        },
        "quiz": {
            "difficulty": "easy", "num_questions": 0,
            "intro": "Sprawdźmy, jak dobrze mnie znasz!",
            "msg_correct": "Brawo, dobrze mnie znasz! ❤️", "msg_wrong": "Ojej, to nie to… ale i tak Cię kocham.",
            "success_message": "Znasz mnie na wylot!",
            "questions": [
                {"id": new_id(), "text": "Jakie jest moje ulubione jedzenie? (zmień to pytanie w panelu)",
                 "answers": ["Pizza", "Sushi", "Pierogi"], "correct": 0, "msg_correct": "", "msg_wrong": ""},
                {"id": new_id(), "text": "Gdzie chciałbym pojechać na wakacje? (zmień to pytanie w panelu)",
                 "answers": ["Włochy", "Islandia", "Hiszpania"], "correct": 1, "msg_correct": "", "msg_wrong": ""},
                {"id": new_id(), "text": "Jaki jest mój ulubiony kolor? (zmień to pytanie w panelu)",
                 "answers": ["Niebieski", "Zielony"], "correct": 0, "msg_correct": "", "msg_wrong": ""},
            ],
            "reward": _reward("Nagroda za quiz", "Tu wpisz nagrodę za ukończenie quizu."),
        },
        "choices": {
            "intro": "Co wybierasz? Kliknij to, co bardziej Ci się podoba.",
            "rounds": [
                {"id": new_id(), "prompt": "Wieczór we dwoje:", "option_a": "Film pod kocem", "option_b": "Spacer w śniegu",
                 "comment_a": "Świetny wybór, przygotuję popcorn!", "comment_b": "Weźmiemy gorącą czekoladę!"},
                {"id": new_id(), "prompt": "Śniadanie:", "option_a": "Naleśniki", "option_b": "Jajecznica",
                 "comment_a": "Naleśniki z dżemem — zrobione!", "comment_b": "Z szczypiorkiem, jak lubisz."},
            ],
            "final_message": "Wszystkie Twoje wybory są dla mnie idealne.",
            "success_message": "Gotowe! Zobaczmy, co dla Ciebie mam.",
            "reward": _reward("Nagroda za wybory", "Tu wpisz nagrodę za grę „Co wybierasz?”."),
        },
        "scratch": {
            "hidden_text": "Kocham Cię najmocniej na świecie!", "hidden_image": None,
            "cover_text": "Zdrap mnie ❤", "threshold": 55,
            "intro": "Zdrap srebrną warstwę myszką lub gładzikiem (przytrzymaj i przeciągaj).",
            "success_message": "Odsłoniłaś niespodziankę!",
            "reward": _reward("Nagroda za zdrapkę", "Tu wpisz nagrodę za zdrapkę."),
        },
        "hearts": {
            "count": 10, "seed": 5, "hints": 3,
            "intro": "Zimowa wioska kryje ukryte serduszka. Poszukaj ich i kliknij każde, które znajdziesz!",
            "success_message": "Znalazłaś wszystkie serduszka!",
            "reward": _reward("Nagroda za serduszka", "Tu wpisz nagrodę za znalezienie serduszek."),
        },
        "maze": {
            "difficulty": "easy", "seed": 7,
            "intro": "Poprowadź serduszko do drugiego serca. Strzałki lub WASD, albo kliknij miejsce w labiryncie.",
            "success_message": "Dotarłaś do mojego serca!",
            "reward": _reward("Nagroda za labirynt", "Tu wpisz nagrodę za labirynt."),
        },
    }
