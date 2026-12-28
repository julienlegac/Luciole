"""Original Luciole sprite atlases, loaded lazily using Tk only."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import collections
import json
import zipfile
import tkinter as tk

ROOT = Path(__file__).with_name("avatars")
try:
    MANIFEST = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
except (OSError, ValueError):
    MANIFEST = {"jobs": [], "frames": [], "columns": 6, "sizes": []}
INDEX = {key: i for i, key in enumerate(MANIFEST["jobs"])}
FRAMES = MANIFEST["frames"]

def sprite(canvas, job, gender, size, pose):
    key = (job + "_" + gender, size, pose)
    if key[0] not in INDEX or pose not in FRAMES or size not in MANIFEST["sizes"]:
        return None
    if not hasattr(canvas, "_luciole_sprites"):
        canvas._luciole_sprites = collections.OrderedDict()
    images = canvas._luciole_sprites
    if key in images:
        images.move_to_end(key)
        return images[key]
    try:
        # Decode only a single small PNG; Tk blocks while decoding large atlases.
        with zipfile.ZipFile(ROOT / "sprites.pak") as archive:
            data = archive.read(f"{size}/{key[0]}/{pose}.png")
        im = tk.PhotoImage(master=canvas,data=data,format="png")
    except (OSError, KeyError, zipfile.BadZipFile, tk.TclError):
        return None
    images[key] = im
    if len(images)>128: images.popitem(last=False)
    return im

def combat_pose(mode, elapsed, now):
    if mode == "ko": return "ko"
    if mode == "attack": return "attack" if elapsed < .23 else "idle"
    if mode in ("hit","heavy"): return "hit" if elapsed < .24 else "idle"
    if mode in ("heal","revive"): return "heal" if int(elapsed*8)%2 == 0 else "idle"
    return "breathe" if int(now*2)%2 else "idle"

def farm_pose(elapsed, now):
    if 0 <= elapsed < .9:
        return "work" if int(elapsed*10)%2 == 0 else "heal"
    return "breathe" if int(now*2)%2 else "idle"

def waiting_sprite(canvas, phase):
    phase=int(phase)%4
    if not hasattr(canvas,"_luciole_wait_frames"):canvas._luciole_wait_frames={}
    cache=canvas._luciole_wait_frames
    if phase not in cache:
        try:cache[phase]=tk.PhotoImage(master=canvas,file=str(ROOT/f"wait-{phase}.png"))
        except (OSError,tk.TclError):return None
    return cache[phase]
