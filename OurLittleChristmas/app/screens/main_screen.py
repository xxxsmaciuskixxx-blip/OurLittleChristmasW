"""Ekran główny: nagłówek, 24 okienka, licznik, data, śnieg i światełka."""
import math

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QGraphicsDropShadowEffect
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QMessageBox, QPushButton,
                               QScrollArea, QVBoxLayout, QWidget)

from app.models.defaults import GAMES
from app.services.day_logic import DayState
from app.utils.dates import format_date_pl, short_date
from app.utils.theme import palette_from_settings
from app.widgets.ambient import AmbientLayer
from app.widgets.day_tile import DayTile
from app.widgets.decor import OrnamentDivider, ProgressHearts, paint_soft_background

MIN_TILE = 84


class MainScreen(QWidget):
    def __init__(self, session, window):
        super().__init__()
        self.session = session
        self.window_ref = window
        self.palette_ = palette_from_settings(session.store.settings)
        self.tiles = {}
        self._cols = 0
        self._build_ui()
        self.ambient = AmbientLayer(self, session.store.settings.get("animations", True))
        self.ambient.raise_()
        self.refresh()
        self._phase = 0.0
        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(60)
        self._anim_timer.timeout.connect(self._tick_tiles)
        if session.store.settings.get("animations", True):
            self._anim_timer.start()
        self._clock = QTimer(self)
        self._clock.setInterval(60_000)
        self._clock.timeout.connect(self.refresh)
        self._clock.start()

    def _tick_tiles(self):
        self._phase += 0.12
        for t in self.tiles.values():
            if not t.isHidden():
                t.tick(self._phase)

    # ---------- budowa ----------
    def _font(self, size, bold=False, italic=False):
        f = QFont("Georgia")
        f.setPixelSize(size)
        f.setBold(bold)
        f.setItalic(italic)
        return f

    def _pill(self, text, slot):
        b = QPushButton(text)
        b.setCursor(Qt.PointingHandCursor)
        b.setFont(self._font(13))
        b.setStyleSheet(
            f"QPushButton{{color:{self.palette_.cream};background:rgba(255,245,233,0.10);"
            f"border:1px solid {self.palette_.gold};border-radius:15px;padding:6px 16px;}}"
            f"QPushButton:hover{{background:rgba(255,245,233,0.25);}}")
        b.clicked.connect(slot)
        return b

    def _build_ui(self):
        pal = self.palette_
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.page_scroll = QScrollArea()
        self.page_scroll.setWidgetResizable(True)
        self.page_scroll.setFrameShape(QScrollArea.NoFrame)
        self.page_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.page_scroll.setStyleSheet(
            "QScrollArea{background:transparent;}"
            "QScrollBar:vertical{background:rgba(255,245,233,0.12);width:12px;border-radius:6px;margin:2px;}"
            f"QScrollBar::handle:vertical{{background:{pal.gold};border-radius:6px;min-height:40px;}}"
            "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}"
            "QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:transparent;}")
        self.page_scroll.viewport().setStyleSheet("background:transparent;")
        self.page = QWidget()
        self.page.setObjectName("page")
        self.page.setStyleSheet("QWidget#page{background:transparent;}")
        root = QVBoxLayout(self.page)
        root.setContentsMargins(28, 34, 28, 16)
        root.setSpacing(6)

        self.banner = QLabel("TRYB TESTOWY — postęp nie jest zapisywany")
        self.banner.setAlignment(Qt.AlignCenter)
        self.banner.setFont(self._font(12, bold=True))
        self.banner.setStyleSheet(f"background:{pal.gold};color:{pal.bordo};border-radius:10px;padding:4px;")
        self.banner.setVisible(self.session.test_mode)
        root.addWidget(self.banner)

        self.bar_w = QWidget()
        bar = QHBoxLayout(self.bar_w)
        bar.setContentsMargins(0, 0, 0, 0)
        self.date_label = QLabel()
        self.date_label.setFont(self._font(13, italic=True))
        self.date_label.setStyleSheet(f"color:{pal.light_rose};background:transparent;")
        bar.addWidget(self.date_label)
        bar.addStretch(1)
        self.anim_btn = self._pill("Animacje: wł.", self.toggle_animations)
        self.music_btn = self._pill("Muzyka: wył.", self.toggle_music)
        self.full_btn = self._pill("Pełny ekran", self.window_ref.toggle_fullscreen)
        for b in (self.anim_btn, self.music_btn, self.full_btn):
            bar.addWidget(b)
        root.addWidget(self.bar_w)

        self.title = QLabel()
        self.title.setAlignment(Qt.AlignCenter)
        self.title.setWordWrap(True)
        tf = self._font(42, bold=True)
        tf.setLetterSpacing(QFont.AbsoluteSpacing, 1.4)
        self.title.setFont(tf)
        self.title.setStyleSheet(f"color:{pal.cream};background:transparent;")
        glow = QGraphicsDropShadowEffect(self.title)
        glow.setBlurRadius(34)
        glow.setOffset(0, 0)
        glow.setColor(QColor(pal.gold).darker(110))
        self.title.setGraphicsEffect(glow)
        root.addWidget(self.title)

        self.headline = QLabel()
        self.headline.setAlignment(Qt.AlignCenter)
        self.headline.setWordWrap(True)
        self.headline.setFont(self._font(22, italic=True))
        self.headline.setStyleSheet(f"color:{pal.gold};background:transparent;")
        root.addWidget(self.headline)

        self.divider = OrnamentDivider(pal)
        root.addWidget(self.divider)

        # tekst powitalny: zawsze pokazany w całości (cała strona się przewija, nic nie jest ucinane)
        self.welcome = QLabel()
        self.welcome.setAlignment(Qt.AlignCenter)
        self.welcome.setWordWrap(True)
        self.welcome.setContentsMargins(60, 2, 60, 2)
        self.welcome.setStyleSheet(f"color:{pal.light_rose};background:transparent;")
        root.addWidget(self.welcome)

        self.counter = ProgressHearts(pal)
        root.addWidget(self.counter)

        self.grid_host = QWidget()
        self.grid_host.setObjectName("grid")
        self.grid_host.setStyleSheet("QWidget#grid{background:transparent;}")
        self.grid = QGridLayout(self.grid_host)
        self.grid.setSpacing(6)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setAlignment(Qt.AlignCenter)
        root.addWidget(self.grid_host, alignment=Qt.AlignHCenter)
        root.addStretch(1)
        self.admin_btn = QPushButton("Panel administratora")
        self.admin_btn.setCursor(Qt.PointingHandCursor)
        self.admin_btn.setStyleSheet(f"QPushButton{{color:rgba(244,221,226,0.45);background:transparent;border:none;"
                                     f"font:12px Georgia;padding:4px;}}QPushButton:hover{{color:{pal.cream};}}")
        self.admin_btn.clicked.connect(self.window_ref.open_admin)
        root.addWidget(self.admin_btn, alignment=Qt.AlignLeft)
        self.page_scroll.setWidget(self.page)
        outer.addWidget(self.page_scroll)

    # ---------- odświeżanie ----------
    def refresh(self):
        s = self.session.store.settings
        self.title.setText(s["app_name"])
        self.headline.setText(s["headline"])
        text = s["welcome_text"]
        self.welcome.setFont(self._font(15 if len(text) < 300 else 14 if len(text) < 700 else 13))
        self.welcome.setText(text)
        self.date_label.setText(format_date_pl(self.session.today()))
        self.anim_btn.setText("Animacje: wł." if s.get("animations", True) else "Animacje: wył.")
        self.music_btn.setText("Muzyka: wł." if s.get("music_enabled") else "Muzyka: wył.")
        days = self.session.store.visible_days()
        for t in self.tiles.values():
            t.hide()
        for d in days:
            tile = self.tiles.get(d["id"])
            if tile is None:
                tile = DayTile(d["id"], self.palette_)
                tile.clicked.connect(self.on_tile_clicked)
                self.tiles[d["id"]] = tile
            state = self.session.state(d)
            today = self.session.today()
            is_today = (today.month == 12 and today.year == self.session.year and d["id"] == today.day)
            tile.set_info(state, self._caption(d, state), self._tooltip(d, state), today=is_today)
            tile.show()
        if self.session.test_mode:
            when = f" — udawana data: {format_date_pl(self.session.test_date)}" if self.session.test_date else ""
            self.banner.setText(f"TRYB TESTOWY{when} — postęp nie jest zapisywany")
        self.banner.setVisible(self.session.test_mode)
        self.counter.set_progress(self.session.opened_count(), len(days))
        self._relayout(force=True)

    def _caption(self, d, state):
        return {
            DayState.CLOSED: f"od {short_date(self.session.open_date(d))}",
            DayState.DATE_LOCKED: f"od {short_date(self.session.open_date(d))}",
            DayState.AVAILABLE: "Otwórz",
            DayState.NEEDS_GAME: "Zagraj",
            DayState.COMPLETED: "Otwarte",
        }[state]

    def _tooltip(self, d, state):
        if state == DayState.NEEDS_GAME:
            return f"Najpierw ukończ grę: {GAMES.get(d.get('game'), '')}"
        if state in (DayState.CLOSED, DayState.DATE_LOCKED):
            return f"Ten dzień otworzy się {format_date_pl(self.session.open_date(d))}"
        return d.get("title", "")

    # ---------- układ ----------
    def _best_layout(self, n, w, h):
        """Wybiera liczbę kolumn dającą największe okienka (kolejność = preferencje przy remisie)."""
        best_cols, best_size = 4, -1.0
        for cols in (4, 6, 3, 8, 2):
            rows = math.ceil(n / cols)
            size = min((w - (cols - 1) * 6) / cols, (h - (rows - 1) * 6) / rows)
            size = max(size, MIN_TILE)
            if size > best_size + 0.5:
                best_cols, best_size = cols, size
        return best_cols, best_size

    def _header_height(self, width):
        lay = self.page.layout()
        m = lay.contentsMargins()
        total = m.top() + m.bottom()
        parts = [self.bar_w.sizeHint().height(),
                 self.title.heightForWidth(width),
                 self.headline.heightForWidth(width),
                 self.divider.height(),
                 self.welcome.heightForWidth(width),
                 self.counter.height(),
                 self.admin_btn.sizeHint().height()]
        if not self.banner.isHidden():
            parts.append(self.banner.sizeHint().height())
        return total + sum(parts) + lay.spacing() * (len(parts) + 1)

    def _relayout(self, force=False):
        visible = [t for t in self.tiles.values() if not t.isHidden()]
        if not visible:
            return
        # rozmiar liczony z okna (obszar przewijania wypełnia je w całości); 14 px zapasu na pasek przewijania
        w = max(self.width() - 56 - 14, 200)
        h = max(self.height() - self._header_height(w), MIN_TILE)
        cols, size = self._best_layout(len(visible), w, h)
        size = int(min(size, 170))
        if cols == self._cols and not force and visible[0].width() == size:
            return
        self._cols = cols
        while self.grid.count():
            self.grid.takeAt(0)
        order = {d["id"]: i for i, d in enumerate(self.session.store.visible_days())}
        for t in sorted(visible, key=lambda t: order.get(t.day_id, 0)):
            t.setFixedSize(size, size)
            i = order.get(t.day_id, 0)
            self.grid.addWidget(t, i // cols, i % cols)

    def showEvent(self, e):
        super().showEvent(e)
        QTimer.singleShot(0, lambda: self._relayout(force=True))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.ambient.setGeometry(self.rect())
        self.ambient.raise_()
        self._relayout()

    def _background_pixmap(self):
        if not hasattr(self, "_bg_cache"):
            rel = self.session.store.settings.get("background")
            pm = QPixmap(str(self.session.media.absolute(rel))) if rel and self.session.media.exists(rel) else None
            self._bg_cache = pm if pm and not pm.isNull() else None
        return self._bg_cache

    def paintEvent(self, e):
        p = QPainter(self)
        bg = self._background_pixmap()
        if bg:
            scaled = bg.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            p.drawPixmap((self.width() - scaled.width()) // 2, (self.height() - scaled.height()) // 2, scaled)
            p.fillRect(self.rect(), QColor(60, 12, 30, 150))
            return
        paint_soft_background(p, self.rect(), self.palette_, dark=True)

    # ---------- akcje ----------
    def toggle_animations(self):
        s = self.session.store.settings
        s["animations"] = not s.get("animations", True)
        self.session.store.save_settings()
        self.ambient.set_animations(s["animations"])
        if s["animations"]:
            self._anim_timer.start()
        else:
            self._anim_timer.stop()
        self.refresh()

    def toggle_music(self):
        st = self.session.store
        music = self.window_ref.music
        if not music.can_play():
            QMessageBox.information(self, "Muzyka",
                                    "Nie wybrano jeszcze pliku muzycznego.\n"
                                    "Dodasz go w panelu administratora (Wygląd i teksty → Muzyka).")
            return
        st.settings["music_enabled"] = not st.settings.get("music_enabled")
        st.save_settings()
        music.apply_settings()
        self.refresh()

    def on_tile_clicked(self, day_id):
        day = self.session.store.get_day(day_id)
        state = self.session.state(day)
        if state in (DayState.CLOSED, DayState.DATE_LOCKED):
            QMessageBox.information(
                self, f"Dzień {day_id}",
                f"Cierpliwości, kochanie ❤️\nTo okienko otworzy się "
                f"{format_date_pl(self.session.open_date(day))}.")
        elif state == DayState.NEEDS_GAME:
            self._play_game(day)
        else:
            self._open_reward(day)
            self.refresh()

    def _open_reward(self, day):
        from app.screens.reward_dialog import RewardDialog
        from app.services.rewards import day_display_blocks
        blocks = day_display_blocks(self.session.store, self.session, day)
        RewardDialog(self.session, blocks, self.palette_, day["title"], f"Dzień {day['id']}",
                     mark_day=day["id"], parent=self, description=day.get("description", "")).exec()

    def _play_game(self, day):
        from PySide6.QtWidgets import QDialog
        from app.games.common import GameDialog
        gid = day["game"]
        dlg = GameDialog(self.session, gid, self.session.store.games[gid], self.palette_, day["id"], self)
        accepted = dlg.exec() == QDialog.Accepted and dlg.finished_ok
        if accepted:
            self.session.mark_game_done(day["id"])
            self._open_reward(day)
        self.refresh()
