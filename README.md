# Our Little Christmas ❤️ — wersja końcowa (etapy 1–7)

Ten folder to początek aplikacji. Działa: ekran główny, 24 okienka, daty, stany okienek,
śnieg, światełka, pełny ekran, zapis postępu, hasło admina (zahaszowane), tryb testowy.
Etap 3: system bloków nagród (wiadomość, zdjęcie, galeria, film, voucher, list, przycisk,
dekoracja) i okno nagrody po kliknięciu dostępnego dnia.
Etap 5: panel administratora (patrz niżej).
Etap 4: sześć minigier (puzzle, quiz, co wybierasz, zdrapka, znajdź serduszka, labirynt).
Etap 6: kopie zapasowe (patrz niżej).
Etap 7: budowanie aplikacji na MacBooka (M1/M2/M3) w chmurze — krok po kroku w pliku INSTRUKCJA_MAC.md.

## Wygląd (wersja z ulepszeniami)

Ekran główny ma girlandę ze światełkami, ciepłą poświatę, miękkie światła w tle, śnieg w kilku warstwach, ozdobny
separator, pasek postępu i plakietkę „DZIŚ” na dzisiejszym okienku. Okienka mają połysk, śnieżne czapeczki,
oddychającą poświatę i błyski. Okna nagród i gier mają ozdoby w rogach i miękkie cienie kart, a po wygranej
w grze unoszą się serduszka. Animacje wyłączysz przyciskiem „Animacje” na ekranie głównym.

## Kopie zapasowe i przenoszenie na inny komputer

Panel administratora → „Narzędzia i hasło” → „Kopie zapasowe”.
- „Eksportuj pełną kopię…” zapisuje jeden plik ZIP ze wszystkim (teksty, zdjęcia, filmy, muzyka, gry, nagrody,
  hasło i — jeśli zaznaczysz — postęp). Chcesz oddać aplikację dziewczynie? Najpierw zresetuj postęp albo odznacz
  „Dołącz postęp”.
- „Importuj kopię…” na innym komputerze przywraca wszystko. Kopia jest najpierw sprawdzana (sumy kontrolne),
  a przed zmianą powstaje kopia bezpieczeństwa Twoich obecnych danych w folderze „backups”. Gdy coś pójdzie nie
  tak, Twoje dane zostają nietknięte.
- Raz dziennie aplikacja sama zapisuje lekką kopię ustawień (7 ostatnich) — można ją przywrócić z listy.

## Blok „Piosenka (Spotify)”

W edycji nagrody: „＋ Dodaj blok” → „Piosenka (Spotify)”. Wklej link (Spotify → prawy przycisk na piosence →
Udostępnij → Kopiuj link do utworu), wpisz podpis (np. „Piosenka, która kojarzy mi się z Tobą”), tytuł i wykonawcę.
Przycisk „Pobierz tytuł i okładkę” (wymaga internetu) uzupełni tytuł i okładkę na płycie. Płyta kręci się w aplikacji,
a po kliknięciu „Posłuchaj w Spotify” piosenka otwiera się w Spotify (potrzebny internet i Spotify na jej komputerze).

## Panel administratora — zmieniasz wszystko myszką

Jak wejść: kliknij mały napis „Panel administratora” w lewym dolnym rogu ekranu głównego
(albo naciśnij Ctrl+Shift+A). Domyślne hasło: Christmas — zmień je zaraz w zakładce „Narzędzia i hasło”.

Zakładki:
- Dni i nagrody: wybierasz dzień z listy po lewej. Ustawiasz tytuł, opis, własną datę, ukrycie okienka,
  ręczne odblokowanie, grę. Niżej budujesz nagrodę z bloków: „＋ Dodaj blok” (wiadomość, zdjęcie, galeria,
  film, voucher, list, przycisk, dekoracja), „Edytuj” (albo dwuklik), „Duplikuj”, „Usuń”, strzałki ▲ ▼ lub
  przeciąganie myszką zmieniają kolejność. „Podgląd nagrody” pokazuje, jak to wygląda u niej.
  „Skopiuj z dnia…” i „Zamień z dniem…” przenoszą zawartość między dniami (daty zostają przy okienkach).
