# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Ozzlo
"""Dotty Raid Meter | Luciole packet decoder; reads already available Deucalion messages.
Protocol reference:
https://github.com/ff14wed/deucalion (received zone IPC framing)
https://github.com/ravahn/machina/tree/master/Machina.FFXIV/Headers/Global
Packet-field semantics: https://github.com/OverlayPlugin/cactbot/blob/main/docs/LogGuide.md
Original Python implementation. No DLL, process access, live network, chat or lobby parsing.
The demonstration uses synthetic opcodes and actors, not a live game mapping.
"""
from __future__ import annotations
import argparse, collections, datetime as dt, json, math, os, struct, sys, time, threading, queue, re
from dataclasses import dataclass, asdict, field
from pathlib import Path
import gzip, functools

CAPACITIES=(1,8,16,24,32)
MAX_FRAME=1024*1024
MAX_IMPORT=64*1024*1024
JOBS={1:"GLA",2:"PGL",3:"MRD",4:"LNC",5:"ARC",6:"CNJ",7:"THM",19:"PLD",20:"MNK",21:"WAR",22:"DRG",23:"BRD",24:"WHM",25:"BLM",26:"ACN",27:"SMN",28:"SCH",29:"ROG",30:"NIN",31:"MCH",32:"DRK",33:"AST",34:"SAM",35:"RDM",36:"BLU",37:"GNB",38:"DNC",39:"RPR",40:"SGE",41:"VPR",42:"PCT"}
DATA_KINDS={"action","status","result","result_basic","cast","hp","control","spawn_player","spawn_npc","zone","gather_receipt","local_class","player_setup","local_status","local_gauge","zone_init","player_stats"}
JOBS.update({8:"CRP",9:"BSM",10:"ARM",11:"GSM",12:"LTW",13:"WVR",14:"ALC",15:"CUL",16:"MIN",17:"BTN",18:"FSH"})
TEST_PROFILE={0xA001:("action",1),0xA008:("action",8),0xA010:("action",16),0xA018:("action",24),0xA020:("action",32),0xA101:("status",0),0xA102:("result",0),0xA103:("cast",0),0xA104:("hp",0),0xA105:("control",0)}
P1=0x10000001;P2=0x10000002;P3=0x10000003;E=0x40000001
DEMO_NAMES={P1:"Tank test",P2:"Heal test",P3:"DPS test",E:"Boss test"}
DEMO_ACTIONS={100:"Frappe",101:"Soin",102:"Attaque du boss",103:"Zone"}
@functools.lru_cache(maxsize=1)
def action_catalog():
    try:
        with gzip.open(Path(__file__).with_name("actions.json.gz"),"rt",encoding="utf-8") as f:return {int(i):tuple(v) for i,v in json.load(f).items()}
    except (OSError,ValueError,TypeError):return {}
def action_job(action):
    row=action_catalog().get(action)
    return row[1] if row and row[1] in JOBS else 0
def actor_id(x):return f"{x:08X}"
def require(data,n):
    if len(data)<n:raise ValueError(f"Trame incomplète ({len(data)} / {n})")
def num16(b,o):return struct.unpack_from("<H",b,o)[0]
def num32(b,o):return struct.unpack_from("<I",b,o)[0]
def num64(b,o):return struct.unpack_from("<Q",b,o)[0]
def real32(b,o):return struct.unpack_from("<f",b,o)[0]
def valid_actor(n):return 0<n<0xE0000000

@dataclass(frozen=True)
class Packet:
    source:int;target:int;timestamp:int;opcode:int;body:bytes

class Framer:
    """Consumes arbitrary chunks of a recorded Deucalion stream. Non-zone,
    outbound, debug and unsupported messages are ignored without reading payloads."""
    def __init__(self):
        self.buf=bytearray();self.ignored=0;self.received=0
    def push(self,chunk):
        self.buf.extend(chunk)
        packets=[]
        while len(self.buf)>=9:
            n,op,channel=struct.unpack_from("<IBI",self.buf)
            if not 9<=n<=MAX_FRAME:raise ValueError("Taille de trame hors limites.")
            if len(self.buf)<n:break
            frame=bytes(self.buf[9:n]);del self.buf[:n]
            if op!=3 or channel!=1:
                self.ignored+=1;continue
            require(frame,32)
            source,target,timestamp,reserved,opcode=struct.unpack_from("<IIQHH",frame)
            if reserved!=0x14:
                self.ignored+=1;continue
            self.received+=1
            packets.append(Packet(source,target,timestamp,opcode,frame[32:]))
        return packets
    def finish(self):
        if self.buf:raise ValueError("Capture tronquée : des octets restent à lire.")

@dataclass(frozen=True)
class Effect:
    t:int;source:int;target:int;action:int;sequence:int;kind:str;amount:int
    critical:bool=False;direct:bool=False;flags:int=0;target_count:int=1
@dataclass(frozen=True)
class ActionUse:
    t:int;source:int;action:int;sequence:int
@dataclass(frozen=True)
class State:
    t:int;actor:int;hp:int;maxhp:int|None;mp:int|None;shield:int|None;job:int|None=None;sequence:int|None=None;full_status:tuple|None=None
@dataclass(frozen=True)
class Status:
    t:int;actor:int;effect:int;source:int;duration:float;parameter:int
@dataclass(frozen=True)
class Cast:
    t:int;source:int;target:int;action:int;seconds:float;interruptible:bool
