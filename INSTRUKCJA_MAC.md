# Jak zbudować aplikację na MacBooka (M2) — bez Maca

Aplikację na Maca buduje za Ciebie darmowy komputer w chmurze GitHuba (Mac z procesorem Apple, taki jak M2).
Ty tylko wgrywasz pliki, klikasz jeden przycisk i pobierasz gotowy plik. Za pierwszym razem zajmie to
ok. 20–30 minut, kolejne razy kilka.

---

## KROK 1. Załóż repozytorium (miejsce na pliki)

1. Wejdź na https://github.com i zaloguj się.
2. Kliknij **+** (prawy górny róg) → **New repository**.
3. **Repository name:** `our-little-christmas`
4. Zaznacz **Public** (publiczne) — wyjaśnienie niżej.
5. NIE zaznaczaj żadnych dodatkowych pól (README, .gitignore itd.).
6. Kliknij zielony **Create repository**.

**Dlaczego publiczne?** W repozytorium będzie tylko sam program z przykładowymi tekstami. Wszystkie Wasze zdjęcia,
filmy i teksty zostają u Ciebie i przenosisz je osobno (krok 6). W repozytorium publicznym budowanie jest
**darmowe i bez limitu**. W prywatnym GitHub liczy minuty na Macu 10 razy drożej (masz 2000 darmowych minut
miesięcznie), a przy niektórych kontach budowanie na Macu w prywatnych repozytoriach bywa blokowane. Jeśli
wolisz prywatne, zaznacz **Private** — jedna kompilacja zużyje ok. 100–200 z 2000 minut.

> Nigdy nie wgrywaj na GitHub swojej kopii zapasowej (`.zip` ze zdjęciami), chyba że repozytorium jest prywatne.

## KROK 2. Wgraj pliki projektu

1. Na Windowsie rozpakuj `OurLittleChristmas_do_GitHuba.zip` (prawy przycisk → **Wyodrębnij wszystkie**).
2. Wejdź do rozpakowanego folderu (czasem jest folder w folderze — wchodź, aż zobaczysz plik `run.py`). Zobaczysz m.in.: `app`, `assets`, `.github`, `run.py`, `build_mac.sh`...
3. Na stronie nowego repozytorium kliknij link **uploading an existing file**.
4. Zaznacz **wszystko** w tym folderze (Ctrl+A) i **przeciągnij** na okno przeglądarki.
5. Poczekaj, aż wszystkie pliki się wgrają (lista na stronie), przewiń w dół i kliknij zielony **Commit changes**.
6. **Sprawdź:** na głównej stronie repozytorium muszą być foldery `.github`, `app`, `assets` oraz pliki `run.py`,
   `build_mac.sh`, `OurLittleChristmas.spec`.

**Jeśli brakuje folderu `.github`** (zdarza się, że przeglądarka go pomija):
1. **Add file** → **Create new file**.
2. W polu nazwy wpisz dokładnie: `.github/workflows/build-mac.yml` (ukośniki same tworzą foldery).
3. Otwórz plik `.github\workflows\build-mac.yml` z rozpakowanego folderu w Notatniku, skopiuj całość i wklej.
4. Kliknij **Commit changes**.

## KROK 3. Zbuduj aplikację

1. Wejdź w zakładkę **Actions**. Jeśli GitHub pyta o zgodę na workflows, kliknij **I understand my workflows, go ahead and enable them**.
2. Po lewej wybierz **Zbuduj aplikację na Maca (M1 / M2 / M3)**.
3. Kliknij **Run workflow** → zielony **Run workflow**. (Budowanie mogło ruszyć samo po wgraniu plików — wtedy
   zobaczysz już trwający przebieg z żółtą kropką.)
4. Poczekaj. Zwykle od kilku do kilkunastu minut. Zielony ptaszek ✓ = gotowe.
5. Kliknij ten przebieg. Na stronie zobaczysz podsumowanie: **Samotest aplikacji: OK** i na samym dole
   sekcję **Artifacts** z plikiem **OurLittleChristmas-mac**. Kliknij go — pobierze się plik ZIP.

**Jeśli jest czerwony krzyżyk ✗:** kliknij nieudany krok, skopiuj ostatnie ok. 40 linijek logu i wyślij mi.
**Jeśli jest ptaszek, ale „Samotest: NIEPOWODZENIE”:** też wyślij mi log kroku „Budowanie aplikacji”.

## KROK 4. Przenieś plik na MacBooka (WAŻNE!)

Pobrany z GitHuba plik to ZIP, w którym jest drugi ZIP.

1. Kliknij pobrany plik prawym przyciskiem → **Wyodrębnij wszystkie**. W środku znajdziesz plik
   **`OurLittleChristmas-mac.zip`**.
2. **Tego drugiego ZIP-a NIE rozpakowuj na Windowsie!** Windows zniszczyłby aplikację (gubi uprawnienia i podpis).
3. Skopiuj go **bez rozpakowywania** na Maca: najlepiej **pendrivem** (najmniej komunikatów bezpieczeństwa),
   albo przez dysk w chmurze (OneDrive, Dysk Google, iCloud w przeglądarce) lub mail.
4. Skopiuj też swoją kopię zapasową aplikacji (plik `.zip` z panelu: Narzędzia i hasło → Eksportuj pełną kopię).
   **Wcześniej zresetuj postęp** (Narzędzia i hasło → Zresetuj cały postęp), żeby wszystkie okienka były zamknięte.

