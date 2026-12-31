# SPDX-License-Identifier: GPL-3.0-only
"""Optional local animated Konami mascot, rendered with native Tk PNG support."""
from bisect import bisect_right
from itertools import accumulate
from pathlib import Path
import json

TAG = "konami_moogle"


def mascot_variant(width, height, elapsed):
    size = 48 if width < 500 or height < 400 else 72 if width < 1000 or height < 650 else 96
    pose = "squash" if 0 <= elapsed < .085 else "spring" if .085 <= elapsed < .17 else "normal"
    return size, pose


class MoogleMascot:
    def __init__(self, path=None, image_factory=None):
        self.path = Path(path) if path is not None else Path(__file__).with_name("moogle_sprite")
        self.image_factory = image_factory
        self.frames = {}
        self.boundaries = None
        self.started = None
        self.current = None
        self.failed = False

    def stop(self, canvas):
        canvas.delete(TAG)
        self.started = None
        self.current = None

    def render(self, canvas, width, height, now, last_click=None):
        if self.failed:
            return
        if self.boundaries is None:
            try:
                durations = json.loads((self.path / "frames.json").read_text(encoding="utf-8"))["durations"]
                if not durations or len(durations) > 200 or any(type(d) is not int or d < 10 or d > 10000 for d in durations):
                    raise ValueError("Invalid animation durations")
                self.boundaries = list(accumulate(durations))
            except (OSError, ValueError, KeyError, TypeError):
                self.failed = True
                return
        if self.started is None:
            self.started = now
        index = bisect_right(self.boundaries, max(0, (now-self.started)*1000) % self.boundaries[-1])
        size, pose = mascot_variant(width, height, now-last_click if last_click is not None else -1)
        key = (size, pose, index)
        try:
            if key not in self.frames:
                factory = self.image_factory
                if factory is None:
                    from tkinter import PhotoImage
                    factory = PhotoImage
                self.frames[key] = factory(master=canvas, file=str(self.path / f"{size}-{pose}-{index:02}.png"))
            image = self.frames[key]
            x,y = width-15,height-(41 if height>=350 else 37)
            if canvas.find_withtag(TAG):
                if self.current != key:
                    canvas.itemconfigure(TAG, image=image)
                canvas.coords(TAG, x, y)
            else:
                canvas.create_image(x, y, image=image, anchor="se", tags=(TAG,))
            self.current = key
            canvas.tag_raise(TAG)
        except Exception as exc:
            # Missing or damaged optional local media must not affect Luciole.
            from tkinter import TclError
            if not isinstance(exc, (OSError, ValueError, TclError)):
                raise
            self.failed = True
            self.stop(canvas)