@dataclass(frozen=True)
class Identity:
    t:int;actor:int;name:str;job:int;local:bool=False
@dataclass(frozen=True)
class NpcIdentity:
    t:int;actor:int;name_id:int;base_id:int=0;owner:int=0;custom_name:str=""
@dataclass(frozen=True)
class Zone:
    t:int;actor:int;territory:int;phase:str="prepare"
@dataclass(frozen=True)
class Death:
    t:int;actor:int
@dataclass(frozen=True)
class Victory:
    t:int
@dataclass(frozen=True)
class LocalClass:
    t:int
    actor:int
    job:int
    level:int|None=None
@dataclass(frozen=True)
class CraftStats:
    t:int;actor:int;craftsmanship:int;control:int;cp:int
@dataclass(frozen=True)
class DutySync:
    t:int;target:int;active:bool
@dataclass(frozen=True)
class GatherReceipt:
    t:int
    target:int
    event:int
    item:int
    quantity:int
    craft:bool=False
@dataclass(frozen=True)
class FarmTrace:
    t:int
    target:int
    message:str
    fields:tuple
@functools.lru_cache(maxsize=1)
def collectable_ids():
    try:
        with gzip.open(Path(__file__).with_name("collectable_ids.json.gz"),"rt",encoding="utf-8") as f:return frozenset(json.load(f))
    except (OSError,ValueError,TypeError):return frozenset()
COLLECT_TRACE_OPCODES={0x2f0:("collect_trace",0),0x397:("collect_trace",0)}
# Public Global 7.58h mapping, matching existing ActorControl/Spawn/Zone/Status.
# Diagnostic only: a short opt-in window, never a new collection source.
FARM_TRACE_OPCODES={
    0x23d:("farm_trace",0),0x17c:("farm_trace",0),0x152:("farm_trace",0),0x2e4:("farm_trace",0),
    0x15c:("farm_trace",0),0x3b4:("farm_trace",0),0x22e:("farm_trace",0),0x2e2:("farm_trace",0),
    0x71:("farm_trace",0),0x2c2:("farm_trace",0),0x18e:("farm_trace",0),0xc3:("farm_trace",0),
    0x235:("farm_trace",0),0x3bd:("farm_trace",0)
}

def load_profile(path):
    # Explicit, versioned external map required for imported captures.
    # No guessed opcode matching by packet size.
    obj=json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(obj,dict) or not isinstance(obj.get("version"),str) or not obj["version"].strip():
        raise ValueError("Profil sans version.")
    if not isinstance(obj.get("opcodes"),dict):raise ValueError("Profil sans opcodes.")
    result={}
    for raw,desc in obj["opcodes"].items():
        opcode=int(raw,0)
        if not 0<=opcode<=0xFFFF or opcode in result:raise ValueError("Opcode invalide ou dupliqué.")
        if not isinstance(desc,dict):raise ValueError("Structure d'opcode invalide.")
        kind=desc.get("kind");capacity=desc.get("capacity",0)
        if kind not in DATA_KINDS or (kind=="action" and capacity not in CAPACITIES):
            raise ValueError("Type ou capacité non pris en charge.")
        result[opcode]=(kind,capacity)
    if not result:raise ValueError("Profil vide.")
    return obj["version"],result