## KROK 5. Na MacBooku: instalacja

1. Kliknij dwukrotnie `OurLittleChristmas-mac.zip` — pojawi się **Our Little Christmas** (aplikacja).
2. Przeciągnij ją do folderu **Programy** (Applications).
3. Kliknij ją dwukrotnie.

**Jeśli aplikacja się otworzy — gotowe.** Jeśli macOS pisze, że nie może jej sprawdzić, że jest „uszkodzona”
albo od „nieznanego dewelopera” (zwykle po pobraniu z internetu lub AirDrop), zrób jedno z dwóch:

**Sposób A — jedno polecenie (najprostszy):**
1. Otwórz **Terminal** (Spotlight: naciśnij ⌘+spację, wpisz „Terminal”, Enter).
2. Wklej i naciśnij Enter:
   ```
   xattr -dr com.apple.quarantine "/Applications/Our Little Christmas.app"
   ```
3. Otwórz aplikację ponownie.

**Sposób B — przez ustawienia (w nowych macOS nie działa już „prawy przycisk → Otwórz”):**
1. Kliknij aplikację dwukrotnie; gdy pojawi się ostrzeżenie, kliknij **Gotowe** (nie „Przenieś do kosza”).
2. **Ustawienia systemowe → Prywatność i ochrona**, przewiń na dół do sekcji Bezpieczeństwo.
3. Przy komunikacie o zablokowanej aplikacji kliknij **Otwórz mimo to**, potwierdź hasłem lub Touch ID.

**Wymagany jest macOS 12 (Monterey) lub nowszy.** Jaki system ma Mac, sprawdzisz tak: menu Apple () → **O tym Macu**.
Jeśli jest starszy niż 12, zaktualizuj go w Ustawieniach systemowych → Ogólne → Uaktualnienie oprogramowania (MacBook z M2 to obsługuje).

## KROK 6. Wczytaj Wasze dane (zdjęcia, teksty, gry)

1. Uruchom aplikację → w lewym dolnym rogu kliknij **Panel administratora** → hasło **Christmas**
   (jeśli to świeża aplikacja).
2. **Narzędzia i hasło → Importuj kopię…** → wybierz plik kopii zapasowej → **Tak**.
3. Panel sam się zamknie, a ekran główny odświeży. Po imporcie zmieni się też hasło administratora na to z kopii.

**Lista kontrolna przed oddaniem prezentu:**
- [ ] Teksty, zdjęcia, filmy i muzyka są na miejscu (wejdź w „Podgląd dnia” kilku dni).
- [ ] Rok kalendarza i daty są poprawne (Wygląd i teksty → Rok kalendarza).
- [ ] Żadne okienko nie jest otwarte (postęp zresetowany przed kopią).
- [ ] Zagraj w każdą grę przyciskiem „▶ Przetestuj grę”.
- [ ] Hasło administratora jest Twoje, nie „Christmas”.
- [ ] Wejdź w pełny ekran i sprawdź, czy wszystko mieści się na ekranie MacBooka.

## Aktualizacje

- **Zmiana treści** (teksty, zdjęcia, daty): rób w aplikacji, wyeksportuj nową kopię i wczytaj ją na Macu
  (krok 6). Nie trzeba niczego budować od nowa.
- **Nowa wersja programu:** wgraj zmienione pliki na GitHub (Add file → Upload files, te same nazwy
  nadpiszą stare), poczekaj na nowe budowanie, pobierz i wymień aplikację w Programach. Dane są poza aplikacją
  (`~/Library/Application Support/OurLittleChristmas`), więc zostają. Przed wymianą zrób kopię zapasową.

## Opcja zaawansowana: kopia wbudowana w aplikację

Jeśli położysz plik kopii pod nazwą `kopia_startowa.zip` w głównym folderze repozytorium (obok `run.py`), zostanie
wbudowany w aplikację i wczytany sam przy pierwszym uruchomieniu na Macu — bez kroku 6. **Uwaga:** zdjęcia będą
wtedy w repozytorium, więc musi być **prywatne** (ustaw Private). Przeglądarka przyjmuje pliki do 25 MB; większe
trzeba wgrać aplikacją GitHub Desktop. Dla większości osób wygodniejszy jest zwykły import (krok 6).

## Gdy coś nie działa

| Problem | Co zrobić |
|---|---|
| Budowanie kończy się czerwonym krzyżykiem | Skopiuj koniec logu nieudanego kroku i wyślij mi. |
| Aplikacja „jest uszkodzona” / nie da się otworzyć | Sposób A lub B z kroku 5. Upewnij się, że ZIP nie był rozpakowany na Windowsie. |
| Aplikacja otwiera się i od razu znika | Otwórz folder `~/Library/Application Support/OurLittleChristmas` (Finder → Idź → Idź do folderu…), wyślij mi plik `blad.log`. |
| Aplikacja pokazała okienko „Coś poszło nie tak” | Aplikacja działa dalej; plik `blad.log` z tego samego folderu wyślij mi. |
| Film się nie odtwarza | Użyj pliku MP4 (H.264) lub MOV. |
| Piosenka ze Spotify się nie otwiera | Potrzebny internet oraz Spotify (aplikacja lub przeglądarka) na tym Macu. |
| Zapomniane hasło administratora | Wczytaj kopię zapasową (jest w niej Twoje hasło) lub usuń plik `admin.json` z folderu danych — wróci hasło „Christmas”. |
