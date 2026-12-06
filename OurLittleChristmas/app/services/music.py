"""Muzyka w tle (zapętlona). Bezpieczna: bez urządzenia audio lub przy błędzie po prostu milczy."""
import os


class MusicPlayer:
    def __init__(self, session):
        self.session = session
        self.player = None
        self.audio = None
        self.playing = False
        self._source = None

    def _ensure(self):
        if self.player is not None or os.environ.get("OLC_DISABLE_VIDEO"):
            return self.player is not None
        try:
            from PySide6.QtMultimedia import QAudioOutput, QMediaDevices, QMediaPlayer
            if not QMediaDevices.audioOutputs():
                return False
            self.player = QMediaPlayer()
            self.audio = QAudioOutput()
            self.audio.setVolume(0.5)
            self.player.setAudioOutput(self.audio)
            self.player.setLoops(QMediaPlayer.Loops.Infinite)
            return True
        except Exception:
            self.player = None
            return False

    def apply_settings(self):
        """Ustawia plik i włącza/wyłącza zgodnie z ustawieniami."""
        s = self.session.store.settings
        path = self.session.media.absolute(s.get("music_file"))
        want = bool(s.get("music_enabled") and path and path.is_file())
        if want and self._ensure():
            from PySide6.QtCore import QUrl
            if self._source != str(path):
                self.player.setSource(QUrl.fromLocalFile(str(path)))
                self._source = str(path)
            self.player.play()
            self.playing = True
        elif self.player is not None:
            self.player.pause()
            self.playing = False

    def can_play(self) -> bool:
        s = self.session.store.settings
        path = self.session.media.absolute(s.get("music_file"))
        return bool(path and path.is_file())

    def stop(self):
        if self.player is not None:
            self.player.stop()
            self.playing = False