class Decoder:
    """Decode only explicitly configured combat packets. Field offsets are
    derived from the documented Global message schemas. Imported profiles
    still require validation against their actual game build before live use."""
    def __init__(self,profile):
        self.profile=dict(profile);self.unknown=collections.Counter();self.invalid=collections.Counter();self.craft_diagnostics=collections.Counter()
    def decode(self,p):
        entry=self.profile.get(p.opcode)
        if not entry:self.unknown[p.opcode]+=1;return []
        try:
            kind,capacity=entry
            if kind=="player_stats":
                # Global 7.58h PlayerStats. Only retain three crafting-related
                # uint32 fields; offsets match the public xivnet and Teamcraft
                # definitions. Reject unknown layout, non-self actor and invalid stats.
                self.craft_diagnostics["received"]+=1
                # Both public decoders agree on the prefix through perception.
                # Later game builds may extend the trailing reserved data.
                if not 120<=len(p.body)<=1024 or len(p.body)%4:
                    self.craft_diagnostics["length"]+=1;return []
                if not 0x10000000<=p.target<0x20000000 or 0x10000000<=p.source<0x20000000 and p.source!=p.target:
                    self.craft_diagnostics["actor"]+=1;return []
                cp=num32(p.body,40);craftsmanship=num32(p.body,104);control=num32(p.body,108)
                if not 1<=craftsmanship<=10000 or not 1<=control<=10000 or not 1<=cp<=2000:
                    self.craft_diagnostics["values"]+=1;return []
                self.craft_diagnostics["decoded"]+=1
                return [CraftStats(p.timestamp,p.target,craftsmanship,control,cp)]
            if kind=="local_class":
                # UpdateClassInfo, public Global 7.58h schema: local class and level.
                if len(p.body)<16 or not 0x10000000<=p.target<0x20000000:return []
                job=p.body[0];level=num16(p.body,2)
                if job not in JOBS or not 1<=level<=200:return []
                return [LocalClass(p.timestamp,p.target,job,level)]
            if kind=="local_gauge":
                # ActorGauge contains only self job gauge; discard all gauge values.
                if len(p.body)!=16 or not 0x10000000<=p.target<0x20000000:return []
                if 0x10000000<=p.source<0x20000000 and p.source!=p.target:return []
                job=p.body[0]
                return [LocalClass(p.timestamp,p.target,job)] if job in JOBS else []
            if kind=="player_setup":
                # PlayerSetup is sent to the local player; use only the actor/name.
                b=p.body
                if len(b)<0x318:return []
                actor=num32(b,16)
                if not 0x10000000<=actor<0x20000000 or p.target!=actor:return []
                name=b[0x2f8:0x318].split(b"\x00",1)[0].decode("utf-8","strict").strip()
                if not 2<=len(name)<=31 or not all(c.isprintable() for c in name):return []
                return [Identity(p.timestamp,actor,name,0,True)]
            if kind=="gather_receipt":
                # Verified own LogKind 67: 1049 singular, 1050 plural.
                # 1053/1054 are duplicate notifications, 3537 is a bonus hint.
                if len(p.body)<12:return []
                event,code,category=struct.unpack_from("<3I",p.body)
                # Public LogMessage sheet, explicit level-sync confirmations.
                # Same already-decoded server message envelope; no additional
                # opcodes, memory reads or general chat collection. Unknown or
                # mismatched layouts are not treated as an automatic result.
                if code in (618,619,9602,11374):
                    if not 0x10000000<=p.target<0x20000000:return []
                    if code in (619,9602) and category==0:return [DutySync(p.timestamp,p.target,code==9602)]
                    if code==618 and category==1 and len(p.body)>=16 and 1<=num32(p.body,12)<=200:return [DutySync(p.timestamp,p.target,True)]
                    if code==11374 and category==2 and len(p.body)>=20 and 1<=num32(p.body,12)<=200 and 1<=num32(p.body,16)<=2000:return [DutySync(p.timestamp,p.target,True)]
                    return []
                if len(p.body)<20:return []
                item,qty=struct.unpack_from("<2I",p.body,12)
                if not 1<=item<1500000:return []
                if code in (1049,1050):
                    # Both forms of the singular have been observed: one
                    # implicit argument (including collection) or explicit qty 1.
                    if code==1049 and (category,qty) in ((1,0),(2,1)):
                        return [GatherReceipt(p.timestamp,p.target,event,item,1)]
                    if code==1050 and category==2 and 2<=qty<=9999:
                        return [GatherReceipt(p.timestamp,p.target,event,item,qty)]
                    return []
                # LogKind 66: 1158/1159 confirmed synthesis, regular or quick.
                # Historical ACT receipts confirmed 1156/1157 are simultaneous duplicate notices.
                # Singular is argument count 1 and zero explicit quantity; plural includes quantity.
                if code==1158 and category==1 and qty==0:
                    return [GatherReceipt(p.timestamp,p.target,event,item,1,True)]
                if code==1159 and category==2 and 2<=qty<=9999:
                    return [GatherReceipt(p.timestamp,p.target,event,item,qty,True)]
                return []
            if kind=="collect_trace":
                # Only optional relevant slots in the four ordinary inventory bags.
                # No inventory snapshot, personal names, signature or raw payload.
                b=p.body
                if len(b)<38:return []
                seq=num32(b,0);container=num16(b,8);slot=num16(b,10);qty=num32(b,12);raw=num32(b,16)
                item=raw-500000 if 500000<=raw<1000000 else raw
                if container not in range(4) or not 1<=qty<=9999 or item not in collectable_ids():return []
                return [FarmTrace(p.timestamp,p.target,"collect_slot",(p.opcode,seq,container,slot,qty,raw,num32(b,20),b[32],num16(b,34),num16(b,36)))]
            if kind=="farm_trace":
                b=p.body;op=p.opcode
                if op==0x23d and len(b)>=28:
                    # Only numeric transaction type, container, item and quantity.
                    typ=num16(b,4);container=num32(b,12);qty=num32(b,20);item=num32(b,24)
                    return [FarmTrace(p.timestamp,p.target,"inventory",(typ,container,qty,item))]
                if op==0x17c and len(b)>=20:
                    return [FarmTrace(p.timestamp,p.target,"crystal",(num16(b,4),num32(b,8),num32(b,16)))]
                if op in (0x152,0x15c,0x3b4,0x22e) and len(b)>=12:
                    return [FarmTrace(p.timestamp,p.target,"event_"+hex(op),(num32(b,8),num16(b,12) if len(b)>=14 else 0))]
                if op==0x2e4 and len(b)>=4:return [FarmTrace(p.timestamp,p.target,"event_finish",(num32(b,0),))]
                if op in (0x2e2,0x71,0x2c2,0x18e,0xc3) and len(b)>=4:
                    # Mask large numeric arguments (possible actor IDs), no text or raw payload.
                    fields=tuple(x if x<=1500000 else -1 for x in (num32(b,off) for off in range(0,min(len(b),24)-3,4)))
                    return [FarmTrace(p.timestamp,p.target,"system_"+hex(op),fields)]
                if op==0x235 and len(b)>=4:return [FarmTrace(p.timestamp,p.target,"fish",(num32(b,0),))]
                if op==0x3bd:return [FarmTrace(p.timestamp,p.target,"gatherlog",(len(b),))]
                return []
            if kind=="action":return list(self.actions(p,capacity))
            if kind=="spawn_npc":
                # Verified against multiple distinct NPC appearances on Global
                # build 2026.11.25: BNpcName ID at payload offset 68.
                if len(p.body)!=656 or not 0x40000000<=p.source<0x50000000:return []
                base=num32(p.body,64);nid=num32(p.body,68)
                # Chocobo companion: two live summon packets confirmed base 952,
                # name id 0, owner actor at offset 84, custom name at 578.
                if base==952 and nid==0:
                    owner=num32(p.body,84)
                    if not 0x10000000<=owner<0x20000000:return []
                    raw=p.body[578:610].split(b"\x00",1)[0]
                    name=raw.decode("utf-8","replace")
                    if not name or any(ord(c)<32 for c in name):name="Chocobo"
                    return [NpcIdentity(p.timestamp,p.source,0,base,owner,name)]
                # A BattleNpc of subtype Pet (2) is a job summon. The
                # public Teamcraft NpcSpawn layout describes spawner/parent
                # fields at 84/88 and subtype at 122. Ordinary NPCs can
                # have a player parent (e.g. encounter mechanics), so only
                # use the link for pets. Conflicting player links are ambiguous.
                # https://github.com/ffxiv-teamcraft/pcap-ffxiv/blob/main/src/packet-processors/processors/npcSpawn.ts
                # https://github.com/aers/FFXIVClientStructs/blob/main/FFXIVClientStructs/FFXIV/Client/Game/Object/GameObject.cs
                possible={n for n in (num32(p.body,84),num32(p.body,88)) if 0x10000000<=n<0x20000000}
                owner=next(iter(possible)) if p.body[122]==2 and len(possible)==1 else 0
                # Even an unnamed spawn clears any previous owner for a recycled handle.
                return [NpcIdentity(p.timestamp,p.source,nid if 0<nid<100000 else 0,base,owner)]
            if kind=="spawn_player":
                # Observed and cross-checked against the client's own PlayerSpawn
                # of the pinned Global build, 2026.11.25.
                b=p.body
                if len(b)!=664 or not 0x10000000<=p.source<0x20000000:raise ValueError("Format PlayerSpawn inattendu.")
                job=b[151];raw=b[594:626]
                if b"\x00" not in raw or job not in JOBS:raise ValueError("Nom/job absent du paquet d'apparition.")
                name=raw.split(b"\x00",1)[0].decode("utf-8","strict")
                if not 2<=len(name)<=31 or not all(c.isprintable() for c in name):raise ValueError("Nom invalide.")
                return [Identity(p.timestamp,p.source,name,job,p.source==p.target)]
            if kind in ("zone","zone_init"):
                # PrepareZoning may have a server-origin source, and InitZone
                # independently confirms the actual territory on arrival.
                if kind=="zone" and len(p.body)!=16:return []
                if kind=="zone_init" and not 8<=len(p.body)<=256:return []
                zone=num16(p.body,4 if kind=="zone" else 2)
                if not 0<zone<5000:return []
                actor=p.target if 0x10000000<=p.target<0x20000000 else 0
                return [Zone(p.timestamp,actor,zone,"init" if kind=="zone_init" else "prepare")]
            if kind in ("status","local_status"):
                out=self.status(p)
                if kind=="local_status" and out and isinstance(out[0],State) and p.source==p.target and 0x10000000<=p.target<0x20000000 and out[0].job in JOBS:
                    return [LocalClass(p.timestamp,p.target,out[0].job)]+out
                return out
            if kind=="result":return self.result(p)
            if kind=="result_basic":
                require(p.body,16)
                seq,actor,hp=struct.unpack_from("<III",p.body,4)
                if not valid_actor(actor):raise ValueError("Acteur invalide.")
                return [State(p.timestamp,actor,hp,None,None,None,None,seq)]
            if kind=="cast":return self.cast(p)
            if kind=="hp":
                require(p.body,8)
                return [State(p.timestamp,p.source,num32(p.body,0),None,num16(p.body,4),None)]
            if kind=="control":
                require(p.body,20)
                cat=num16(p.body,0)
                if cat==6 and valid_actor(p.source):return [Death(p.timestamp,p.source)]
                if cat==0x6d and num32(p.body,4) in (0x40000003,0x40000002):return [Victory(p.timestamp)]
            return []
        except (ValueError,UnicodeError,struct.error,OverflowError):
            self.invalid[p.opcode]+=1;return []
    @staticmethod
    def actions(p,capacity):
        b=p.body
        # Header 36 bytes, 6 padding, 8x8-byte effects per target,
        # 6 padding, then the array of 64-bit target handles.
        target_offset=48+64*capacity
        require(b,target_offset+8*capacity)
        action=num32(b,8);sequence=num32(b,12);count=b[33]
        if count>capacity:raise ValueError("Nombre de cibles impossible.")
        for i in range(count):
            target=num64(b,target_offset+8*i)&0xFFFFFFFF
            if not valid_actor(target):continue
            for j in range(8):
                offset=42+64*i+8*j
                typ,sev,heal_sev,bonus,high,flags,low=struct.unpack_from("<6BH",b,offset)
                if typ not in (3,4,5,6):continue
                n=low+(high<<16 if flags&0x40 else 0)
                # Source-directed effects (e.g. self-heals) can be carried on
                # enemy target packets. Preserve the raw bits; this inference
                # must still be compared with genuine capture before release.
                actual=p.source if flags&0x80 else target
                yield Effect(p.timestamp,p.source,actual,action,sequence,"heal" if typ==4 else "damage",n,
                    bool((heal_sev if typ==4 else sev)&0x20),bool(sev&0x40) if typ!=4 else False,
                    int.from_bytes(b[offset:offset+4],"little"),count)
        # One packet-level action confirmation, after effects so a new fight
        # has already been opened. Include non-damaging utility actions.
        if action>0 and 0x10000000<=p.source<0x20000000:
            yield ActionUse(p.timestamp,p.source,action,sequence)
    @staticmethod
    def status(p):
        b=p.body;require(b,20+30*12)
        char=p.source;hp=num32(b,4);mx=num32(b,8)
        if not valid_actor(char) or hp>mx or not mx:raise ValueError("Etat HP invalide.")
        statuses=[];complete=True
        for offset in range(20,20+30*12,12):
            effect,parm,remain,source=struct.unpack_from("<HHfI",b,offset)
            if effect and math.isfinite(remain) and abs(remain)<86400:
                statuses.append(Status(p.timestamp,char,effect,source,remain,parm))
            elif effect:complete=False
        snapshot=tuple((s.effect,s.source,s.duration) for s in statuses) if complete else None
        return [State(p.timestamp,char,hp,mx,num16(b,12),b[16],b[0],None,snapshot),*statuses]
    @staticmethod
    def result(p):
        b=p.body;require(b,28)
        seq,actor,hp,mx=struct.unpack_from("<4I",b,4)
        if not valid_actor(actor) or hp>mx or not mx:raise ValueError("Résultat HP invalide.")
        out=[State(p.timestamp,actor,hp,mx,num16(b,20),b[24],None,seq)]
        count=b[25]
        if count>4:raise ValueError("Nombre d'effets invalide.")
        require(b,28+16*count)
        for i in range(count):
            off=28+i*16
            status=num16(b,off+2);remain=real32(b,off+8);source=num32(b,off+12)
            if status and math.isfinite(remain) and abs(remain)<86400:
                out.append(Status(p.timestamp,actor,status,source,remain,num16(b,off+4)))
        return out
    @staticmethod
    def cast(p):
        b=p.body;require(b,24)
        action=num16(b,0);seconds=real32(b,8);target=num32(b,12)
        if not math.isfinite(seconds) or not 0<=seconds<3600:raise ValueError("Incantation invalide.")
        return [Cast(p.timestamp,p.source,target,action,seconds,bool(b[18]))]

