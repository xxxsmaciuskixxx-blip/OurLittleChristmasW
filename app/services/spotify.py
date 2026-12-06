"""Linki Spotify: bezpieczne sprawdzanie adresu i (opcjonalne) pobranie tytułu oraz okładki.

Aplikacja NIE odtwarza muzyki ze Spotify — przycisk otwiera link w przeglądarce lub aplikacji Spotify.
Otwierane są wyłącznie adresy Spotify (open.spotify.com, spotify.link, spotify:...)."""
import json
import re
import urllib.parse
import urllib.request

KINDS = "track|album|playlist|artist|episode|show"
_ID = r"[A-Za-z0-9]{10,32}"
_WEB = re.compile(rf"https?://open\.spotify\.com/(?:intl-[a-z]{{2,5}}/)?(?P<kind>{KINDS})/(?P<id>{_ID})(?:[/?#].*)?", re.I)
_URI = re.compile(rf"spotify:(?P<kind>{KINDS}):(?P<id>{_ID})", re.I)
_SHORT = re.compile(r"https?://spotify\.link/[A-Za-z0-9]{4,32}(?:[/?#].*)?", re.I)
_CDN_HOSTS = ("scdn.co", "spotifycdn.com")
MAX_IMAGE_BYTES = 5 * 1024 * 1024


class SpotifyError(Exception):
    """Błąd z czytelnym komunikatem dla użytkownika."""


def normalize_spotify_url(text):
    """Zwraca czysty, bezpieczny adres https albo None, jeśli to nie jest link Spotify."""
    if not text:
        return None
    text = text.strip()
    m = _WEB.fullmatch(text)
    if m:
        return f"https://open.spotify.com/{m['kind'].lower()}/{m['id']}"
    m = _URI.fullmatch(text)
    if m:
        return f"https://open.spotify.com/{m['kind'].lower()}/{m['id']}"
    m = _SHORT.fullmatch(text)
    if m:
        return "https://spotify.link/" + text.split("spotify.link/", 1)[1].split("?")[0].split("#")[0].strip("/")
    return None


def _read(opener, req, timeout, limit=None):
    try:
        with opener(req, timeout=timeout) as resp:
            data = resp.read(limit + 1) if limit else resp.read()
    except Exception as e:  # brak internetu, limit czasu, błąd serwera itp.
        raise SpotifyError("Nie udało się połączyć ze Spotify. Sprawdź internet albo wpisz tytuł i okładkę ręcznie.") from e
    if limit and len(data) > limit:
        raise SpotifyError("Okładka jest zbyt duża.")
    return data


def _cdn_ok(url: str) -> bool:
    p = urllib.parse.urlparse(url)
    host = (p.hostname or "").lower()
    return p.scheme == "https" and any(host == h or host.endswith("." + h) for h in _CDN_HOSTS)


def fetch_track_info(url, opener=None, timeout=6) -> dict:
    """Pobiera publiczne dane (tytuł, okładkę) przez oficjalny adres oEmbed Spotify."""
    url = normalize_spotify_url(url)
    if not url or "spotify.link" in url:
        raise SpotifyError("Wklej pełny link do utworu z Spotify (open.spotify.com/track/…), a nie skrócony.")
    opener = opener or urllib.request.urlopen
    api = "https://open.spotify.com/oembed?url=" + urllib.parse.quote(url, safe="")
    req = urllib.request.Request(api, headers={"User-Agent": "OurLittleChristmas/1.0"})
    try:
        info = json.loads(_read(opener, req, timeout, 256 * 1024).decode("utf-8"))
    except ValueError as e:
        raise SpotifyError("Spotify odpowiedziało w nieoczekiwany sposób. Wpisz tytuł ręcznie.") from e
    thumb_url = info.get("thumbnail_url") or ""
    thumb = None
    if thumb_url and _cdn_ok(thumb_url):
        thumb = _read(opener, urllib.request.Request(thumb_url, headers={"User-Agent": "OurLittleChristmas/1.0"}),
                      timeout, MAX_IMAGE_BYTES)
    return {"title": str(info.get("title") or "").strip(), "thumbnail": thumb}
