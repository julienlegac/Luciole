# SPDX-License-Identifier: GPL-3.0-only
"""Session-only Konami code easter egg; no global keyboard hooks or settings."""
from collections import deque
from pathlib import Path
from random import choice
import time

KONAMI = ("up", "up", "down", "down", "left", "right", "left", "right", "b", "a")


class MoogleMode:
    def __init__(self, path=None, player=None):
        self.enabled = False
        self.keys = deque(maxlen=len(KONAMI))
        self.held = set()
        self.path = Path(path) if path is not None else Path(__file__).with_name("moogle.wav")
        self.last_sound = None
        self.last_click_at = None
        if player is None:
            try:
                import winsound as player
            except ImportError:
                player = None
        self.player = player

    def reset_keys(self):
        self.keys.clear()
        self.held.clear()

    def feed_press(self, key, keycode):
        # Native Tk repeats KeyPress while a key is held. A distinct second
        # press (required for the first two pairs) has a KeyRelease in between.
        if keycode is not None:
            if keycode in self.held:
                return False
            self.held.add(keycode)
        return self.feed(key)

    def release(self, keycode):
        self.held.discard(keycode)

    def feed(self, key):
        key = key.lower()
        aliases = {"kp_up": "up", "kp_down": "down", "kp_left": "left", "kp_right": "right",
                   "kp_8": "up", "kp_2": "down", "kp_4": "left", "kp_6": "right"}
        self.keys.append(aliases.get(key, key))
        if tuple(self.keys) != KONAMI:
            return False
        self.reset_keys()
        self.enabled = not self.enabled
        self.last_sound = None
        self.last_click_at = None
        if self.enabled:
            self.click()
        elif self.player is not None:
            try:
                self.player.PlaySound(None, 0)
            except (OSError, RuntimeError):
                pass
        return True

    def click(self):
        if not self.enabled:
            return
        self.last_click_at = time.monotonic()
        if self.player is None:
            return
        candidates = [self.path, *(self.path.with_name(f"{self.path.stem}-{n}{self.path.suffix}")
                                  for n in range(2, 6))]
        available = [p for p in candidates if p.is_file()]
        if not available:
            return
        # Avoid immediate repeats when several clips are available.
        pool = [p for p in available if p != self.last_sound] or available
        sound = choice(pool)
        try:
            self.player.PlaySound(str(sound), self.player.SND_FILENAME |
                                  self.player.SND_ASYNC | self.player.SND_NODEFAULT)
            self.last_sound = sound
        except (OSError, RuntimeError):
            pass
