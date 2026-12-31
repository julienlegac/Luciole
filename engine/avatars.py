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

# Original atlas poses are retained; short, job-specific motion and effects
# are rendered in the same tiny avatar area without additional bitmap assets.
ATTACK_STYLES={
    "PLD":("slash","#e9d8a8"),"GLA":("slash","#e9d8a8"),
    "WAR":("heavy","#ff9b60"),"MRD":("heavy","#ff9b60"),
    "DRK":("heavy","#b69aff"),"GNB":("gunblade","#7cd9ff"),
    "MNK":("punch","#ffd28b"),"PGL":("punch","#ffd28b"),
    "DRG":("thrust","#aebcff"),"LNC":("thrust","#aebcff"),
    "NIN":("dual","#8bdcf1"),"ROG":("dual","#8bdcf1"),
    "SAM":("slash","#ffd6cf"),"RPR":("scythe","#b3e8b3"),"VPR":("dual","#a9e3b4"),
    "BRD":("arrow","#ace3a2"),"ARC":("arrow","#ace3a2"),
    "MCH":("shot","#ffd39a"),"DNC":("ring","#ffaecb"),
    "BLM":("magic","#cf9cff"),"THM":("magic","#cf9cff"),
    "SMN":("magic","#9fdfa4"),"ACN":("magic","#9fdfa4"),
    "RDM":("thrust","#f49aa0"),"PCT":("paint","#c6afff"),"BLU":("magic","#8aafff"),
    "WHM":("magic","#f5eacb"),"CNJ":("magic","#f5eacb"),
    "SCH":("magic","#9fdfa4"),"AST":("ring","#e7c77d"),"SGE":("shot","#9ee8ef"),
}
ANIMATION_LENGTH={"attack":.50,"heal":.72,"hit":.34,"heavy":.56,"revive":.95,"ko":2.0}
FX_LENGTH={"shield":.95,"guard":.95,"boost":.85,"received_heal":.72}
# Status IDs verified against the pinned public XIVAPI data catalog, Status.csv.
# Only positive, known combat buffs; do not infer actual mitigation or absorption.
SHIELD_STATUSES=frozenset((168,297,488,727,1178,1218,1308,1331,1362,1404,1457,1917,1918,1921,1993,2040,2168,2169,2607,2609,2612,2613,2680,2697,2702,2865,2866,2869,3026,3031,3097,3098,3109,3110,3365,3892,3903,3988))
GUARD_STATUSES=frozenset((71,74,77,82,89,299,409,735,746,747,810,811,830,849,1174,1179,1191,1232,1302,1304,1339,1826,1832,1834,1836,1840,1856,1858,1873,1934,1944,1951,1978,2008,2020,2061,2062,2618,2619,2637,2638,2674,2675,2678,2679,2682,2683,2684,2707,2708,2711,2717,3003,3224,3829,3832,3835,3838,3890,3896,4168,4295))
BOOST_STATUSES=frozenset((76,102,125,141,157,167,317,786,829,831,832,1177,1181,1185,1238,1239,1297,1303,1338,1368,1369,1821,1822,1825,1831,1864,1872,1878,1892,2599,2606,2610,2611,2622,2677,2687,2703,2710,2720,2964,3001,3685,3887,3888,3889,3898,3984))
def status_fx(effect):
    return "shield" if effect in SHIELD_STATUSES else "guard" if effect in GUARD_STATUSES else "boost" if effect in BOOST_STATUSES else None

def combat_motion(job,mode,elapsed,now):
    style,color=ATTACK_STYLES.get(job,("slash","#f5e1b5"))
    e=max(0,elapsed)
    if mode=="ko":return "ko",0,0,style,color
    if mode=="attack":
        phase=e/ANIMATION_LENGTH["attack"]
        if phase<.18:return "idle",-2,0,style,color
        if phase<.67:
            dx,dy={"heavy":(2,-3),"thrust":(6,-1),"slash":(4,-1),"punch":(4,-2),"dual":(3,-2),
                   "scythe":(3,-3),"arrow":(0,0),"shot":(-2,0),"ring":(0,-2),"magic":(0,-2),"paint":(1,-2)}[style]
            return "attack",dx,dy,style,color
        return "attack" if phase<.83 else "idle",1,0,style,color
    if mode in ("hit","heavy"):
        return ("hit" if e<.25 else "idle", -3 if e<.16 else 0,1 if e<.25 else 0,style,color)
    if mode in ("heal","revive"):
        return ("heal" if e<.55 else "idle",0,-2 if e<.38 else 0,style,color)
    return ("breathe" if int(now*2)%2 else "idle",0,-1 if int(now*2)%2 else 0,style,color)

