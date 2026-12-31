# SPDX-License-Identifier: GPL-3.0-only
'''Level-compatible suggestions, not estimates of XP/hour or unlocked content.'''
from dataclasses import dataclass
from pathlib import Path
from functools import lru_cache
import gzip,json
from .recipes import Catalog,ResourceCatalog

@lru_cache(maxsize=12)
def load(name):
    try:
        with gzip.open(Path(__file__).with_name(name+".json.gz"),"rt",encoding="utf-8") as f:return json.load(f)
    except (OSError,ValueError,TypeError):return {}

@dataclass(frozen=True)
class Suggestion:
    kind:str
    name:str
    level:int|None=None
    detail:str=""
    recipe_id:int|None=None

BASE={19:1,20:2,21:3,22:4,23:5,24:6,25:7,27:26,28:26,30:29}
TANKS={1,3,19,21,32,37}
HEALERS={6,24,28,33,40}
COMBAT={1,2,3,4,5,6,7,*range(19,43)}
JOBS=tuple(sorted(COMBAT|set(range(8,19))))

def name_of(m,lang,kind,key):
    key=str(key);names=m.get("names",{})
    return names.get(lang,{}).get(kind,{}).get(key) or names.get("en",{}).get(kind,{}).get(key) or ""

def zone_of(lang,tid):
    return load("game_names_"+lang).get("zones",{}).get(str(tid)) or load("game_names_en").get("zones",{}).get(str(tid),"")
def npc_of(lang,nid):
    return load("game_names_"+lang).get("npc",{}).get(str(nid)) or load("game_names_en").get("npc",{}).get(str(nid),"")

def level_cap(job):
    """Dawntrail cap; limited Blue Mage cap from the official job guide."""
    return 80 if job==36 else 100