- Gry: konfiguracja sześciu gier (zakładka na każdą). Puzzle: zdjęcie i liczba elementów. Quiz: pytania,
  odpowiedzi (2–4), poprawna odpowiedź, komunikaty, poziom trudności, ile pytań zadać. Co wybierasz:
  rundy z dwiema opcjami i komentarzami. Zdrapka: ukryty tekst/zdjęcie, napis na zdrapce, ile zdrapać.
  Znajdź serduszka: ile serduszek ukryć w zimowej wiosce (3–17), ile podpowiedzi i numer układu kryjówek
  (z podglądem, gdzie są ukryte). Labirynt:
  rozmiar i numer układu (z podglądem). Każda gra ma własną nagrodę z bloków i przycisk „▶ Przetestuj grę”
  (test niczego nie zapisuje w postępie). Którą grę ma dany dzień, wybierasz w „Dni i nagrody”.
- Wygląd i teksty: nazwa aplikacji, nagłówek, tekst powitalny, rok kalendarza, kolory, zdjęcie w tle, muzyka.
- Media: wszystkie dodane pliki; plik używany w jakimś dniu jest chroniony przed usunięciem.
- Narzędzia i hasło: tryb testowy (udawana data, odblokowanie wszystkich dni — bez zapisu prawdziwego
  postępu), reset postępu, zmiana hasła, otwarcie folderu z danymi.

Zmiany zapisują się same. Zdjęcia i filmy są kopiowane do folderu danych aplikacji, więc oryginały
możesz potem usunąć z pulpitu.

## Jak to działa dla niej

Okienko z grą ma podpis „Zagraj”. Po kliknięciu otwiera się gra; po ukończeniu pojawia się „Odbierz nagrodę”,
a potem nagroda: najpierw nagroda za grę, potem bloki dnia. Postęp zapisuje się od razu; w „Znajdź serduszka”
znalezione serduszka są zapamiętane, więc zamknięcie gry w połowie niczego nie traci.

## Zobacz wszystkie rodzaje bloków naraz (tryb demo)

    python run.py --demo

Uruchamia się na tymczasowych danych (nic nie jest zapisywane, Twoje prawdziwe dane są bezpieczne).
Kliknij okienko nr 1 — zobaczysz przykład każdego rodzaju bloku. Film w demo jest pusty
(prawdziwy film dodasz w panelu administratora w Etapie 5).

Gdyby odtwarzanie filmów sprawiało kłopot na jakimś komputerze, można je wyłączyć:
w Wierszu polecenia wpisz  set OLC_DISABLE_VIDEO=1  i dopiero potem  python run.py

## Jak obejrzeć aplikację na Windowsie (do testów)

1. Wejdź na https://www.python.org/downloads/ i pobierz Pythona (wersja 3.11 lub 3.12).
   W instalatorze ZAZNACZ pole „Add python.exe to PATH”, potem „Install Now”.
2. Rozpakuj ten ZIP, np. na Pulpit (powstanie folder OurLittleChristmas).
3. Otwórz folder OurLittleChristmas, kliknij w pasek adresu u góry okna, wpisz `cmd` i naciśnij Enter.
   Otworzy się czarne okno (Wiersz polecenia) już we właściwym folderze.
4. Wklej (prawy przycisk myszy = wklej) i naciśnij Enter:
       pip install PySide6
   (pobiera się kilkaset MB, poczekaj aż wróci znak zachęty)
5. Uruchom aplikację:
       python run.py
   Pojawi się okno z kalendarzem. Dziś jeszcze żadne okienko się nie otworzy
   (pierwsze otwiera się 1 grudnia).

## Jak sprawdzić inne dni (tryb testowy)

Postęp w trybie testowym NIE jest zapisywany — nic nie psujesz.

    python run.py --test-date 2026-12-10      (udaje, że jest 10 grudnia)
    python run.py --unlock-all                (odblokowuje wszystkie dni)

## Testy automatyczne (opcjonalnie)

    pip install pytest
    python -m pytest

## Gdzie są dane

Windows: %APPDATA%\OurLittleChristmas      Mac: ~/Library/Application Support/OurLittleChristmas
Domyślne hasło administratora: Christmas (panel pojawi się w Etapie 5, hasło będzie można zmienić).