class Combat:
    """No actor names or group membership inferred from unrelated data.
    Source/target IDs, known job and direct amounts only. No fictional HPS or mitigation."""
    def __init__(self,names=None,actions=None):
        self.names=dict(names or {});self.actions=dict(actions or {});self.reference_jobs={};self.actor_jobs={};self.npc_ids={};self.npc_names=npc_names();self.zone=None;self.zone_pending=False;self.local_actor=None
        self.cached=set();self.cache_clock={};self.cache_dirty=False;self.zone_cached=False
        self.events=[];self.stats=collections.defaultdict(collections.Counter)
        self.states={};self.statuses={};self.first=None;self.last=None
        self.skills=collections.defaultdict(collections.Counter);self.unique=set()
        self.victories=0
    def add(self,event,preserve_players=False):
        if isinstance(event,(Effect,Cast)) and 0x10000000<=event.source<0x20000000:
            job=action_job(event.action)
            if job:self.reference_jobs[event.source]=job
        if isinstance(event,Effect):
            # One record per effect; two identical outcomes may legitimately
            # occur in the same cast, so do not deduplicate by amount.
            self.events.append(event)
            for actor in (event.source,event.target):
                if actor in self.cache_clock and actor not in self.cached and time.time()-self.cache_clock[actor]>10:
                    self.cache_clock[actor]=time.time();self.cache_dirty=True
            self.first=event.t if self.first is None else min(self.first,event.t)
            self.last=event.t if self.last is None else max(self.last,event.t)
            p=self.stats[event.source];q=self.stats[event.target]
            if event.kind=="damage":
                p["damage"]+=event.amount;p["hits"]+=1;p["crit"]+=event.critical;p["direct"]+=event.direct
                q["taken"]+=event.amount
            else:
                p["heal"]+=event.amount;p["heals"]+=1;p["healcrit"]+=event.critical
                q["received_heal"]+=event.amount;q["received_heals"]+=1
            self.skills[event.source][event.action,event.kind]+=event.amount
        elif isinstance(event,Zone):
            # Retain only fresh player identities from the same confirmed live duty.
            # Never retain restored cache entries, NPC handles, or HP across zoning.
            fresh={actor for actor in self.names if preserve_players and
                   0x10000000<=actor<0x20000000 and actor not in self.cached}
            names={actor:self.names[actor] for actor in fresh}
            jobs={actor:self.actor_jobs[actor] for actor in fresh if actor in self.actor_jobs}
            local=self.local_actor
            self.cached.clear();self.reference_jobs.clear();self.zone_cached=False;self.cache_dirty=True
            self.stats.clear();self.states.clear();self.statuses.clear();self.skills.clear();self.first=None;self.last=None
            self.names=names;self.actor_jobs=jobs;self.npc_ids.clear();self.cache_clock.clear()
            self.zone=event.territory;self.zone_pending=True
            self.local_actor=event.actor or (local if preserve_players else None);self.events.append(event)
        elif isinstance(event,NpcIdentity):
            self.cached.discard(event.actor);self.cache_clock[event.actor]=time.time();self.cache_dirty=True
            self.npc_ids[event.actor]=event.name_id
            # NPC ids can be recycled, so don't retain a different prior name.
            name=event.custom_name or self.npc_names.get(event.name_id)
            if name:self.names[event.actor]=name
            else:self.names.pop(event.actor,None)
            self.events.append(event)
        elif isinstance(event,Identity):
            if event.local and self.local_actor and self.local_actor!=event.actor:
                for actor in self.cached:
                    self.names.pop(actor,None);self.actor_jobs.pop(actor,None);self.npc_ids.pop(actor,None);self.cache_clock.pop(actor,None)
                self.cached.clear();self.zone_cached=False
                if not self.zone_pending:self.zone=None
            self.cached.discard(event.actor);self.cache_clock[event.actor]=time.time();self.cache_dirty=True
            self.names[event.actor]=event.name
            if event.job in JOBS:self.actor_jobs[event.actor]=event.job
            if event.local:
                self.local_actor=event.actor;self.zone_pending=False
            self.events.append(event)
        elif isinstance(event,State):
            prior=self.states.get(event.actor)
            if event.job in JOBS:self.actor_jobs[event.actor]=event.job
            self.states[event.actor]=State(event.t,event.actor,event.hp,
                event.maxhp if event.maxhp is not None else prior.maxhp if prior else None,
                event.mp if event.mp is not None else prior.mp if prior else None,event.shield if event.shield is not None else prior.shield if prior else None,
                event.job if event.job is not None else prior.job if prior else None,event.sequence)
            self.events.append(event)
        elif isinstance(event,Status):
            self.statuses[event.actor,event.effect,event.source]=event
            self.events.append(event)
        elif isinstance(event,Death):
            self.stats[event.actor]["deaths"]+=1;self.events.append(event)
        elif isinstance(event,Victory):
            self.victories+=1;self.events.append(event)
        else:self.events.append(event)
    def name(self,key):
        name=self.names.get(key,f"Monstre #{self.npc_ids[key]}" if key in self.npc_ids else actor_id(key))
        return name+" ~" if key in self.cached else name
    def skill(self,key):
        row=action_catalog().get(key)
        return self.actions.get(key) or (row[0] if row and row[0] else f"Action #{key}")
    def job(self,key):return self.actor_jobs.get(key) or self.reference_jobs.get(key) or 0
    def duration(self):return max(1,((self.last or 0)-(self.first or 0))/1000)
    def summary(self,include_states=False):
        output=[]
        keys=set(self.stats)
        # Presence, identity and routine HP/MP packets only enrich metadata.
        # Do not let them create a ranking entry: stats is keyed only by effects/KO.
        for key in keys:
            data=self.stats[key]
            state=self.states.get(key);hits=data["hits"]
            output.append(dict(actor=self.name(key),id=actor_id(key),job="" if not 0x10000000<=key<0x20000000 else JOBS[self.actor_jobs[key]] if key in self.actor_jobs else JOBS.get(self.reference_jobs.get(key),"?")+"*" if key in self.reference_jobs else "?",
                damage=data["damage"],heal=data["heal"],taken=data["taken"],received_heal=data["received_heal"],
                dps=round(data["damage"]/self.duration(),1),hps=round(data["heal"]/self.duration(),1),
                crit=round(100*data["crit"]/hits,1) if hits else None,deaths=data["deaths"],
                hp=state.hp if state else None,maxhp=state.maxhp if state else None,
                mp=state.mp if state else None,shield=state.shield if state else None))
        return sorted(output,key=lambda v:-v["damage"])