def recommended(job,level,lang="en",territory=None,*,metadata=None,recipes=None,resources=None):
    if job not in JOBS or not isinstance(level,int) or not 1<=level<=100:return []
    if level>=level_cap(job):return []
    res=[]
    if job in range(8,16):
        recipes=recipes if recipes is not None else Catalog()
        res=[Suggestion("supply",""),Suggestion("craft_leves","")]
        if level>=50:res.insert(0,Suggestion("collectables",""))
        if level>=60:res.append(Suggestion("custom",""))
        rows=[r for r in recipes.by_job.get(job,[]) if max(1,level-5)<=r.level<=level]
        # Actual Rarefied deliverable naming, not every untradeable item.
        rare=[r for r in rows if recipes.name(r.result,"en").lower().startswith("rarefied ")]
        for r in sorted(rare,key=lambda r:(-r.level,sum(q for _,q in r.ingredients),r.id))[:4]:
            res.append(Suggestion("collectable_recipe",recipes.name(r.result,lang),r.level,"",r.id))
        normal=[r for r in rows if r.result not in recipes.untradeable and r not in rare]
        # Ingredients are a rough simplicity proxy, never described as cheapest.
        for r in sorted(normal,key=lambda r:(-r.level,len(r.ingredients),sum(q for _,q in r.ingredients),r.id))[:5]:
            res.append(Suggestion("recipe",recipes.name(r.result,lang),r.level,"",r.id))
        return sorted(res,key=lambda r:0 if r.kind=="collectables" else 1 if r.kind=="collectable_recipe" else 2 if r.kind=="recipe" else 3)
    if job in (16,17,18):
        resources=resources if resources is not None else ResourceCatalog()
        res=[Suggestion("supply",""),Suggestion("gather_leves","")]
        if level>=50:res.insert(0,Suggestion("gather_collectables",""))
        if level>=60:res.append(Suggestion("custom",""))
        if job==18 and level>=1:res.insert(0,Suggestion("ocean",""))
        rows=[r for r in resources.by_job.get(job,[]) if max(1,level-4)<=r.level<=level and r.result not in resources.untradeable]
        for r in sorted(rows,key=lambda r:(-r.level,r.result))[:8]:
            res.append(Suggestion("resource",resources.name(r.result,lang),r.level,"",r.id))
        return sorted(res,key=lambda r:0 if r.kind in ("gather_collectables","ocean") else 1 if r.kind=="resource" else 2)
    m=metadata if metadata is not None else load("leveling")
    if job==36:
        return [Suggestion("blue",""),Suggestion("fate_general","")]
    res.append(Suggestion("job_quests",""))
    if level>=16:res.append(Suggestion("roulette_leveling","",16))
    if level>=50:res.append(Suggestion("roulette_alliance","",50));res.append(Suggestion("roulette_trial","",50));res.append(Suggestion("roulette_msq","",50))
    if level>=60:res.append(Suggestion("roulette_raid","",60))
    if level<16:res.append(Suggestion("fate_general",""))
    elif job not in TANKS|HEALERS:res.append(Suggestion("fate_queue",""))
    eligible=[(int(i),*v) for i,v in m.get("duties",{}).items() if v[1]<=level]
    dungeons=sorted((r for r in eligible if r[1]=="dungeon"),key=lambda r:(-r[2],r[3],r[0]))[:3]
    for ident,kind,lvl,ilvl in dungeons:
        if n:=name_of(m,lang,"duties",ident):res.append(Suggestion(kind,n,lvl,str(ilvl) if ilvl else ""))
    # Raids/trials are alternatives or roulette suggestions, not repeat-XP recommendations.
    for category in ("alliance","raid","trial"):
        found=sorted((r for r in eligible if r[1]==category),key=lambda r:(-r[2],r[3],r[0]))
        if found:
            ident,kind,lvl,ilvl=found[0]
            if n:=name_of(m,lang,"duties",ident):res.append(Suggestion(kind,n,lvl,str(ilvl) if ilvl else ""))
    if level<=50:
        rank=(level-1)//10+1
        for entry,npc,count,zones in m.get("hunts",{}).get(str(BASE.get(job,job)),[]):
            if (entry-1)//10+1!=rank:continue
            n=npc_of(lang,npc)
            if not n:continue
            place=name_of(m,lang,"places",zones[0]) if zones else ""
            res.append(Suggestion("hunt",n,None,f"×{count} · {place}"))
            if len([r for r in res if r.kind=="hunt"])>=4:break
    # Approximate overworld zone bands. FATE spawn state is not available.
    bands=((134,1,15),(135,1,15),(140,1,15),(141,1,15),(148,1,15),
           (138,10,20),(154,10,25),(152,10,25),(139,20,30),(137,30,40),
           (145,15,30),(146,25,48),(153,20,35),(180,30,45),(155,35,45),(147,45,50),
           (397,50,53),(398,52,55),(400,54,57),(399,58,59),(401,50,59),(402,59,60),
           (612,60,67),(620,60,68),(613,62,64),(614,64,67),(622,65,68),(621,69,70),
           (813,70,72),(814,70,79),(815,70,77),(816,72,74),(817,74,76),(818,79,80),
           (956,80,88),(957,80,85),(958,82,84),(959,83,85),(961,86,88),(960,89,90),
           (1187,90,93),(1188,90,94),(1189,94,96),(1190,96,98),(1191,98,99),(1192,99,100))
    available=[(tid,lo,hi) for tid,lo,hi in bands if lo<=level<=hi+2]
    for tid,lo,hi in sorted(available,key=lambda r:(r[0]!=territory,-min(level,r[2]),-r[1]))[:4]:
        if z:=zone_of(lang,tid):res.append(Suggestion("fate_zone",z,None,f"~ Lv {lo}–{hi}"))
    if level>=50:res.append(Suggestion("daily_hunts",""))
    order={"roulette_leveling":0,"dungeon":1,"hunt":1,"fate_general":2,"fate_zone":3,"fate_queue":3,"roulette_alliance":4,"roulette_msq":4,"roulette_trial":4,"roulette_raid":4,"alliance":5,"raid":5,"trial":5,"daily_hunts":6,"job_quests":6}
    return sorted(res,key=lambda r:order.get(r.kind,9))
