# SPDX-License-Identifier: GPL-3.0-only
"""Bounded, asynchronous cache of public XIVAPI item and job pictograms.
Game artwork is fetched at runtime, never bundled with Luciole.
"""
from __future__ import annotations
import collections, json, os, queue, re, struct, threading, time
from pathlib import Path
import urllib.parse, urllib.request

XIVAPI="https://v2.xivapi.com/api"
VERSION="a6763f1ad063eb10"
JOB_SOURCE="https://raw.githubusercontent.com/xivapi/classjob-icons/766cb47831435a83f04d904146bd3472501564c5/icons/"
JOB_NAMES=dict(zip("GLA PGL MRD LNC ARC CNJ THM CRP BSM ARM GSM LTW WVR ALC CUL MIN BTN FSH PLD MNK WAR DRG BRD WHM BLM ACN SMN SCH ROG NIN MCH DRK AST SAM RDM BLU GNB DNC RPR SGE VPR PCT".split(),"gladiator pugilist marauder lancer archer conjurer thaumaturge carpenter blacksmith armorer goldsmith leatherworker weaver alchemist culinarian miner botanist fisher paladin monk warrior dragoon bard whitemage blackmage arcanist summoner scholar rogue ninja machinist darkknight astrologian samurai redmage bluemage gunbreaker dancer reaper sage viper pictomancer".split()))
MAX_BYTES=512*1024

def valid_png(data):
    if not isinstance(data,bytes) or len(data)<24 or len(data)>MAX_BYTES or data[:8]!=b"\x89PNG\r\n\x1a\n" or data[12:16]!=b"IHDR":return False
    w,h=struct.unpack(">II",data[16:24]);return 0<w<=512 and 0<h<=512

def icon_key(kind,value):
    if kind=="item" and type(value) is int and 0<value<1000000:return kind,str(value)
    if kind=="job" and value in JOB_NAMES:return kind,value
    return None

def download(url,limit):
    req=urllib.request.Request(url,headers={"User-Agent":"Luciole-icons/1.1","Accept":"*/*"})
    with urllib.request.urlopen(req,timeout=8) as response:
        data=response.read(limit+1)
    if len(data)>limit:raise ValueError("Icon response too large")
    return data

def fetch_icon(key):
    kind,value=key
    if kind=="job":url=JOB_SOURCE+JOB_NAMES[value]+".png"
    else:
        params=urllib.parse.urlencode({"fields":"Icon","version":VERSION})
        data=json.loads(download(f"{XIVAPI}/sheet/Item/{int(value)}?{params}",65536))
        path=data.get("fields",{}).get("Icon",{}).get("path","")
        if not re.fullmatch(r"ui/icon/\d{6}/\d{6}\.tex",path):raise ValueError("Invalid XIVAPI icon path")
        url=f"{XIVAPI}/asset?"+urllib.parse.urlencode({"path":path,"format":"png","version":VERSION})
    result=download(url,MAX_BYTES)
    if not valid_png(result):raise ValueError("Invalid icon PNG")
    return result

class IconCache:
    def __init__(self,enabled=True,root=None):
        self.enabled=enabled; self.root=Path(root) if root is not None else Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"Luciole.icons"
        self.data=collections.OrderedDict();self.pending=set();self.failed={};self.tasks=queue.Queue(maxsize=64);self.results=queue.Queue(maxsize=64);self.worker=None
    def file(self,key):return self.root/(key[0]+"-"+key[1]+".png")
    def remember(self,key,data):
        self.data[key]=data;self.data.move_to_end(key)
        while len(self.data)>256:self.data.popitem(last=False)
    def get(self,kind,value):
        key=icon_key(kind,value)
        if key is None:return None
        if key in self.data:self.data.move_to_end(key);return self.data[key]
        if not self.enabled:return None
        if key in self.pending or time.monotonic()<self.failed.get(key,0):return None
        try:
            path=self.file(key)
            if path.is_file() and not path.is_symlink() and path.stat().st_size<=MAX_BYTES:
                data=path.read_bytes()
                if valid_png(data):self.remember(key,data);return data
        except OSError:pass
        try:self.tasks.put_nowait(key)
        except queue.Full:return None
        self.pending.add(key)
        if self.worker is None or not self.worker.is_alive():
            self.worker=threading.Thread(target=self._worker,daemon=True);self.worker.start()
        return None
    def _worker(self):
        while self.enabled:
            try:key=self.tasks.get(timeout=2)
            except queue.Empty:return
            try:data=fetch_icon(key)
            except (OSError,ValueError,TypeError,KeyError):data=None
            if not self.enabled:return
            try:self.results.put((key,data),timeout=2)
            except queue.Full:return
    def poll(self):
        changed=False
        while True:
            try:key,data=self.results.get_nowait()
            except queue.Empty:return changed
            self.pending.discard(key)
            if data is None:self.failed[key]=time.monotonic()+300;continue
            self.remember(key,data);changed=True
            if self.enabled:
                try:
                    self.root.mkdir(parents=True,exist_ok=True)
                    if not self.root.is_symlink():self.file(key).write_bytes(data)
                except OSError:pass
    def files(self):
        if self.root.is_symlink() or not self.root.is_dir():return []
        return [p for p in self.root.glob("*.png") if re.fullmatch(r"(?:item-\d+|job-[A-Z]{3})\.png",p.name) and not p.is_symlink()]
