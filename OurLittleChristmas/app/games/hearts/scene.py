"""Zimowa wioska narysowana w całości w aplikacji (bez zewnętrznych plików) z ukrytymi serduszkami."""
import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
                           QRadialGradient)

from app.games.hearts.model import H, SPOT_BY_ID, W
from app.widgets.shapes import draw_bow, draw_heart, draw_sparkle


def _lin(x0, y0, x1, y1, *stops):
    g = QLinearGradient(x0, y0, x1, y1)
    for pos, col in stops:
        g.setColorAt(pos, QColor(col))
    return g


def _hide(p, sid, active):
    """Rysuje ukryte serduszko dokładnie w tym miejscu kolejności rysowania — to, co narysowane później, je zasłania."""
    if sid not in active:
        return
    s = SPOT_BY_ID[sid]
    col = QColor(s["color"])
    col.setAlpha(s["alpha"])
    draw_heart(p, s["x"], s["y"], s["size"], col)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, 90))
    p.drawEllipse(QPointF(s["x"] - s["size"] * 0.16, s["y"] - s["size"] * 0.18), s["size"] * 0.07, s["size"] * 0.05)


def _snow_blob(p, x, y, w, h, alpha=235):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(255, 255, 255, alpha))
    p.drawEllipse(QRectF(x - w / 2, y - h / 2, w, h))


def _pine(p, x, base, h, c1="#21705A", c2="#12402F", snow=True, wscale=1.0, lights=0):
    p.setPen(Qt.NoPen)
    tw = h * 0.045
    p.setBrush(QColor("#5A3A2A"))
    p.drawRect(QRectF(x - tw, base - h * 0.14, tw * 2, h * 0.14))
    n, top, fh = 4, base - h, h * 0.90
    step = fh / n
    for i in range(n):
        ya = top + i * step * 0.80
        yb = top + (i + 1) * step + step * 0.38
        w = h * (0.11 + i * 0.052) * wscale
        path = QPainterPath(QPointF(x, ya))
        path.quadTo(x - w * 0.55, (ya + yb) / 2, x - w, yb)
        path.quadTo(x, yb + step * 0.18, x + w, yb)
        path.quadTo(x + w * 0.55, (ya + yb) / 2, x, ya)
        p.setBrush(_lin(x - w, 0, x + w, 0, (0, c1), (1, c2)))
        p.drawPath(path)
        if snow:
            sy, sw = ya + (yb - ya) * 0.46, w * 0.52
            cap = QPainterPath(QPointF(x, ya))
            cap.quadTo(x - sw * 0.55, (ya + sy) / 2, x - sw, sy)
            cap.quadTo(x - sw * 0.5, sy + (yb - ya) * 0.12, x, sy + (yb - ya) * 0.04)
            cap.quadTo(x + sw * 0.5, sy + (yb - ya) * 0.14, x + sw, sy)
            cap.quadTo(x + sw * 0.55, (ya + sy) / 2, x, ya)
            p.setBrush(QColor(255, 255, 255, 235))
            p.drawPath(cap)
    if lights:
        rng = random.Random(int(x * 7 + base))
        cols = ["#FFD98A", "#FF9DB5", "#FFF1C9", "#9EE0FF"]
        for k in range(lights):
            i = rng.randrange(n)
            yy = top + i * step * 0.80 + step * rng.uniform(0.5, 1.2)
            ww = h * (0.11 + i * 0.052) * wscale * rng.uniform(-0.55, 0.55)
            c = QColor(cols[k % 4])
            glow = QRadialGradient(QPointF(x + ww, yy), h * 0.03)
            c0 = QColor(c); c0.setAlpha(190)
            c1_ = QColor(c); c1_.setAlpha(0)
            glow.setColorAt(0, c0); glow.setColorAt(1, c1_)
            p.setBrush(glow)
            p.drawEllipse(QPointF(x + ww, yy), h * 0.03, h * 0.03)
            p.setBrush(c)
            p.drawEllipse(QPointF(x + ww, yy), h * 0.009, h * 0.009)
    draw_sparkle(p, x, top + 1, max(4.0, h * 0.045), QColor("#FFE9A8"))