def combat_pose(mode,elapsed,now):
    return combat_motion("PLD",mode,elapsed,now)[0]

def combat_fx(canvas,job,mode,elapsed,now,center_x,center_y,size,effects):
    """Decorative, clipped-to-avatar effects, independent of body animation."""
    cx,cy=center_x,center_y
    scale=size/60
    def point(x,y):return round(cx+x*scale),round(cy+y*scale)
    def line(points,color,width=1):
        coords=[v for x,y in points for v in point(x,y)]
        canvas.create_line(*coords,fill=color,width=max(1,round(width*scale)),tags=("avatar",))
    def dot(x,y,color,r=1):
        x1,y1=point(x-r,y-r);x2,y2=point(x+r,y+r)
        canvas.create_rectangle(x1,y1,x2,y2,fill=color,outline="",tags=("avatar",))
    def ring(x,y,r,color,width=1):
        x1,y1=point(x-r,y-r);x2,y2=point(x+r,y+r)
        canvas.create_oval(x1,y1,x2,y2,outline=color,width=max(1,round(width*scale)),tags=("avatar",))
    def cross(x,y,color):
        line(((x-3,y),(x+3,y)),color,2);line(((x,y-3),(x,y+3)),color,2)
    if mode=="ko":
        line(((-8,-20),(-3,-15),(2,-20)), "#b8a9c5")
        line(((7,-20),(12,-15),(17,-20)), "#b8a9c5")
        return
    if mode=="attack" and .07<=elapsed<.42:
        style,color=ATTACK_STYLES.get(job,("slash","#f5e1b5"))
        p=min(1,(elapsed-.07)/.30);x=int(5+20*p)
        if style in ("slash","heavy","scythe"):
            sweep=int(8*p)
            line(((4,-24),(20,-23+sweep),(27,-10+sweep),(19,5+sweep)),color,3 if style=="heavy" else 2)
            line(((10,-19),(23,-11+sweep),(19,2+sweep)),"#fff1c8")
            if style=="scythe":line(((8,15),(24,13),(27,1)),color,2)
        elif style in ("thrust","arrow","shot"):
            y=-7 if style!="shot" else -11
            line(((x-12,y),(x+2,y)),color,2);line(((x-3,y-3),(x+2,y),(x-3,y+3)),color)
            if style=="shot":cross(15,y,"#fff2c0")
        elif style in ("punch","dual"):
            for i,y in enumerate((-11,5)):
                k=max(3,x-i*5);line(((k-8,y+5),(k+1,y-4)),color,2);cross(k,y,color)
        elif style in ("ring","magic","paint"):
            r=int(5+7*p);ring(13,-6,r,color,2)
            for x1,y1 in ((20,-22),(24,7),(4,-19),(4,7)):dot(x1,y1,color,2 if style=="paint" else 1)
            if style=="paint":dot(25,-3,"#f3a5bd",2);dot(17,12,"#91e6d4",2)
    if mode in ("hit","heavy") and elapsed<.31:
        for x,y in ((-19,-12),(21,-15),(18,9)):cross(x,y,"#f87180")
    if mode in ("heal","revive"):
        for i,(x,y) in enumerate(((-20,12),(21,7),(-10,-13),(11,-16))):
            cross(x,y-int(min(elapsed,.5)*14)+i%2,"#a5ffd1")
        if mode=="revive":ring(0,3,int(9+15*min(1,elapsed)), "#c9ffe2",2)
    # Independent status pulses survive intervening attacks.
    if "received_heal" in effects:
        e=now-effects["received_heal"];cross(-20,10-int(14*e),"#a5ffd1");cross(20,5-int(12*e),"#73ddae")
    if "shield" in effects:
        line(((-21,-13),(0,-23),(21,-13),(19,12),(0,23),(-19,12),(-21,-13)),"#86ddff",2)
        dot(0,-23,"#d4f7ff",2)
    if "guard" in effects:
        for sign in (-1,1):
            line(((sign*18,-17),(sign*26,-5),(sign*23,12)), "#78b4ff",2)
        line(((-15,19),(0,23),(15,19)),"#a7c7ff",2)
    if "boost" in effects:
        for i,x in enumerate((-23,23)):
            y=-8-int((now-effects["boost"])*9)
            line(((x-4,y),(x,y-5),(x+4,y)),"#edcb79",2);dot(x,y+6,"#fff1c8")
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
