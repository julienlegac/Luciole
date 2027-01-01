"""Build local FFXIV data catalogs from pinned, public reference CSVs.

No game process, logs, player data, or credentials are accessed. Generated
catalogs remain outside Git; they are not covered by the Luciole code license.
"""
# SPDX-License-Identifier: GPL-3.0-only
from __future__ import annotations
import argparse
from collections import defaultdict
import csv
import gzip
import io
import json
from pathlib import Path
import re
import urllib.request

DATA_REF = "5d45773d35a859bf2ea25c20616554cb508bc5ae"
BASE = "https://raw.githubusercontent.com/xivapi/ffxiv-datamining"
LANGS = ("en", "fr", "de", "ja")
COMBAT_IDS = {1,2,3,4,5,6,7,*range(19,43)}

def rows(ref: str, language: str, sheet: str) -> list[dict[str, str]]:
    print(f"Reading {language}/{sheet}.csv", flush=True)
    req = urllib.request.Request(
        f"{BASE}/{ref}/csv/{language}/{sheet}.csv",
        headers={"User-Agent": "Luciole-local-catalog-builder/1.0"})
    with urllib.request.urlopen(req, timeout=90) as response:
        raw = response.read(150 * 1024 * 1024 + 1)
    if len(raw) > 150 * 1024 * 1024:
        raise ValueError(f"{sheet}: file is too large")
    result = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    if not result or "#" not in result[0]:
        raise ValueError(f"{sheet}: unexpected CSV format")
    return result

def number(value: str | None) -> int:
    try:
        return int(value or 0)
    except ValueError:
        return 0

def yes(value: str | None) -> bool:
    return value == "True"

def lookup(data, field):
    return {r["#"]:r[field] for r in data if r.get("#","").isdigit() and r.get(field)}

def emit(output: Path, name: str, value):
    data = gzip.compress(json.dumps(value, ensure_ascii=False, separators=(",",":")).encode("utf-8"), compresslevel=7, mtime=0)
    path = output / (name + ".json.gz")
    temp = path.with_suffix(".tmp")
    temp.write_bytes(data)
    temp.replace(path)
    print(f"{name}: {len(value)}", flush=True)

def build_duties(ref: str, output: Path, territories=None):
    """Public territory -> duty ID catalog; only non-PvP registered content."""
    territories = territories if territories is not None else rows(ref, "en", "TerritoryType")
    content = {r["#"]:r for r in rows(ref, "en", "ContentFinderCondition")}
    duties = {}
    for r in territories:
        key = r.get("ContentFinderCondition")
        duty = content.get(key, {})
        if number(key)>0 and number(duty.get("ContentType"))>0 and not yes(duty.get("PvP")):
            duties[r["#"]] = number(key)
    emit(output, "duties", duties)


def build_coach(ref: str, output: Path, actions=None, categories=None, content=None):
    """Minimal public combat action metadata and normal duty sync ceilings."""
    if actions is None:actions=rows(ref,"en","Action")
    if categories is None:
        job_ids={r["Abbreviation"]:number(r["#"]) for r in rows(ref,"en","ClassJob") if r.get("Abbreviation") and number(r["#"]) in COMBAT_IDS}
        categories={r["#"]:[ident for tag,ident in job_ids.items() if yes(r.get(tag))] for r in rows(ref,"en","ClassJobCategory")}
    if content is None:content=rows(ref,"en","ContentFinderCondition")
    result={}
    for ar in actions:
        jobs=categories.get(ar.get("ClassJobCategory"),[])
        level=number(ar.get("ClassJobLevel"));category=number(ar.get("ActionCategory"))
        active=yes(ar.get("IsPlayerAction"))
        # Job-specific transformed buttons may have ClassJob=0 and not be
        # directly assigned to the hotbar. Exclude NPC-only and PvP actions.
        if not jobs or not 1<=level<=200 or yes(ar.get("IsPvP")) or not ar.get("Name") or category not in (2,3,4):continue
        if not active and not (number(ar.get("ClassJob"))==0 and len(jobs)<=2):continue
        gcd=58 in (number(ar.get("CooldownGroup")),number(ar.get("AdditionalCooldownGroup")))
        result[ar["#"]]=[ar["Name"],jobs,level,int(gcd),number(ar.get("ActionCombo")),int(yes(ar.get("PreservesCombo"))),
                         number(ar.get("Recast100ms")),number(ar.get("MaxCharges")),int(active),int(yes(ar.get("CanTargetHostile")))]
    caps={r["#"]:number(r.get("ClassJobLevelSync")) for r in content if 1<=number(r.get("ClassJobLevelSync"))<=200 and not yes(r.get("PvP"))}
    if len(result)<500 or len(caps)<100:raise ValueError("Incomplete coach catalog")
    emit(output,"coach_actions",{"source":ref,"actions":result,"caps":caps})