# ---------------------------------------------------------------- warstwy sceny
def _sky(p, A):
    p.fillRect(QRectF(0, 0, W, H), _lin(0, 0, 0, 470, (0, "#171233"), (0.45, "#35204F"), (0.8, "#7A3A5E"), (1, "#C8707A")))
    rng = random.Random(11)
    p.setPen(Qt.NoPen)
    for _ in range(90):
        x, y, r, a = rng.uniform(0, W), rng.uniform(0, 300), rng.uniform(0.7, 2.0), rng.randint(110, 235)
        p.setBrush(QColor(255, 244, 220, a))
        p.drawEllipse(QPointF(x, y), r, r)
    for x, y, r in ((160, 70, 7), (700, 60, 6), (800, 190, 5), (260, 200, 5)):
        draw_sparkle(p, x, y, r, QColor(255, 244, 205, 200))
    _hide(p, "starheart", A)
    glow = QRadialGradient(QPointF(985, 125), 170)
    glow.setColorAt(0, QColor(255, 236, 200, 120)); glow.setColorAt(1, QColor(255, 236, 200, 0))
    p.setBrush(glow)
    p.drawEllipse(QPointF(985, 125), 170, 170)
    p.setBrush(_lin(940, 70, 1030, 190, (0, "#FFF6E0"), (1, "#EBD9B8")))
    p.drawEllipse(QPointF(985, 125), 62, 62)
    p.setBrush(QColor(200, 180, 150, 70))
    for cx, cy, r in ((1005, 100, 11), (1012, 148, 15), (955, 150, 8)):
        p.drawEllipse(QPointF(cx, cy), r, r)
    _hide(p, "moon", A)


def _mountains(p, A):
    pts = [(0, 430), (120, 300), (210, 360), (330, 250), (450, 360), (560, 300), (700, 400), (820, 280),
           (940, 370), (1060, 300), (1200, 380), (1200, 480), (0, 480)]
    path = QPainterPath(QPointF(*pts[0]))
    for x, y in pts[1:]:
        path.lineTo(x, y)
    p.setPen(Qt.NoPen)
    p.setBrush(_lin(0, 250, 0, 480, (0, "#4A3A78"), (1, "#2E2354")))
    p.drawPath(path)
    p.setBrush(QColor("#EBDFF2"))
    for px, py in ((330, 250), (820, 280), (120, 300), (1060, 300), (560, 300)):
        cap = QPainterPath(QPointF(px, py))
        cap.lineTo(px - 38, py + 46)
        cap.lineTo(px - 14, py + 36)
        cap.lineTo(px, py + 56)
        cap.lineTo(px + 16, py + 38)
        cap.lineTo(px + 40, py + 48)
        cap.closeSubpath()
        p.drawPath(cap)
    _hide(p, "mountain", A)


def _far_hills(p, A):
    hill = QPainterPath(QPointF(0, 450))
    hill.cubicTo(200, 415, 400, 440, 600, 425)
    hill.cubicTo(800, 410, 1000, 420, 1200, 440)
    hill.lineTo(1200, 540); hill.lineTo(0, 540); hill.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(_lin(0, 420, 0, 540, (0, "#BFA8D2"), (1, "#D8C6E3")))
    p.drawPath(hill)
    for i, x in enumerate(range(20, 1200, 34)):
        _pine(p, x, 458 + math.sin(i) * 6, 58 + (i * 37) % 28, "#41407A", "#2D2C5C", wscale=1.0)


def _mid_hill(p, A):
    hill = QPainterPath(QPointF(0, 505))
    hill.cubicTo(250, 462, 520, 505, 780, 484)
    hill.cubicTo(950, 472, 1080, 470, 1200, 490)
    hill.lineTo(1200, 660); hill.lineTo(0, 660); hill.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(_lin(0, 470, 0, 660, (0, "#E4D4EC"), (1, "#F0E6F3")))
    p.drawPath(hill)
    for x, base, h in ((225, 525, 175), (560, 520, 150), (622, 524, 118), (700, 528, 135), (1190, 528, 150)):
        _pine(p, x, base, h, "#2A7A63", "#164A39", wscale=0.95)


def _ground(p, A):
    ground = QPainterPath(QPointF(0, 588))
    ground.cubicTo(300, 570, 700, 602, 1200, 582)
    ground.lineTo(1200, H); ground.lineTo(0, H); ground.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(_lin(0, 570, 0, H, (0, "#F8F0F8"), (1, "#E4D3EC")))
    p.drawPath(ground)
    for x, y, w, h in ((420, 622, 180, 22), (760, 700, 240, 26), (200, 705, 200, 24), (1000, 720, 180, 20)):
        _snow_blob(p, x, y, w, h, 110)