def frame(opcode,source,target,body,t=None,op=3,channel=1):
    """Fixture writer only. No sockets or connection to the game."""
    if t is None:t=round(time.time()*1000)
    payload=struct.pack("<IIQHHHHII",source,target,t,0x14,opcode,0,0,t//1000,0)+body
    return struct.pack("<IBI",len(payload)+9,op,channel)+payload
def pack_action(cap,action,seq,targets):
    target_offset=48+64*cap
    buffer=bytearray(target_offset+8*cap+(4 if cap==1 else 12))
    struct.pack_into("<II",buffer,8,action,seq)
    buffer[31]=1
    buffer[33]=len(targets)
    for i,(target,effects) in enumerate(targets):
        struct.pack_into("<Q",buffer,target_offset+i*8,target)
        for j,effect in enumerate(effects):
            buffer[42+i*64+j*8:50+i*64+j*8]=effect
    return bytes(buffer)
def effect_bytes(kind,n,crit=False,direct=False,self_target=False):
    return struct.pack("<6BH",kind,(0x20 if crit and kind!=4 else 0)|(0x40 if direct else 0),
        0x20 if crit and kind==4 else 0,0,n>>16,(0x40 if n>65535 else 0)|(0x80 if self_target else 0),n&0xFFFF)
def pack_state(job,hp,maxhp,mp,shield,status=None):
    b=bytearray(20+30*12)
    struct.pack_into("<4BIIHHB",b,0,job,90,90,90,hp,maxhp,mp,10000,shield)
    if status:struct.pack_into("<HHfI",b,20,*status)
    return bytes(b)
def demo_frames():
    t=1700000000000
    return b"".join([
        frame(0xA101,P1,P1,pack_state(32,15000,20000,9000,25,(1000,1,18.,P2)),t),
        frame(0xA101,P2,P2,pack_state(24,12000,12000,8200,0),t),
        frame(0xA101,P3,P3,pack_state(34,14000,14000,7000,0),t),
        frame(0xA103,E,P1,struct.pack("<HBBIfIHBBI",102,1,0,102,2.5,P1,0,1,0,0),t+1000),
        frame(0xA001,P1,E,pack_action(1,100,1,[(E,[effect_bytes(3,2400)])]),t+1000),
        frame(0xA001,P3,E,pack_action(1,100,2,[(E,[effect_bytes(3,71000,True,True)])]),t+2000),
        frame(0xA008,E,P1,pack_action(8,102,3,[(P1,[effect_bytes(3,4800)]),(P3,[effect_bytes(3,2200)])]),t+3500),
        frame(0xA008,P2,P1,pack_action(8,101,4,[(P1,[effect_bytes(4,5000,True)]),(P3,[effect_bytes(4,2500)])]),t+4000),
        frame(0xA101,P1,P1,pack_state(32,15200,20000,8500,10,(1000,1,14.,P2)),t+5000),
        frame(0xA001,P3,E,pack_action(1,100,5,[(E,[effect_bytes(3,6000)])]),t+6000),
        frame(0xA001,P1,E,pack_action(1,100,6,[(E,[effect_bytes(3,4000),effect_bytes(4,500,self_target=True)])]),t+7000),
        frame(0xA105,P1,P1,struct.pack("<HHIIII",0x6d,0,0x40000003,0,0,0),t+8000),
    ])

def replay(chunks,profile,names=None,actions=None):
    decoder=Decoder(profile);parser=Framer();model=Combat(names,actions)
    for chunk in chunks:
        for packet in parser.push(chunk):
            for event in decoder.decode(packet):model.add(event)
    parser.finish()
    return model,decoder,parser

def self_test():
    raw=demo_frames()
    m,d,f=replay((raw[i:i+17] for i in range(0,len(raw),17)),TEST_PROFILE,DEMO_NAMES,DEMO_ACTIONS)
    assert f.received==12 and not d.invalid
    assert m.stats[P3]["damage"]==77000 and m.stats[P3]["crit"]==1 and m.stats[P3]["direct"]==1
    assert m.stats[P1]["damage"]==6400 and m.stats[P1]["heal"]==500 and m.stats[P1]["taken"]==4800
    assert m.stats[P2]["heal"]==7500 and m.stats[P2]["healcrit"]==1
    assert m.states[P1].shield==10 and m.states[P1].hp==15200
    assert m.statuses[P1,1000,P2].duration==14 and m.victories==1
    assert any(isinstance(v,Cast) and v.seconds==2.5 for v in m.events)
    b=bytearray(28+16);struct.pack_into("<4I",b,4,77,P1,18000,20000)
    struct.pack_into("<H",b,20,8400);b[24]=12;b[25]=1
    struct.pack_into("<H",b,30,123);struct.pack_into("<fI",b,36,9.5,P2)
    mm,dd,ff=replay([frame(0xA102,P1,P1,b)],TEST_PROFILE)
    assert mm.states[P1].sequence==77 and mm.states[P1].shield==12 and mm.statuses[P1,123,P2].duration==9.5
    # Invalid or unsupported frames must not yield false combat telemetry.
    invalid=frame(0xA001,P1,E,b"abc")+frame(0xFFFF,P1,E,b"abc")+frame(0xA001,P1,E,b"private-not-decoded",channel=2)
    mm,dd,ff=replay([invalid],TEST_PROFILE)
    assert not mm.events and sum(dd.invalid.values())==1 and sum(dd.unknown.values())==1 and ff.ignored==1
    try:replay([raw[:-1]],TEST_PROFILE)
    except ValueError:pass
    else:raise AssertionError("Truncated capture accepted")
    print("PASS: framing, damage >65535, AoE, raw heals, crit/direct flags, self heal, HP/MP/shield, status, cast, victory, unknown/private/truncated frames")
    return m

@functools.lru_cache(maxsize=1)
def npc_names():
    result={3492:"Zoblyn de glace",3470:"Steinbock",3471:"Oculus"}
    try:
        table=json.loads(gzip.decompress(Path(__file__).with_name("monsters.json.gz").read_bytes()).decode("utf-8"))
        result.update({int(k):str(v) for k,v in table.items() if isinstance(v,str) and v})
    except (OSError,ValueError,TypeError):pass
    return result
BASE_ZONES={128:"Limsa Lominsa - Le Tillac",129:"Limsa Lominsa - L’Entrepont",130:"Ul’dah - Faubourg de Nald",131:"Ul’dah - Faubourg de Thal",132:"Nouvelle Gridania",133:"Vieille Gridania",134:"Noscea centrale",135:"Basse-Noscea",137:"Noscea orientale",138:"Noscea occidentale",139:"Haute-Noscea",140:"Thanalan occidental",141:"Thanalan central",144:"Gold Saucer",145:"Thanalan oriental",146:"Thanalan méridional",147:"Thanalan septentrional",148:"Forêt centrale",152:"Forêt de l’est",153:"Forêt du sud",154:"Forêt du nord",155:"Hautes terres du Coerthas central",156:"Mor Dhona"}
@functools.lru_cache(maxsize=1)
def zone_names():
    result=dict(BASE_ZONES)
    try:
        table=json.loads(gzip.decompress(Path(__file__).with_name("zones.json.gz").read_bytes()).decode("utf-8"))
        result.update({int(k):str(v) for k,v in table.items() if isinstance(v,str) and v})
    except (OSError,ValueError,TypeError):pass
    return result
def profile_path():
    return Path(__file__).resolve().with_name("profile.json")

def reference_jobs(path):
    obj=json.loads(Path(path).read_text(encoding="utf-8-sig"))
    return {int(k,16):v for k,v in obj.get("reference_jobs",{}).items() if isinstance(v,int) and v in JOBS}

def read_profile_metadata(path):
    obj=json.loads(Path(path).read_text(encoding="utf-8-sig"))
    names={int(k,16):str(v)[:80] for k,v in obj.get("names",{}).items()}
    actions={int(k,16):str(v)[:80] for k,v in obj.get("actions",{}).items()}
    return names,actions

def read_chunks(p):
    p=Path(p)
    if p.stat().st_size>MAX_IMPORT:raise ValueError("Capture limitée à 64 Mio pour ce prototype.")
    with p.open("rb") as f:
        while chunk:=f.read(16384):yield chunk

CACHE_TTL=300
def identity_cache_path():
    return Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"DottyRaidMeterLAB.identity.json"
def save_identity_cache(model,session,path=None):
    if not model.cache_dirty:return
    path=path or identity_cache_path()
    now=time.time()
    # Store only own identity, prior combat participants and numeric NPC metadata.
    # No combat results, HP, external logs or nearby players' names.
    rows=[]
    for actor,t in model.cache_clock.items():
        if now-t>CACHE_TTL or actor not in model.names:continue
        if actor!=model.local_actor and actor not in model.stats and actor not in model.npc_ids:continue
        rows.append([actor,model.names[actor] if actor==model.local_actor or actor in model.stats and actor not in model.npc_ids else "",model.actor_jobs.get(actor),model.npc_ids.get(actor),t])
    data=dict(session=session,zone=model.zone,local=model.local_actor,observed=max((r[4] for r in rows),default=0),rows=rows)
    try:
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8");os.replace(tmp,path)
        model.cache_dirty=False
    except OSError:pass
def restore_identity_cache(model,session,path=None):
    try:
        data=json.loads((path or identity_cache_path()).read_text(encoding="utf-8"))
        now=time.time()
        if data.get("session")!=session or not 0<=now-data["observed"]<=CACHE_TTL:return
        for actor,name,job,npc,t in data["rows"]:
            if not isinstance(actor,int) or not valid_actor(actor) or not 0<=now-t<=CACHE_TTL:continue
            if npc in model.npc_names: name=model.npc_names[npc];model.npc_ids[actor]=npc
            if not isinstance(name,str) or not name:continue
            model.names[actor]=name;model.cached.add(actor);model.cache_clock[actor]=t
            if job in JOBS:model.actor_jobs[actor]=job
        if data.get("local") in model.cached:
            model.local_actor=data["local"];model.zone=data.get("zone");model.zone_cached=True
    except (OSError,ValueError,TypeError,KeyError):pass

def find_live_pipe():
    names=[n for n in os.listdir(r"\\.\pipe" + chr(92)) if re.fullmatch(r"deucalion-\d+",n,re.I)]
    if not names:raise OSError("Aucun flux Deucalion déjà présent. Le LAB n'injecte rien.")
    if len(names)!=1:raise OSError("Plusieurs flux Deucalion actifs : impossible de sélectionner automatiquement.")
    return r"\\.\pipe" + chr(92)+names[0]

class LiveReader:
    def __init__(self,profile,source=None):
        self.profile=dict(profile);self.source=source or find_live_pipe
        self.decoder=Decoder(profile);self.framer=Framer()
        self.queue=queue.Queue(maxsize=4096);self.stop_event=threading.Event()
        self.state="connexion";self.error="";self.dropped=0
        self.thread=threading.Thread(target=self.worker,daemon=True)
    def start(self):self.thread.start()
    def stop(self):
        self.stop_event.set()
        if self.thread.is_alive():self.thread.join(.35)
    def feed(self,data):
        for p in self.framer.push(data):
            for event in self.decoder.decode(p):
                # If writes cannot keep pace, stop visibly rather than report
                # misleading incomplete totals.
                try:self.queue.put_nowait(event)
                except queue.Full:
                    self.dropped+=1;self.error="Trop d'événements pour le prototype.";self.stop_event.set();return
    def worker(self):
        import ctypes,msvcrt
        from ctypes import wintypes
        try:
            path=self.source()
            k=ctypes.WinDLL("kernel32",use_last_error=True);peek=k.PeekNamedPipe
            peek.argtypes=[wintypes.HANDLE,wintypes.LPVOID,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD),ctypes.POINTER(wintypes.DWORD),ctypes.POINTER(wintypes.DWORD)]
            peek.restype=wintypes.BOOL
            # Open exclusively for reading. No handshake, hook requests, or
            # sending any opcode to the game-side library.
            with open(path,"rb",buffering=0) as f:
                self.state="connecté";h=msvcrt.get_osfhandle(f.fileno())
                while not self.stop_event.is_set():
                    available=wintypes.DWORD()
                    if not peek(h,None,0,None,ctypes.byref(available),None):
                        raise ctypes.WinError(ctypes.get_last_error())
                    if not available.value:
                        self.stop_event.wait(.04);continue
                    chunk=f.read(min(available.value,65536))
                    if not chunk:break
                    self.feed(chunk)
        except (OSError,ValueError) as e:
            self.error=str(e)
        finally:self.state="arrêté"
    def drain(self):
        result=[]
        for _ in range(4096):
            try:result.append(self.queue.get_nowait())
            except queue.Empty:break
        return result