def recipe_data(recipe_rows, levels):
    out=[]
    for r in recipe_rows:
        ident=number(r.get("#"));item=number(r.get("ItemResult"));typ=number(r.get("CraftType"));qty=number(r.get("AmountResult"))
        if ident<=0 or not 0<item<500000 or not 0<=typ<=7 or qty<=0:continue
        ingredients=defaultdict(int)
        for i in range(8):
            mat=number(r.get(f"Ingredient[{i}]"));n=number(r.get(f"AmountIngredient[{i}]"))
            if 0<mat<500000 and n>0:ingredients[mat]+=n
        if ingredients:out.append([ident,typ+8,levels.get(r.get("RecipeLevelTable"),0),item,qty,yes(r.get("CanHq")),list(ingredients.items())])
    return out


def build_recipes(ref: str, output: Path, recipe_rows=None, english_items=None):
    recipe_rows=recipe_rows if recipe_rows is not None else rows(ref,"en","Recipe")
    levels={r["#"]:number(r.get("ClassJobLevel")) for r in rows(ref,"en","RecipeLevelTable")}
    recipes=recipe_data(recipe_rows,levels)
    ids={r[3] for r in recipes}|{item for r in recipes for item,_ in r[6]}
    names={};untradeable=[]
    for lang in LANGS:
        data=english_items if lang=="en" and english_items is not None else rows(ref,lang,"Item")
        names[lang]={r["#"]:r["Name"] for r in data if number(r.get("#")) in ids and r.get("Name")}
        if lang=="en":untradeable=sorted(number(r["#"]) for r in data if number(r.get("#")) in ids and (yes(r.get("IsUntradable")) or yes(r.get("AlwaysCollectable"))))
        del data
    recipes=[r for r in recipes if str(r[3]) in names["en"]]
    if len(recipes)<1000 or not all(names.values()):raise ValueError("Incomplete recipe catalog")
    emit(output,"recipes",dict(source=ref,recipes=recipes,names=names,untradeable=untradeable))


def gatherable_data(items,points,fish,spear,levels):
    gathered={}
    def add(job,item,level):
        if not 0<item<500000:return
        key=(job,item);prev=gathered.get(key,0)
        gathered[key]=min(prev,level) if prev and level else prev or level
    by_id={r["#"]:(number(r.get("Item")),levels.get(r.get("GatheringItemLevel"),0)) for r in items}
    for r in points:
        typ=number(r.get("GatheringType"))
        if typ not in (0,1,2,3):continue
        for i in range(8):
            item,level=by_id.get(r.get(f"Item[{i}]"),(0,0))
            add(16 if typ in (0,1) else 17,item,level or number(r.get("GatheringLevel")))
    for r in (*fish,*spear):add(18,number(r.get("Item")),levels.get(r.get("GatheringItemLevel"),0))
    return [[job,item,level] for (job,item),level in sorted(gathered.items())]


def build_gatherables(ref: str,output:Path,english_items=None):
    levels={r["#"]:number(r.get("GatheringItemLevel")) for r in rows(ref,"en","GatheringItemLevelConvertTable")}
    records=gatherable_data(rows(ref,"en","GatheringItem"),rows(ref,"en","GatheringPointBase"),rows(ref,"en","FishParameter"),rows(ref,"en","SpearfishingItem"),levels)
    ids={item for _,item,_ in records};names={};untradeable=[]
    for lang in LANGS:
        data=english_items if lang=="en" and english_items is not None else rows(ref,lang,"Item")
        names[lang]={r["#"]:r["Name"] for r in data if number(r.get("#")) in ids and r.get("Name")}
        if lang=="en":untradeable=sorted(number(r["#"]) for r in data if number(r.get("#")) in ids and (yes(r.get("IsUntradable")) or yes(r.get("AlwaysCollectable"))))
        del data
    records=[r for r in records if str(r[1]) in names["en"]]
    if len(records)<500 or not all(names.values()):raise ValueError("Incomplete gatherable catalog")
    emit(output,"gatherables",dict(source=ref,resources=records,names=names,untradeable=untradeable))