def _house(p, A):
    for gx in (348, 468):  # ciepła poświata na śniegu pod oknami
        g = QRadialGradient(QPointF(gx, 590), 70)
        g.setColorAt(0, QColor(255, 214, 120, 120)); g.setColorAt(1, QColor(255, 214, 120, 0))
        p.setPen(Qt.NoPen); p.setBrush(g)
        p.drawEllipse(QPointF(gx, 590), 70, 24)
    p.setBrush(_lin(0, 470, 0, 580, (0, "#7A4639"), (1, "#5E342C")))
    p.drawRect(QRectF(300, 470, 200, 112))
    p.setPen(QPen(QColor(0, 0, 0, 35), 1.2))
    for y in range(480, 580, 14):
        p.drawLine(QPointF(300, y), QPointF(500, y))
    # komin
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#8A4B3C"))
    p.drawRect(QRectF(445, 408, 26, 54))
    p.setBrush(QColor(255, 255, 255, 240))
    p.drawRoundedRect(QRectF(441, 402, 34, 11), 4, 4)
    # dym
    for x, y, r, a in ((456, 388, 11, 200), (467, 368, 14, 190), (483, 349, 17, 180), (503, 331, 20, 170)):
        p.setBrush(QColor(217, 206, 230, a))
        p.drawEllipse(QPointF(x, y), r, r)
    _hide(p, "smoke", A)
    # dach
    roof = QPainterPath(QPointF(282, 474)); roof.lineTo(400, 392); roof.lineTo(518, 474); roof.closeSubpath()
    p.setBrush(QColor("#3E2433"))
    p.drawPath(roof)
    snow = QPainterPath(QPointF(292, 468)); snow.lineTo(400, 396)
    snow.lineTo(508, 468); snow.quadTo(470, 478, 440, 466); snow.quadTo(405, 482, 372, 466)
    snow.quadTo(335, 480, 292, 468)
    p.setBrush(QColor(255, 255, 255, 245))
    p.drawPath(snow)
    # drzwi
    p.setBrush(QColor("#4A2A25"))
    p.drawRoundedRect(QRectF(385, 520, 40, 62), 5, 5)
    p.setBrush(QColor("#E8C26A"))
    p.drawEllipse(QPointF(416, 553), 2.6, 2.6)
    # okna
    for wx in (325, 445):
        p.setBrush(QColor("#3B2220"))
        p.drawRect(QRectF(wx - 4, 496, 54, 50))
        p.setBrush(_lin(0, 500, 0, 542, (0, "#FFE9A8"), (1, "#F2B35E")))
        p.drawRect(QRectF(wx, 500, 46, 42))
        if wx == 325:
            _hide(p, "window", A)
        p.setPen(QPen(QColor("#3B2220"), 2.5))
        p.drawLine(QPointF(wx + 23, 500), QPointF(wx + 23, 542))
        p.drawLine(QPointF(wx, 521), QPointF(wx + 46, 521))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 235))
        p.drawRoundedRect(QRectF(wx - 6, 541, 58, 8), 4, 4)


def _fence_and_sign(p, A):
    p.setPen(Qt.NoPen)
    for x in range(236, 540, 22):
        p.setBrush(QColor("#C9A27A"))
        p.drawRect(QRectF(x, 566, 13, 44))
        p.setBrush(QColor(255, 255, 255, 235))
        p.drawRoundedRect(QRectF(x - 1, 562, 15, 8), 4, 4)
    p.setBrush(QColor("#A9835E"))
    p.drawRect(QRectF(232, 580, 312, 6))
    p.drawRect(QRectF(232, 596, 312, 6))
    # tabliczka
    p.setBrush(QColor("#6A4630"))
    p.drawRect(QRectF(561, 562, 10, 70))
    p.setBrush(QColor("#B88B5A"))
    p.drawRoundedRect(QRectF(535, 566, 62, 40), 6, 6)
    p.setBrush(QColor(255, 255, 255, 240))
    p.drawRoundedRect(QRectF(533, 560, 66, 12), 6, 6)
    _hide(p, "sign", A)


