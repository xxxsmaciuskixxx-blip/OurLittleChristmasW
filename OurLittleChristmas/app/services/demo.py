"""Tryb demo: tymczasowe dane z przykładami wszystkich rodzajów bloków.
Obrazki są generowane na miejscu, a wszystko ląduje w katalogu tymczasowym."""
import tempfile
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter

from app.models.blocks import add_gallery_image, new_block
from app.services.data_store import DataStore
from app.services.media_service import MediaService
from app.widgets.shapes import draw_heart


def _make_image(path: Path, w, h, c1, c2, text):
    img = QImage(w, h, QImage.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, w, h)
    g.setColorAt(0, QColor(c1))
    g.setColorAt(1, QColor(c2))
    p.fillRect(0, 0, w, h, g)
    draw_heart(p, w / 2, h * 0.42, min(w, h) * 0.45, QColor(255, 255, 255, 190))
    f = QFont("Georgia")
    f.setPixelSize(int(h * 0.09))
    f.setItalic(True)
    p.setFont(f)
    p.setPen(QColor("white"))
    p.drawText(QRectF(0, h * 0.78, w, h * 0.15), Qt.AlignCenter, text)
    p.end()
    img.save(str(path))


def build_demo_store():
    root = Path(tempfile.mkdtemp(prefix="olc_demo_"))
    store = DataStore(root)
    media = MediaService(root)
    imgs = []
    palette = [("#C95D78", "#6F233D"), ("#D8B875", "#C95D78"), ("#6F233D", "#D8B875"), ("#F4DDE2", "#C95D78")]
    for i, (a, b) in enumerate(palette):
        src = root / f"_demo{i}.png"
        _make_image(src, 900, 600, a, b, f"Nasze zdjęcie {i + 1}")
        imgs.append(media.import_file(src, "photos"))
    gallery = new_block("gallery")
    for i, rel in enumerate(imgs):
        add_gallery_image(gallery, rel, f"Wspomnienie {i + 1}")
    blocks = [
        new_block("decoration", style="hearts"),
        new_block("text", title="Wiadomość z formatowaniem",
                  body="Kocham Cię **bardzo mocno**, *naprawdę* i ==na zawsze==.\nTo jest druga linijka.",
                  signature="Twój ❤️"),
        new_block("photo", image=imgs[0], caption="Zdjęcie z podpisem", description="A tu dłuższy opis zdjęcia."),
        new_block("decoration", style="divider"),
        new_block("gallery", images=gallery["images"]),
        new_block("voucher", name="Voucher na masaż", description="60 minut relaksu tylko dla Ciebie.",
                  image=imgs[1], terms="Do wykorzystania w weekend.", valid_until="2027-03-31",
                  instructions="Pokaż ten voucher i wybierz termin."),
        new_block("decoration", style="bow"),
        new_block("letter", title="Moja kochana", body="Dziękuję Ci za każdy dzień.\n\nZa **każdy** uśmiech.",
                  signature="Na zawsze Twój"),
        new_block("button", label="Kliknij, mam coś jeszcze", action="message",
                  message_title="Mała niespodzianka", message_body="Kocham Cię najbardziej na świecie!"),
        new_block("button", label="Odsłoń drugą niespodziankę", action="reveal", reveal_blocks=[
            new_block("text", title="Ukryta wiadomość", body="Ta treść była ukryta pod przyciskiem.", signature=""),
            new_block("photo", image=imgs[2], caption="Ukryte zdjęcie")]),
        new_block("spotify", url="https://open.spotify.com/track/4uLU6hMCjMI75M1A2tKUQC", title="Nasza piosenka",
                  artist="Wykonawca", cover=imgs[3]),
        new_block("video", video=None, caption="Tu będzie film (dodasz go w panelu administratora)"),
        new_block("decoration", style="snow"),
        new_block("decoration", style="envelope"),
    ]
    store.update_day(1, title="DEMO: wszystkie rodzaje bloków", reward={"blocks": blocks})
    return store