def build(ref: str, output: Path):
    output.mkdir(parents=True, exist_ok=True)
    territories = rows(ref, "en", "TerritoryType")
    build_duties(ref, output, territories)
    english_actions = rows(ref, "en", "Action")
    en_action_names = lookup(english_actions, "Name")
    classjobs = rows(ref, "en", "ClassJob")
    job_ids = {r["Abbreviation"]:number(r["#"]) for r in classjobs if r.get("Abbreviation") and number(r["#"]) in COMBAT_IDS}
    categories = {}
    for entry in rows(ref, "en", "ClassJobCategory"):
        categories[entry["#"]] = [ident for tag, ident in job_ids.items() if yes(entry.get(tag))]
    build_coach(ref,output,english_actions,categories)
    action_jobs = {}
    for ar in english_actions:
        jobs = categories.get(ar.get("ClassJobCategory"), [])
        if len(jobs)==1 and yes(ar.get("IsPlayerAction")) and not yes(ar.get("IsRoleAction")) and not yes(ar.get("IsPvP")):
            action_jobs[ar["#"]] = jobs[0]
    french_names = None
    for lang in LANGS:
        places = lookup(rows(ref, lang, "PlaceName"),"Name")
        zones = {r["#"]:places.get(r.get("PlaceName"),"") or places.get(r.get("PlaceNameZone"),"") for r in territories if r.get("#","").isdigit()}
        actions = en_action_names if lang=="en" else lookup(rows(ref,lang,"Action"),"Name")
        monsters = lookup(rows(ref,lang,"BNpcName"),"Singular")
        zones = {k:v for k,v in zones.items() if v}
        emit(output, "game_names_"+lang, {"zones":zones,"actions":actions,"npc":monsters})
        if lang == "fr":
            french_names=actions
            emit(output, "zones", zones)
            emit(output, "monsters", {k:v[:1].upper()+v[1:] for k,v in monsters.items()})
    actions={i:[(french_names or {}).get(i) or name,action_jobs.get(i,0)] for i,name in en_action_names.items()}
    for i,name in (french_names or {}).items():
        actions.setdefault(i,[name,action_jobs.get(i,0)])
    emit(output,"actions",actions)

    item_by_gather = {r["#"]:number(r.get("Item")) for r in rows(ref,"en","GatheringItem")}
    jobs_by_item = defaultdict(set)
    for r in rows(ref,"en","GatheringPointBase"):
        typ=number(r.get("GatheringType"))
        if typ not in (0,1,2,3):continue
        job=16 if typ in (0,1) else 17
        for key,value in r.items():
            if key.startswith("Item["):
                item=item_by_gather.get(value,0)
                if 0<item<500000:jobs_by_item[item].add(job)
    for sheet in ("FishParameter","SpearfishingItem"):
        for r in rows(ref,"en",sheet):
            item=number(r.get("Item"))
            if 0<item<500000:jobs_by_item[item].add(18)
    recipe_rows=rows(ref,"en","Recipe")
    for r in recipe_rows:
        item=number(r.get("ItemResult"));typ=number(r.get("CraftType"))
        if 0<item<500000 and 0<=typ<=7:jobs_by_item[item].add(typ+8)
    emit(output,"item_jobs",{"source":f"https://github.com/xivapi/ffxiv-datamining/tree/{ref}/csv/en","jobs":{str(i):sorted(j) for i,j in sorted(jobs_by_item.items())}})
    english_items=rows(ref,"en","Item")
    collectable=sorted({number(r["#"]) for r in english_items if number(r.get("#"))>0 and (yes(r.get("IsCollectable")) or yes(r.get("AlwaysCollectable")))})
    emit(output,"collectable_ids",collectable)
    build_recipes(ref,output,recipe_rows,english_items)
    if __package__:
        from .build_craft_gear import build as build_craft_gear
    else:
        from build_craft_gear import build as build_craft_gear
    build_craft_gear(ref,output,english_items,recipe_rows=recipe_rows)
    build_gatherables(ref,output,english_items)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref",default=DATA_REF,help="Exact upstream commit SHA")
    parser.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1]/"engine")
    args=parser.parse_args()
    if not re.fullmatch(r"[a-fA-F0-9]{40}",args.ref):
        parser.error("--ref must be a complete 40-character commit SHA")
    build(args.ref,args.output.resolve())

if __name__=="__main__":
    main()