def _pond(p, A):
    p.setPen(QPen(QColor("#9CC6DA"), 2))
    p.setBrush(_lin(370, 650, 670, 710, (0, "#C9E8F4"), (1, "#8FC0DA")))
    p.drawEllipse(QRectF(370, 646, 300, 70))
    _hide(p, "ice", A)
    p.setPen(QPen(QColor(255, 255, 255, 150), 2, Qt.SolidLine, Qt.RoundCap))
    for x1, y1, x2, y2 in ((420, 672, 470, 664), (560, 700, 620, 692), (500, 662, 540, 658), (600, 668, 640, 676)):
        p.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def _gifts(p, A):
    p.setPen(Qt.NoPen)
    for x, y, w, h, body in ((225, 600, 56, 40, "#B8334F"), (270, 578, 62, 62, "#2F6B57"), (318, 606, 44, 34, "#C99A3F")):
        p.setBrush(QColor(0, 0, 0, 40))
        p.drawEllipse(QRectF(x - 4, y + h - 6, w + 10, 12))
        p.setBrush(QColor(body))
        p.drawRoundedRect(QRectF(x, y, w, h), 4, 4)
        p.setBrush(QColor("#F3D98A"))
        p.drawRect(QRectF(x + w / 2 - 4, y, 8, h))
        p.drawRect(QRectF(x, y + h / 2 - 4, w, 8))
        draw_bow(p, x + w / 2, y - 2, w * 0.28, QColor("#F3D98A"))
        p.setPen(Qt.NoPen)
    p.setBrush(QColor("#FFF5E9"))
    p.drawRoundedRect(QRectF(288, 588, 26, 28), 3, 3)
    _hide(p, "gift", A)


def _sled(p, A):
    p.setPen(QPen(QColor("#B9B2C4"), 3, Qt.SolidLine, Qt.RoundCap))
    for y in (660, 668):
        path = QPainterPath(QPointF(962, y - 14)); path.quadTo(955, y, 972, y); path.lineTo(1066, y)
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#7A4A2C"))
    p.drawRoundedRect(QRectF(972, 636, 96, 22), 5, 5)
    p.setBrush(QColor("#5E3820"))
    for x in (984, 1010, 1036, 1056):
        p.drawRect(QRectF(x, 656, 4, 8))
    _hide(p, "sled", A)


def _tree3(p, A):
    _hide(p, "behindtree", A)  # serduszko rysujemy PRZED drzewem, więc pień je częściowo zasłania
    _pine(p, 905, 612, 270, "#1F6B55", "#12402F", wscale=1.0, lights=6)


def _lamp(p, A):
    p.setPen(Qt.NoPen)
    halo = QRadialGradient(QPointF(845, 458), 70)
    halo.setColorAt(0, QColor(255, 230, 150, 150)); halo.setColorAt(1, QColor(255, 230, 150, 0))
    p.setBrush(halo)
    p.drawEllipse(QPointF(845, 458), 70, 70)
    p.setBrush(QColor("#2B2330"))
    p.drawRect(QRectF(841, 478, 8, 134))
    p.drawRoundedRect(QRectF(832, 606, 26, 8), 3, 3)
    p.setBrush(QColor("#2B2330"))
    p.drawRoundedRect(QRectF(826, 430, 38, 8), 3, 3)
    p.drawRoundedRect(QRectF(828, 476, 34, 6), 2, 2)
    p.setBrush(_lin(0, 438, 0, 476, (0, "#FFE9A8"), (1, "#F3B866")))
    p.drawRect(QRectF(830, 438, 30, 38))
    _hide(p, "lamp", A)
    p.setPen(QPen(QColor("#2B2330"), 2))
    p.drawLine(QPointF(845, 438), QPointF(845, 476))


