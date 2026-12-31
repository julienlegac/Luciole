# SPDX-License-Identifier: GPL-3.0-only
"""Session-only Konami code easter egg; no global keyboard hooks or settings."""
from collections import deque
from pathlib import Path

KONAMI = ("up", "up", "down", "down", "left", "right", "left", "right", "b", "a")


class MoogleMode:
    def __init__(self, path=None, player=None):
        self.enabled = False
        self.keys = deque(maxlen=len(KONAMI))
        self.path = Path(path) if path is not None else Path(__file__).with_name("moogle.wav")
        if player is None:
            try:
                import winsound as player
            except ImportError:
                player = None
        self.player = player

    def reset_keys(self):
        self.keys.clear()

    def feed(self, key):
        self.keys.append(key.lower())
        if tuple(self.keys) != KONAMI:
            return False
        self.reset_keys()
        self.enabled = not self.enabled
        if self.enabled:
            self.click()
        elif self.player is not None:
            try:
                self.player.PlaySound(None, 0)
            except (OSError, RuntimeError):
                pass
        return True

    def click(self):
        if not self.enabled or self.player is None or not self.path.is_file():
            return
        try:
            self.player.PlaySound(str(self.path), self.player.SND_FILENAME |
                                  self.player.SND_ASYNC | self.player.SND_NODEFAULT)
        except (OSError, RuntimeError):
            pass
