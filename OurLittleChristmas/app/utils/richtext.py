"""Prosty zapis formatowania dla użytkownika-administratora:
**pogrubienie**, *kursywa*, ==wyróżnienie==. Całość jest bezpiecznie escapowana."""
import html
import re


def to_html(text: str, highlight_bg: str = "#D8B875", highlight_fg: str = "#6F233D") -> str:
    s = html.escape(text or "", quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s, flags=re.S)
    s = re.sub(r"==(.+?)==", rf'<span style="background-color:{highlight_bg};color:{highlight_fg};">&nbsp;\1&nbsp;</span>',
               s, flags=re.S)
    s = re.sub(r"\*(?!\s)(.+?)(?<!\s)\*", r"<i>\1</i>", s, flags=re.S)
    return s.replace("\n", "<br>")