def _snowman(p, A):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 38))
    p.drawEllipse(QRectF(700, 622, 130, 22))
    for cx, cy, r in ((760, 585, 56), (760, 515, 40), (760, 463, 28)):
        p.setBrush(_lin(cx - r, cy - r, cx + r, cy + r, (0, "#FFFFFF"), (1, "#D9D2E6")))
        p.drawEllipse(QPointF(cx, cy), r, r)
    # kapelusz
    p.setBrush(QColor("#2A2230"))
    p.drawRect(QRectF(742, 410, 36, 28))
    p.drawRoundedRect(QRectF(731, 434, 58, 8), 3, 3)
    p.setBrush(QColor("#C9446A"))
    p.drawRect(QRectF(742, 428, 36, 6))
    # twarz
    p.setBrush(QColor("#2A2230"))
    p.drawEllipse(QPointF(751, 457), 2.8, 2.8)
    p.drawEllipse(QPointF(769, 457), 2.8, 2.8)
    nose = QPainterPath(QPointF(760, 465)); nose.lineTo(782, 469); nose.lineTo(760, 472); nose.closeSubpath()
    p.setBrush(QColor("#F08A3C"))
    p.drawPath(nose)
    # szalik
    p.setBrush(QColor("#C9446A"))
    p.drawRoundedRect(QRectF(731, 482, 58, 12), 6, 6)
    p.drawRoundedRect(QRectF(772, 486, 12, 34), 4, 4)
    # guziki i ręce
    p.setBrush(QColor("#2A2230"))
    for y in (505, 522, 539):
        p.drawEllipse(QPointF(752, y), 2.8, 2.8)
    p.setPen(QPen(QColor("#5A3A2A"), 3.5, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(721, 510), QPointF(690, 486))
    p.drawLine(QPointF(799, 510), QPointF(832, 492))
    _hide(p, "snowman", A)


def _birdhouse(p, A):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#5E4030"))
    p.drawRect(QRectF(1002, 545, 7, 68))
    p.setBrush(QColor("#B8633F"))
    p.drawRect(QRectF(980, 505, 50, 38))
    roof = QPainterPath(QPointF(970, 508)); roof.lineTo(1005, 476); roof.lineTo(1040, 508); roof.closeSubpath()
    p.setBrush(QColor("#4A2A25"))
    p.drawPath(roof)
    p.setBrush(QColor(255, 255, 255, 240))
    p.drawRoundedRect(QRectF(990, 476, 30, 8), 4, 4)
    _hide(p, "birdhouse", A)


def _snow_print(p, A):
    _hide(p, "snowprint", A)


def _big_trees(p, A):
    _pine(p, 70, 622, 380, "#1F6B55", "#10382B", wscale=1.0, lights=14)
    _hide(p, "bigtree", A)
    _pine(p, 1135, 618, 330, "#1F6B55", "#10382B", wscale=1.0, lights=11)
    _hide(p, "tree2", A)


def _front_snow(p, A):
    p.setPen(Qt.NoPen)
    mound = QPainterPath(QPointF(0, 690)); mound.cubicTo(80, 660, 190, 690, 260, 760)
    mound.lineTo(0, 760); mound.closeSubpath()
    p.setBrush(_lin(0, 660, 0, 760, (0, "#FFFFFF"), (1, "#E6D7EE")))
    p.drawPath(mound)
    mound2 = QPainterPath(QPointF(1200, 700)); mound2.cubicTo(1120, 690, 1040, 730, 980, 760)
    mound2.lineTo(1200, 760); mound2.closeSubpath()
    p.drawPath(mound2)
    # krzak z jagodami
    for cx, cy, w, h, col in ((30, 650, 90, 60, "#17483A"), (88, 658, 100, 54, "#1E5A44"), (58, 640, 80, 50, "#1E5A44")):
        p.setBrush(QColor(col))
        p.drawEllipse(QPointF(cx, cy), w / 2, h / 2)
    p.setBrush(QColor(255, 255, 255, 235))
    p.drawEllipse(QPointF(58, 618), 36, 10)
    rng = random.Random(5)
    p.setBrush(QColor("#D1385E"))
    for _ in range(16):
        p.drawEllipse(QPointF(rng.uniform(8, 120), rng.uniform(634, 676)), 4.6, 4.6)
    _hide(p, "berries", A)


LAYERS = (_sky, _mountains, _far_hills, _mid_hill, _ground, _house, _fence_and_sign, _pond, _gifts, _sled,
          _tree3, _lamp, _snowman, _birdhouse, _snow_print, _big_trees, _front_snow)


def paint_scene(p, active_ids):
    p.setRenderHint(QPainter.Antialiasing)
    active = set(active_ids)
    for layer in LAYERS:
        layer(p, active)


_CACHE = {}


def render_scene(active_ids, scale=1.4) -> QPixmap:
    """Gotowy obraz sceny z serduszkami z `active_ids` (zapamiętywany, bo rysowanie chwilę trwa)."""
    key = (frozenset(active_ids), scale)
    if key not in _CACHE:
        img = QImage(int(W * scale), int(H * scale), QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.scale(scale, scale)
        paint_scene(p, active_ids)
        p.end()
        _CACHE[key] = QPixmap.fromImage(img)
        if len(_CACHE) > 6:
            _CACHE.pop(next(iter(_CACHE)))
    return _CACHE[key]
