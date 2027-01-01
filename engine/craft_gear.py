"""Offline level/job-specific equipment candidates; never reads worn equipment."""
# SPDX-License-Identifier: GPL-3.0-only
from dataclasses import dataclass
from pathlib import Path
from functools import lru_cache
from urllib.parse import quote
import gzip, json

SLOTS=('main','off','head','body','hands','legs','feet','ears','neck','wrists','ring')
REGIONS={'fr':'fr','en':'na','de':'de','ja':'jp'}

@dataclass(frozen=True)
class Gear:
    item:int
    slot:str
    jobs:tuple
    level:int
    item_level:int
    base:tuple
    hq:tuple | None
    market:bool
    recipes:tuple

@lru_cache(maxsize=1)
def catalogue():
    try:
        with gzip.open(Path(__file__).with_name('craft_gear.json.gz'),'rt',encoding='utf8') as f:data=json.load(f)
        gear=tuple(Gear(i,slot,tuple(jobs),level,ilvl,tuple(base),tuple(hq) if hq is not None else None,market,tuple(tuple(r) for r in recipes)) for i,slot,jobs,level,ilvl,base,hq,market,recipes in data['gear'])
        if not gear:return None
        return gear,data.get('books',{})
    except (OSError,ValueError,TypeError,KeyError):return None


def recommend(job,level,missing_craftsmanship,missing_control,gear=None):
    if job not in range(8,16) or not 1<=level<=100:return ()
    if not (missing_craftsmanship>0 or missing_control>0):return ()
    if gear is None:
        data=catalogue();gear=data[0] if data else ()
    wc=max(0,missing_craftsmanship);wq=max(0,missing_control)
    # Compare absolute stats within each slot; never subtract unknown equipped gear.
    def score(item):
        c,q,cp=item.hq or item.base
        return (c*wc+q*wq,item.item_level,c+q,cp,item.market,-item.item)
    best={}
    for item in gear:
        if item.slot not in SLOTS or item.level>level or job not in item.jobs:continue
        c,q,_=item.hq or item.base
        if not (c*wc+q*wq)>0 or not (item.market or item.recipes):continue
        if item.slot not in best or score(item)>score(best[item.slot]):best[item.slot]=item
    return tuple(best[slot] for slot in SLOTS if slot in best)


def book_name(book,lang):
    data=catalogue();names=data[1] if data else {}
    return names.get(lang,{}).get(str(book)) or names.get('en',{}).get(str(book)) or ''


def lodestone_url(name,lang,recipe=False):
    region=REGIONS.get(lang,'na');kind='recipe' if recipe else 'item'
    return f'https://{region}.finalfantasyxiv.com/lodestone/playguide/db/{kind}/?q={quote(name,safe="")}'
