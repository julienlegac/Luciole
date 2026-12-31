# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Ozzlo
"""Luciole gathering ledger. Uses live receipts and reconciles own native logs only when the game is closed.
No process memory, game commands, ACT, private message parsing or upload.
Public market requests contain only a selected world and item ID.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import collections, json, re, struct, time, threading, queue, urllib.request, urllib.parse, math, hashlib, os, gzip

JOBS_FR={"menuisier":8,"forgeron":9,"armurier":10,"orf\u00e8vre":11,"tanneur":12,"couturier":13,"alchimiste":14,"cuisinier":15,"mineur":16,"botaniste":17,"p\u00eacheur":18,"p\u00eacheuse":18,"mineuse":16,"menuisi\u00e8re":8,"forgeronne":9,"armuri\u00e8re":10,"couturi\u00e8re":13,"cuisini\u00e8re":15}
JOBS_EN={"carpenter":8,"blacksmith":9,"armorer":10,"goldsmith":11,"leatherworker":12,"weaver":13,"alchemist":14,"culinarian":15,"miner":16,"botanist":17,"fisher":18}
JOB_CODES={8:"CRP",9:"BSM",10:"ARM",11:"GSM",12:"LTW",13:"WVR",14:"ALC",15:"CUL",16:"MIN",17:"BTN",18:"FSH"}
# Static public item acquisition catalogue; recipe outputs and gathering points.
# No live player class is used to infer which jobs can obtain an item.
def load_item_jobs():
    try:
        with gzip.open(Path(__file__).with_name("item_jobs.json.gz"),"rt",encoding="utf-8") as f:
            data=json.load(f)["jobs"]
        return {int(i):tuple(sorted({int(j) for j in v if int(j) in JOB_CODES})) for i,v in data.items()}
    except (OSError,ValueError,TypeError,KeyError):return {}
ITEM_JOBS=load_item_jobs()
def possible_jobs(item):
    return tuple(JOB_CODES[j] for j in ITEM_JOBS.get(int(item),()))

# A non-gathering job change clears the gathering attribution, not the ledger.
COMBAT_JOB=-1
def read_int(data,pos):
    marker=data[pos];pos+=1
    if 1<=marker<0xd0:return marker-1,pos
    if marker<0xef or marker==0xff:raise ValueError("packed number")
    flags=(marker+1)&15;value=0
    for bit in (3,2,1,0):
        if flags&(1<<bit):value|=data[pos]<<(8*bit);pos+=1
    return value,pos

def visible_text(raw):
    return "".join(c for c in raw.decode("utf-8","replace") if (c.isprintable() or c in "\t ") and not 0xe000<=ord(c)<=0xf8ff)

def parse_sestring(data):
    all_text=[];item_text=[];item_ids=[];in_item=False;before="";i=0
    while i<len(data):
        if data[i]!=2:
            end=data.find(b"\x02",i)
            if end<0:end=len(data)
            text=visible_text(data[i:end])
            all_text.append(text)
            if in_item:item_text.append(text)
            i=end;continue
        if i+3>len(data):raise ValueError("truncated payload")
        kind=data[i+1];n,start=read_int(data,i+2);end=start+n
        if end>=len(data) or data[end]!=3:raise ValueError("invalid payload")
        body=data[start:end]
        if kind==0x27 and body:
            if body[0]==3:
                item,_=read_int(body,1);item_ids.append(item)
                if len(item_ids)==1:before="".join(all_text);in_item=True
            elif body[0]==0xcf:in_item=False
        i=end+1
    return "".join(all_text),before,"".join(item_text).strip(),item_ids

@dataclass(frozen=True)
class Gather:
    item:int
    quality:str
    name:str
    quantity:int

def parse_gather(msg):
    if not msg.startswith(b"\x1f\x1f"):return None
    try:txt,before,name,ids=parse_sestring(msg[2:])
    except (ValueError,IndexError):return None
    if len(ids)!=1 or not name:return None
    lead=before.strip().casefold()
    m=re.match(r"^(?:vous (?:obtenez|r\u00e9coltez|p\u00eachez|fabriquez)|you (?:obtain|gather|catch|synthesize))\s+([\d\s,\u202f\u00a0]+|un(?:e)?|du|de la|de l['\u2019]|a(?:n)?)\s*$",lead)
    if not m:
        # Some singular fishing receipts omit the article or place it inside the link.
        if lead not in ("vous obtenez","vous p\u00eachez","vous fabriquez","you obtain","you catch","you synthesize"):return None
        qty=1
    else:
        digits=re.sub(r"\D","",m.group(1))
        qty=int(digits) if digits else 1
    if not 0<qty<=999999:return None
    raw=ids[0]
    if 1<=raw<500000:item,quality=raw,"NQ"
    elif 1000000<=raw<1500000:item,quality=raw-1000000,"HQ"
    elif 500000<=raw<1000000:item,quality=raw-500000,"COL"
    else:return None
    if item<=0:return None
    return Gather(item,quality,name.rstrip("."),qty)

def parse_job(msg):
    if not msg.startswith(b"\x1f\x1f"):return None
    try:text,_,_,_=parse_sestring(msg[2:])
    except (ValueError,IndexError):return None
    text=text.strip().rstrip(".").casefold()
    for prefix,names in (("vous \u00eates maintenant ",JOBS_FR),("you change to ",JOBS_EN),("you are now ",JOBS_EN)):
        if text.startswith(prefix):
            job=text[len(prefix):].strip()
            return names.get(job,COMBAT_JOB) if job else None
    return None

def native_logs_idle():
    """Only permit native log reads after confirming no FFXIV client/launcher.

    Even a read with share-read/write/delete can block an exclusive game save.
    Process enumeration uses executable names only; any uncertainty is busy.
    """
    import ctypes
    from ctypes import wintypes
    if not hasattr(ctypes,"WinDLL"):return False
    try:
        k=ctypes.WinDLL("kernel32",use_last_error=True)
        class ProcessEntry(ctypes.Structure):
            _fields_=[
                ("dwSize",wintypes.DWORD),("cntUsage",wintypes.DWORD),
                ("th32ProcessID",wintypes.DWORD),("th32DefaultHeapID",ctypes.c_size_t),
                ("th32ModuleID",wintypes.DWORD),("cntThreads",wintypes.DWORD),
                ("th32ParentProcessID",wintypes.DWORD),("pcPriClassBase",wintypes.LONG),
                ("dwFlags",wintypes.DWORD),("szExeFile",wintypes.WCHAR*260),
            ]
        k.CreateToolhelp32Snapshot.argtypes=[wintypes.DWORD,wintypes.DWORD]
        k.CreateToolhelp32Snapshot.restype=wintypes.HANDLE
        k.Process32FirstW.argtypes=[wintypes.HANDLE,ctypes.POINTER(ProcessEntry)]
        k.Process32FirstW.restype=wintypes.BOOL
        k.Process32NextW.argtypes=k.Process32FirstW.argtypes
        k.Process32NextW.restype=wintypes.BOOL
        k.CloseHandle.argtypes=[wintypes.HANDLE]
        k.CloseHandle.restype=wintypes.BOOL
        snapshot=k.CreateToolhelp32Snapshot(2,0)
        if snapshot in (None,ctypes.c_void_p(-1).value):return False
        try:
            e=ProcessEntry();e.dwSize=ctypes.sizeof(e)
            if not k.Process32FirstW(snapshot,ctypes.byref(e)):return False
            while True:
                name=e.szExeFile.casefold()
                if name in ("ffxiv.exe","ffxiv_dx11.exe","ffxivboot.exe","ffxivboot64.exe",
                            "ffxivlauncher.exe","ffxivlauncher64.exe","ffxivupdater.exe","ffxivupdater64.exe"):
                    return False
                if not k.Process32NextW(snapshot,ctypes.byref(e)):
                    return ctypes.get_last_error()==18  # ERROR_NO_MORE_FILES
        finally:k.CloseHandle(snapshot)
    except (OSError,ValueError,TypeError):return False

def read_native_log(path):
    """Bounded, promptly closed read; allow normal rename/write sharing too."""
    limit=3000000
    if os.name!="nt":
        with path.open("rb") as f:return f.read(limit+1)
    import ctypes,msvcrt
    from ctypes import wintypes
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    k.CreateFileW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,
                            wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
    k.CreateFileW.restype=wintypes.HANDLE
    k.CloseHandle.argtypes=[wintypes.HANDLE]
    k.CloseHandle.restype=wintypes.BOOL
    handle=k.CreateFileW(str(path),0x80000000,7,None,3,0x80,None)
    if handle in (None,ctypes.c_void_p(-1).value):raise ctypes.WinError(ctypes.get_last_error())
    try:fd=msvcrt.open_osfhandle(handle,os.O_RDONLY|os.O_BINARY)
    except (OSError,ValueError):
        k.CloseHandle(handle);raise
    with os.fdopen(fd,"rb") as f:return f.read(limit+1)

def records(path):
    raw=read_native_log(path)
    if not 8<=len(raw)<=3000000:return
    first,last=struct.unpack_from("<II",raw);count=last-first
    table_end=8+count*4
    if not 0<count<=10000 or table_end>len(raw):return
    offsets=struct.unpack_from(f"<{count}I",raw,8);prev=0
    for i,end in enumerate(offsets):
        if end<prev or table_end+end>len(raw):return
        rec=raw[table_end+prev:table_end+end];prev=end
        if len(rec)<10:continue
        ts,kind,unknown=struct.unpack_from("<IHH",rec)
        # Only the local player's gathering or class-change system channels.
        if kind not in (0x0843,0x0043,0x0842,0x0042,0x0839):continue
        event=parse_job(rec[8:]) if kind==0x0839 else parse_gather(rec[8:])
        if event is not None:yield first+i,ts,event

@dataclass
class Row:
    item:int
    quality:str
    job:int
    name:str
    quantity:int=0

class GatheringLedger:
    def __init__(self,root=None,enabled=True,cutoff=None):
        self.root=root or Path.home()/"Documents"/"My Games"/"FINAL FANTASY XIV - A Realm Reborn"
        self.enabled=enabled;self.cutoff=int(time.time()) if cutoff is None else cutoff
        self.rows={};self.seen=set();self.signatures={};self.job_by_char={};self.last_job=(0,0);self.last_receipt=0;self.last_write=0;self.last_direct=0;self.direct_receipts={};self.next_scan=0;self.scanned=False
        self.storage=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"Luciole.farm.session.json" if enabled and cutoff is None else None
        self.dirty=False
        if self.storage:
            self.restore()
            self.consume_seed()
    def consume_seed(self):
        seed=self.storage.with_name("Luciole.farm.seed.json")
        if not seed.is_file():return
        try:
            # Import only the user-confirmed bounded test if no native totals exist yet.
            if not self.rows:
                for t,event,job,item,quantity,name in json.loads(seed.read_text(encoding="utf-8")):
                    self.direct(t,event,job,item,quantity,name)
                self.save()
            seed.unlink()
        except (OSError,ValueError,TypeError):pass
    def restore(self):
        try:
            data=json.loads(self.storage.read_text(encoding="utf-8"))
            self.cutoff=int(data["cutoff"])
            if not 0<self.cutoff<=time.time()+60:raise ValueError("cutoff")
            self.seen=set(x for x in data.get("seen",[]) if isinstance(x,str) and len(x)==64)
            for x in data.get("rows",[]):
                row=Row(int(x["item"]),str(x["quality"]),int(x["job"]),str(x["name"]),int(x["quantity"]))
                if row.item>0 and row.quantity>0:self.rows[(row.item,row.quality,row.job)]=row
            self.last_receipt=int(data.get("last_receipt",0))
            self.last_direct=int(data.get("last_direct",0))
            self.direct_receipts={k:v for k,v in data.get("direct_receipts",{}).items() if isinstance(v,list) and len(v)==6}
            self.job_by_char={k:tuple(v) for k,v in data.get("job_by_char",{}).items() if len(v)==2}
            self.last_job=tuple(data.get("last_job",(0,0)))
        except (OSError,ValueError,TypeError,KeyError):
            self.cutoff=int(time.time());self.rows={};self.seen=set();self.direct_receipts={};self.last_direct=0;self.job_by_char={};self.last_job=(0,0)
    def save(self):
        if not self.storage or not self.dirty:return
        try:
            data=dict(cutoff=self.cutoff,rows=[vars(row) for row in self.rows.values()],seen=list(self.seen),last_receipt=self.last_receipt,last_direct=self.last_direct,direct_receipts=self.direct_receipts,job_by_char=self.job_by_char,last_job=self.last_job)
            tmp=self.storage.with_suffix(".tmp")
            tmp.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
            os.replace(tmp,self.storage);self.dirty=False
        except OSError:pass
    def add(self,event,job):
        key=(event.item,event.quality,job)
        row=self.rows.get(key)
        if row is None:row=self.rows[key]=Row(event.item,event.quality,job,event.name,0)
        row.quantity+=event.quantity
        # The newest local display name is still the exact linked resource.
        if not event.name.startswith("Item #") or row.name.startswith("Item #"):row.name=event.name
        self.dirty=True
    def resource_rows(self):
        # Aggregate display only: retain per-receipt attribution for native deduplication.
        grouped={}
        for row in self.rows.values():
            key=(row.item,row.quality)
            if key not in grouped:grouped[key]=Row(row.item,row.quality,0,row.name,0)
            combined=grouped[key]
            combined.quantity+=row.quantity
            if combined.name.startswith("Item #") and not row.name.startswith("Item #"):combined.name=row.name
        return list(grouped.values())
    def direct(self,t,event,job,raw_item,quantity,name=None):
        if t<self.cutoff*1000 or (job!=0 and job not in JOB_CODES) or not 1<=quantity<=9999:return False
        if 1<=raw_item<500000:item,quality=raw_item,"NQ"
        elif 1000000<=raw_item<1500000:item,quality=raw_item-1000000,"HQ"
        elif 500000<=raw_item<1000000:item,quality=raw_item-500000,"COL"
        else:return False
        key=hashlib.sha256(repr(("direct",t,event,job,item,quality,quantity)).encode()).hexdigest()
        if key in self.direct_receipts:return False
        old=self.rows.get((item,quality,job))
        self.direct_receipts[key]=[int(t),item,quality,quantity,job,False]
        self.add(Gather(item,quality,name or (old.name if old else f"Item #{item}"),quantity),job)
        self.last_direct=max(self.last_direct,int(t));self.last_receipt=max(self.last_receipt,int(t)//1000)
        return True
    def native_receipt(self,event,ts,job):
        # Match the durable native gathering line to a previously counted direct receipt.
        # Each direct receipt can be reconciled only once, even across a restart.
        matches=[(abs(v[0]-ts*1000),k,v) for k,v in self.direct_receipts.items() if not v[5] and v[1]==event.item and v[2]==event.quality and v[3]==event.quantity and abs(v[0]-ts*1000)<=4000]
        if matches:
            _,key,v=min(matches,key=lambda a:a[0]);v[5]=True
            row=self.rows.get((event.item,event.quality,v[4]))
            # A later native receipt can prove the previously unknown job.
            if row and v[4]==0 and job in JOB_CODES:
                row.quantity-=event.quantity
                if row.quantity<=0:self.rows.pop((event.item,event.quality,0),None)
                self.add(event,job);v[4]=job
            elif row and row.name.startswith("Item #"):row.name=event.name
            self.dirty=True
            return
        self.add(event,job)
    def reset(self):
        self.rows.clear();self.seen.clear();self.direct_receipts.clear();self.cutoff=math.ceil(time.time());self.last_receipt=0;self.last_direct=0;self.dirty=True;self.save()
    def poll(self):
        if not self.enabled or time.monotonic()<self.next_scan:return
        self.next_scan=time.monotonic()+2
        # Direct network receipts stay available during play. Reconcile native logs
        # only outside the game, never compete with its active save handles.
        if not native_logs_idle():return
        events=[];interrupted=False
        for folder in self.root.glob("FFXIV_CHR*/log"):
            if interrupted:break
            try:
                files=[]
                for p in folder.glob("*.log"):
                    try:st=p.stat();files.append((st.st_mtime,p,st.st_mtime_ns,st.st_size));self.last_write=max(self.last_write,st.st_mtime)
                    except OSError:continue
                files.sort(reverse=True)
                for i,(mtime,p,stamp,size) in enumerate(files):
                    if mtime<self.cutoff-2 and (self.scanned or i>=2):continue
                    sig=(stamp,size)
                    if self.signatures.get(p)==sig:continue
                    # Re-check before each actually changed file in case FFXIV is launching.
                    if not native_logs_idle():interrupted=True;break
                    try:
                        for index,ts,event in records(p):
                            events.append((ts,str(p),index,folder.parent.name,event))
                        self.signatures[p]=sig
                    except (OSError,ValueError,struct.error):continue
            except OSError:continue
        if not interrupted:self.scanned=True
        for ts,path,index,char,event in sorted(events,key=lambda e:(e[0],e[1],e[2])):
            if isinstance(event,int):
                old=self.job_by_char.get(char,(0,0))
                if ts>=old[0] and old!=(ts,event):self.job_by_char[char]=(ts,event);self.dirty=True
                if ts>=self.last_job[0]:self.last_job=(ts,event)
                continue
            if ts<self.cutoff:continue
            key=hashlib.sha256(repr((char,path,index,ts,event.item,event.quality,event.quantity)).encode()).hexdigest()
            if key in self.seen:continue
            self.seen.add(key)
            jt,job=self.job_by_char.get(char,(0,0))
            job=job if jt<=ts and job in JOB_CODES else 0
            self.native_receipt(event,ts,job)
            self.last_receipt=max(self.last_receipt,ts)
        self.save()

@dataclass(frozen=True)
class Price:
    mean:float|None
    ask:int|None
    sample:int
    units:int
    sale_time:int
    upload_time:int
    sales:tuple=()  # (timestamp, gil per unit, quantity), oldest to newest

def estimate(data,hq=False,now=None):
    now=time.time() if now is None else now
    sales=[]
    for row in data.get("recentHistory",[]):
        try:
            p,q,t=int(row["pricePerUnit"]),int(row["quantity"]),int(row["timestamp"])
            if bool(row.get("hq",False))==hq and p>0 and q>0 and now-7*86400<=t<=now+120:sales.append((t,p,q))
        except (ValueError,TypeError,KeyError):continue
    sales.sort(key=lambda x:x[0],reverse=True)
    # Use the latest valid sales regardless of stack size.
    chosen=sales[:50]
    units=sum(q for _,_,q in chosen)
    mean=sum(p*q for _,p,q in chosen)/units if units else None
    asks=[]
    for row in data.get("listings",[]):
        try:
            if bool(row.get("hq",False))==hq and int(row["pricePerUnit"])>0:asks.append(int(row["pricePerUnit"]))
        except (ValueError,TypeError,KeyError):continue
    return Price(mean,min(asks,default=None),len(chosen),units,max((t for t,_,_ in chosen),default=0),int(data.get("lastUploadTime",0) or 0),tuple(reversed(chosen)))


def sale_plot(sales,x1,y1,x2,y2):
    """Scale actual elapsed time and per-unit price; never multiply by quantity."""
    if not sales or x2<=x1 or y2<=y1:return [],None
    t0,t1=sales[0][0],sales[-1][0]
    low=min(p for _,p,_ in sales);high=max(p for _,p,_ in sales)
    pad=max(1,(high-low)*.08,high*.015)
    ymin=max(0,low-pad);ymax=high+pad
    points=[(x1+(x2-x1)*(t-t0)/(t1-t0) if t1>t0 else (x1+x2)/2,
             y2-(y2-y1)*(p-ymin)/(ymax-ymin),t,p,q) for t,p,q in sales]
    return points,(ymin,ymax)


def api_get(path):
    url="https://universalis.app/api/v2/"+path
    req=urllib.request.Request(url,headers={"User-Agent":"Luciole/0.1 (gathering ledger)","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=12) as res:
        raw=res.read(1000001)
    if len(raw)>1000000:raise ValueError("response too large")
    return json.loads(raw)

DEMAND_DAYS=14
DEMAND_UNITS=50
DEMAND_SALES=5
DEMAND_MIN_DAYS=10

@dataclass(frozen=True)
class Demand:
    units24:int
    sales24:int
    median_units:float
    strong_days:int
    total_units:int
    total_sales:int
    partial:bool
    stale:bool
    @property
    def high(self):return self.strong_days>=DEMAND_MIN_DAYS and not self.stale

def observed_demand(entries,now,partial=False,last_upload=0):
    units=[0]*DEMAND_DAYS;sales=[0]*DEMAND_DAYS
    for e in entries:
        try:
            age=now-int(e["timestamp"]);q=int(e["quantity"])
            if not 0<=age<DEMAND_DAYS*86400 or q<=0:continue
            day=int(age//86400);units[day]+=q;sales[day]+=1
        except (ValueError,TypeError,KeyError):continue
    ordered=sorted(units);median=(ordered[6]+ordered[7])/2
    strong=sum(q>=DEMAND_UNITS and n>=DEMAND_SALES for q,n in zip(units,sales))
    stale=bool(last_upload and now-last_upload/1000>2*86400)
    return Demand(units[0],sales[0],median,strong,sum(units),sum(sales),bool(partial),stale)

def history_demand(world,item,now=None):
    # Query the public history endpoint using only world and item. Retain numeric
    # aggregates, never buyer names. Bound request size and continuation count.
    now=int(time.time() if now is None else now);start=now-DEMAND_DAYS*86400;until=now
    entries=[];last_upload=0;partial=False;limit=3000
    for _ in range(3):
        params=urllib.parse.urlencode(dict(entriesToReturn=limit,entriesWithin=max(1,until-start),entriesUntil=until))
        data=api_get(f"history/{urllib.parse.quote(world,safe='')}/{int(item)}?"+params)
        batch=data.get("entries")
        if not isinstance(batch,list):raise ValueError("Missing sale history")
        last_upload=max(last_upload,int(data.get("lastUploadTime",0) or 0))
        times=[]
        for row in batch:
            try:t=int(row["timestamp"]);q=int(row["quantity"])
            except (ValueError,TypeError,KeyError):continue
            if start<t<=until and q>0:entries.append(dict(timestamp=t,quantity=q));times.append(t)
        partial=len(batch)>=limit and bool(times) and min(times)>start
        if not partial:break
        next_until=min(times)-1
        if next_until>=until:break
        until=next_until
    if not entries and not last_upload:return None
    return observed_demand(entries,now,partial,last_upload)


def recent_velocity(data):
    result={}
    for r in data.get("results",[]):
        try:
            item=int(r["itemId"])
            result[item]=sum(float(r.get(q,{}).get("dailySaleVelocity",{}).get("world",{}).get("quantity",0) or 0) for q in ("nq","hq"))
        except (ValueError,TypeError,KeyError):continue
    return result

class Market:
    def __init__(self,enabled=True):
        self.enabled=enabled;self.worlds={};self.centers={};self.cache={};self.pending=set();self.tasks=queue.Queue(maxsize=180);self.results=queue.Queue();self.worker=None;self.catalog_requested=False;self.catalog_error=False;self.names={};self.name_attempts={};self.demand_cache={};self.demand_pending=set();self.demand_tasks=queue.Queue(maxsize=16);self.demand_results=queue.Queue();self.demand_worker=None;self.screen_cache={};self.screen_pending=set();self.screen_results=queue.Queue()
    def _enqueue(self,task):
        if not self.enabled or task in self.pending:return
        try:self.tasks.put_nowait(task)
        except queue.Full:return
        self.pending.add(task)
        if self.worker is None or not self.worker.is_alive():
            self.worker=threading.Thread(target=self._worker,daemon=True);self.worker.start()
    def catalog(self):
        if not self.catalog_requested:
            self.catalog_requested=True;self._enqueue(("catalog",))
    def request(self,world,item,quality):
        if not world or quality=="COL":return None
        key=(str(world),int(item),quality)
        cached=self.cache.get(key)
        if cached and time.time()-cached[0]< (300 if cached[1] else 60):return cached[1]
        self._enqueue(("quote",)+key)
        return cached[1] if cached else None
    def demand(self,world,item):
        if not world:return None
        key=(str(world),int(item));cached=self.demand_cache.get(key)
        if cached and time.time()-cached[0]<(3600 if cached[1] else 300):return cached[1]
        if self.enabled and key not in self.demand_pending:
            try:self.demand_tasks.put_nowait(key)
            except queue.Full:return cached[1] if cached else None
            self.demand_pending.add(key)
            if self.demand_worker is None or not self.demand_worker.is_alive():
                self.demand_worker=threading.Thread(target=self._demand_worker,daemon=True);self.demand_worker.start()
        return cached[1] if cached else None
    def _demand_worker(self):
        while True:
            try:key=self.demand_tasks.get(timeout=2)
            except queue.Empty:return
            if len(key)==3 and key[0]=="screen":
                _,world,items=key;result={}
                try:result=recent_velocity(api_get(f"aggregated/{urllib.parse.quote(world,safe='')}/"+",".join(map(str,items))))
                except (OSError,ValueError,TypeError,KeyError):pass
                self.screen_results.put((world,items,result))
            else:
                result=None
                try:result=history_demand(*key)
                except (OSError,ValueError,TypeError,KeyError):pass
                self.demand_results.put((key,result))
            time.sleep(.15)
    def scan_demand(self,world,items):
        """Progressively verify the requested selection. A cheap four-day
        aggregate only prioritizes requests; only 14-day histories qualify.
        No further requests are queued after the caller leaves the filter."""
        items=list(dict.fromkeys(int(i) for i in items));now=time.time()
        if not world:return set(),0,len(items),0
        high=set();checked=failed=0;unknown=[]
        for item in items:
            key=world,item;cached=self.demand_cache.get(key)
            if cached and now-cached[0]<(3600 if cached[1] else 300):
                if cached[1]:
                    checked+=1
                    if cached[1].high:high.add(item)
                else:failed+=1
            elif key not in self.demand_pending:unknown.append(item)
        if self.enabled and unknown:
            unscreened=[i for i in unknown if (world,i) not in self.screen_pending and ((world,i) not in self.screen_cache or now-self.screen_cache[world,i][0]>=3600)]
            if len(unknown)>20 and unscreened and not self.screen_pending and self.demand_tasks.qsize()<10:
                batch=tuple(unscreened[:100])
                try:
                    self.demand_tasks.put_nowait(("screen",world,batch));self.screen_pending.update((world,i) for i in batch)
                    if self.demand_worker is None or not self.demand_worker.is_alive():self.demand_worker=threading.Thread(target=self._demand_worker,daemon=True);self.demand_worker.start()
                except queue.Full:pass
            screened=[i for i in unknown if (world,i) in self.screen_cache and now-self.screen_cache[world,i][0]<3600]
            # Small selections are quick enough to verify directly. For large
            # selections wait for batches, then verify high recent velocity first.
            candidates=unknown if len(unknown)<=20 else screened
            candidates=sorted(candidates,key=lambda i:-(self.screen_cache.get((world,i),(0,0))[1] or 0))
            for i in candidates[:max(0,min(5,12-self.demand_tasks.qsize()))]:self.demand(world,i)
        return high,checked,len(items),failed
    def _poll_demand(self):
        while True:
            try:world,items,result=self.screen_results.get_nowait()
            except queue.Empty:break
            for i in items:
                self.screen_pending.discard((world,i));self.screen_cache[world,i]=(time.time(),result.get(i))
        while True:
            try:key,result=self.demand_results.get_nowait()
            except queue.Empty:return
            self.demand_pending.discard(key);self.demand_cache[key]=(time.time(),result)
    def status(self,world,item,quality):
        if quality=="COL":return "non-marchand"
        if not world:return "monde?"
        key=(str(world),int(item),quality)
        if ("quote",)+key in self.pending:return "..."
        return "-" if key in self.cache else "..."
    def item_name(self,item,lang):
        lang=lang if lang in ("fr","en","de","ja") else "en"
        key=(int(item),lang)
        if key in self.names:return self.names[key]
        if time.time()-self.name_attempts.get(key,0)>60:
            self.name_attempts[key]=time.time();self._enqueue(("name",)+key)
        return None
    def _worker(self):
        while True:
            try:task=self.tasks.get(timeout=2)
            except queue.Empty:return
            result=None
            try:
                if task[0]=="catalog":
                    ws=api_get("worlds");dcs=api_get("data-centers")
                    result=({str(x["name"]):int(x["id"]) for x in ws},{str(x["name"]):[int(w) for w in x["worlds"]] for x in dcs})
                elif task[0]=="name":
                    _,item,lang=task
                    url=f"https://v2.xivapi.com/api/sheet/Item/{item}?fields=Name&language={lang}"
                    req=urllib.request.Request(url,headers={"User-Agent":"Luciole/0.1","Accept":"application/json"})
                    with urllib.request.urlopen(req,timeout=10) as res:result=json.loads(res.read(65536)).get("fields",{}).get("Name")
                    if not isinstance(result,str) or not result.strip() or len(result)>150:result=None
                else:
                    _,world,item,quality=task
                    params={"listings":20,"entries":99,"entriesWithin":604800,"hq":"true" if quality=="HQ" else "false","fields":"listings.pricePerUnit,listings.hq,recentHistory.pricePerUnit,recentHistory.quantity,recentHistory.timestamp,recentHistory.hq,lastUploadTime"}
                    data=api_get(f"{urllib.parse.quote(world,safe='')}/{item}?"+urllib.parse.urlencode(params))
                    result=estimate(data,quality=="HQ")
            except (OSError,ValueError,KeyError,TypeError):pass
            self.results.put((task,result))
    def poll(self):
        self._poll_demand()
        while True:
            try:task,result=self.results.get_nowait()
            except queue.Empty:return
            self.pending.discard(task)
            if task[0]=="catalog":
                if result:self.worlds,self.centers=result;self.catalog_error=False
                else:self.catalog_error=True
            elif task[0]=="name":
                if result:self.names[task[1:]]=result
            else:self.cache[task[1:]]=(time.time(),result)
    def other_worlds(self,world):
        wid=self.worlds.get(world)
        if wid is None:return [world] if world else []
        ids=next((v for v in self.centers.values() if wid in v),[wid])
        return sorted([n for n,i in self.worlds.items() if i in ids])[:16]
