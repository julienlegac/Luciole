# SPDX-License-Identifier: GPL-3.0-only
"""Optional local animated Konami mascot, rendered with native Tk PNG support."""
from bisect import bisect_right
from itertools import accumulate
from pathlib import Path
from random import choice, uniform
import json

TAG = "konami_moogle"
DIALOGUE_TAG = "konami_moogle_dialogue"
KUPO_LINES = ("Kupo !", "Kupo kupo !", "Kuuupo !", "Kupo ?", "Ku... po ?", "Kupo~", "Kupo ?!")


def mascot_variant(width, height, elapsed):
    size = 48 if width < 500 or height < 400 else 72 if width < 1000 or height < 650 else 96
    pose = "squash" if 0 <= elapsed < .085 else "spring" if .085 <= elapsed < .17 else "normal"
    return size, pose


class MoogleDialogue:
    """Occasional silent chatter, entirely scoped to the current session."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.next_at = None
        self.until = 0
        self.line = None
        self.previous = None

    def update(self, now):
        if self.next_at is None:
            self.next_at = now + uniform(5, 9)
        if self.line and now >= self.until:
            self.line = None
        if not self.line and now >= self.next_at:
            self.line = choice([line for line in KUPO_LINES if line != self.previous])
            self.previous = self.line
            self.until = now + 2.8
            self.next_at = self.until + uniform(12, 24)
        return self.line


class MoogleMascot:
    def __init__(self, path=None, image_factory=None):
        self.path = Path(path) if path is not None else Path(__file__).with_name("moogle_sprite")
        self.image_factory = image_factory
        self.frames = {}
        self.boundaries = None
        self.started = None
        self.current = None
        self.failed = False
        self.dialogue = MoogleDialogue()
        self.dialogue_key = None

    def stop(self, canvas):
        canvas.delete(DIALOGUE_TAG)
        canvas.delete(TAG)
        self.dialogue.reset()
        self.dialogue_key = None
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
            self.render_dialogue(canvas, width, x, y, size, pose, now)
        except Exception as exc:
            # Missing or damaged optional local media must not affect Luciole.
            from tkinter import TclError
            if not isinstance(exc, (OSError, ValueError, TclError)):
                raise
            self.failed = True
            self.stop(canvas)

    def render_dialogue(self, canvas, width, x, y, size, pose, now):
        line = self.dialogue.update(now)
        if not line:
            if self.dialogue_key is not None:
                canvas.delete(DIALOGUE_TAG)
                self.dialogue_key = None
            return
        scale_y = {"normal": 1, "squash": .76, "spring": 1.10}[pose]
        head_x = x - size * .33
        head_y = y - round(size * scale_y)
        cx = min(width-60, max(60, head_x))
        cy = head_y-10
        key = (line, cx, cy, head_x)
        if key == self.dialogue_key and canvas.find_withtag(DIALOGUE_TAG):
            canvas.tag_raise(DIALOGUE_TAG)
            return
        canvas.delete(DIALOGUE_TAG)
        label = canvas.create_text(cx, cy-3, text=line, anchor="s",
                                   font=("Segoe UI", 9 if size==48 else 10, "bold"),
                                   fill="#f3e5c7", tags=(DIALOGUE_TAG,))
        left, top, right, bottom = canvas.bbox(label)
        bg = canvas.create_rectangle(left-7,top-4,right+7,bottom+3,
                                     fill="#242019",outline="#d9bc85",tags=(DIALOGUE_TAG,))
        tip_x = min(right+3,max(left-3,head_x))
        pointer = canvas.create_polygon(tip_x-4,bottom+3,tip_x+4,bottom+3,
                                        head_x,head_y-5,fill="#242019",
                                        outline="#d9bc85",tags=(DIALOGUE_TAG,))
        canvas.tag_lower(bg,label)
        canvas.tag_lower(pointer,label)
        self.dialogue_key = key
