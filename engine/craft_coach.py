"""Offline, bounded crafting advice. No game access or automated input.

Action requirements: official Lodestone crafting guide. Base arithmetic uses the
public recipe dividers/modifiers; all estimates assume Normal condition and the
entered character stats. This does not model expert or adjustable recipes.
"""
# SPDX-License-Identifier: GPL-3.0-only
from dataclasses import dataclass, replace
from pathlib import Path
from functools import lru_cache
import gzip, json

@dataclass(frozen=True)
class RecipeStats:
    level: int
    difficulty: int
    quality: int
    durability: int
    progress_divider: int
    quality_divider: int
    progress_modifier: int = 100
    quality_modifier: int = 100
    expert: bool = False
    adjustable: bool = False
    required_craftsmanship: int = 0
    required_control: int = 0
    required_quality: int = 0
    collectable: bool = False

@lru_cache(maxsize=1)
def _catalog():
    try:
        with gzip.open(Path(__file__).with_name('craft_recipes.json.gz'), 'rt', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}

def recipe_stats(recipe_id):
    values = _catalog().get('recipes', {}).get(str(recipe_id))
    return RecipeStats(*values) if values else None

# name: minimum level, CP, durability cost
_ACTIONS = {
    'Basic Synthesis':(1,0,10), 'Basic Touch':(5,18,10), "Master's Mend":(7,88,0),
    'Waste Not':(15,56,0), 'Veneration':(15,18,0), 'Standard Touch':(18,32,10),
    'Great Strides':(21,32,0), 'Innovation':(26,18,0), 'Waste Not II':(47,98,0),
    "Byregot's Blessing":(50,24,10), 'Muscle Memory':(54,6,10), 'Careful Synthesis':(62,7,10),
    'Manipulation':(65,96,0), 'Prudent Touch':(66,25,5), 'Advanced Touch':(68,46,10),
    'Reflect':(69,6,10), 'Preparatory Touch':(71,40,20), 'Groundwork':(72,18,20),
    'Delicate Synthesis':(76,32,10), 'Trained Eye':(80,250,0), 'Prudent Synthesis':(88,18,5),
    'Trained Finesse':(90,32,0), 'Refined Touch':(92,24,10), 'Immaculate Mend':(98,112,0), 'Trained Perfection':(100,0,0),
}

@dataclass(frozen=True)
class Step:
    action: str
    progress: int
    quality: int
    durability: int
    cp: int
    def label(self, lang='en'):
        return _catalog().get('names', {}).get(lang, {}).get(self.action, self.action)

@dataclass(frozen=True)
class Plan:
    steps: tuple
    complete: bool
    quality: int
    progress: int
    message: str
    assumption: str = 'Normal condition only; estimates are not a guarantee. Confirm in trial synthesis. Replan if conditions or stats differ.'
    initial_cp: int | None = None

@dataclass(frozen=True)
class _State:
    progress:int=0; quality:int=0; durability:int=0; cp:int=0
    iq:int=0; wn:int=0; ven:int=0; inn:int=0; gs:int=0; mm:int=0; manip:int=0
    step:int=0; last:str=''; perfection:int=0


def _base(level, craftsmanship, control, recipe):
    p = craftsmanship * 10 / recipe.progress_divider + 2
    q = control * 10 / recipe.quality_divider + 35
    if level <= recipe.level:
        p *= recipe.progress_modifier / 100
        q *= recipe.quality_modifier / 100
    return int(p), int(q)


_QUALITY_POTENCIES={'Basic Touch':100,'Standard Touch':125,'Advanced Touch':150,'Prudent Touch':100,
    'Reflect':300,'Preparatory Touch':200,'Delicate Synthesis':100,'Trained Finesse':100,'Refined Touch':100}
@lru_cache(maxsize=101)
def _progress_potencies(level):
    return {'Basic Synthesis':120 if level>=31 else 100,'Careful Synthesis':180 if level>=82 else 150,
        'Muscle Memory':300,'Groundwork':360 if level>=86 else 300,'Delicate Synthesis':150 if level>=94 else 100,'Prudent Synthesis':180}

def _apply(s, action, level, r, bp, bq, manipulation):
    if action not in _ACTIONS or s.progress >= r.difficulty or s.durability <= 0:
        return None
    unlock, cp, dur = _ACTIONS[action]
    if level < unlock or (action == 'Manipulation' and not manipulation): return None
    if action in ('Muscle Memory','Reflect','Trained Eye') and s.step: return None
    if action == 'Trained Eye' and level-r.level < 10: return None
    if action in ('Prudent Touch','Prudent Synthesis') and s.wn: return None
    if action == "Byregot's Blessing" and not s.iq: return None
    if action == 'Trained Finesse' and s.iq != 10: return None
    if action == 'Standard Touch' and s.last == 'Basic Touch': cp=18
    if action == 'Advanced Touch' and s.last == 'Standard Touch': cp=18
    # Trained Perfection is available once and remains active until a
    # durability-consuming action. Cost-free buffs do not consume it.
    if action=='Trained Perfection' and s.perfection:return None
    if cp>s.cp: return None
    de=0 if s.perfection==1 and dur else (dur+1)//2 if s.wn else dur
    p = _progress_potencies(level).get(action,0)
    q = 100+20*s.iq if action=="Byregot's Blessing" else _QUALITY_POTENCIES.get(action,0)
    if action == 'Groundwork' and s.durability<de: p//=2
    progress=min(r.difficulty,s.progress+bp*p*(100+50*bool(s.ven)+100*bool(s.mm))//10000)
    quality=min(r.quality,s.quality+bq*q*(100+10*s.iq)*(100+50*bool(s.inn)+100*bool(s.gs))//1000000)
    if action == 'Trained Eye': quality=r.quality
    iq=s.iq
    if q and level>=11: iq=min(10,iq+1+int(action in ('Reflect','Preparatory Touch') or (action=='Refined Touch' and s.last=='Basic Touch')))
    if action == "Byregot's Blessing": iq=0
    durability=s.durability-de
    if action=="Master's Mend": durability+=30
    if action=='Immaculate Mend': durability=r.durability
    # FFXIV permits spending the last durability on the completing action.
    # An unfinished synthesis at zero durability fails before Manipulation heals.
    if durability<=0 and progress<r.difficulty: return None
    if s.manip and action!='Manipulation' and progress<r.difficulty: durability+=5
    durability=min(r.durability,max(0,durability))
    return _State(progress,quality,durability,s.cp-cp,iq,
        4 if action=='Waste Not' else 8 if action=='Waste Not II' else max(0,s.wn-1),
        4 if action=='Veneration' else max(0,s.ven-1),
        4 if action=='Innovation' else max(0,s.inn-1),
        3 if action=='Great Strides' else 0 if q else max(0,s.gs-1),
        5 if action=='Muscle Memory' else 0 if p else max(0,s.mm-1),
        8 if action=='Manipulation' else max(0,s.manip-1),s.step+1,action,1 if action=='Trained Perfection' else 2 if s.perfection==1 and dur else s.perfection)


def _validate(level, craftsmanship, control, cp, recipe, initial_quality):
    if not isinstance(recipe,RecipeStats): return 'Recipe data unavailable.'
    if recipe.expert or recipe.adjustable: return 'Expert or adjustable recipes are not supported.'
    if not 1<=level<=100 or recipe.level>level: return 'Recipe level exceeds supported crafting level.'
    if not 0<craftsmanship<=10000 or not 0<=control<=10000 or not 0<=cp<=2000: return 'Invalid crafting stats.'
    if craftsmanship<recipe.required_craftsmanship or control<recipe.required_control: return 'Recipe stat requirements not met.'
    if min(recipe.difficulty,recipe.durability,recipe.progress_divider,recipe.quality_divider)<=0 or not 0<=initial_quality<=recipe.quality: return 'Invalid recipe values.'
    return ''


def simulate_rotation(level, craftsmanship, control, cp, recipe, actions, initial_quality=0, manipulation=False):
    err=_validate(level,craftsmanship,control,cp,recipe,initial_quality)
    if err:return Plan((),False,0,0,err)
    bp,bq=_base(level,craftsmanship,control,recipe)
    s=_State(quality=initial_quality,durability=recipe.durability,cp=cp)
    steps=[]
    for action in actions:
        n=_apply(s,action,level,recipe,bp,bq,manipulation)
        if n is None:return Plan(tuple(steps),False,s.quality,s.progress,'Unsupported, invalid or unsafe action: '+action)
        s=n;steps.append(Step(action,s.progress,s.quality,s.durability,s.cp))
    complete=s.progress>=recipe.difficulty and s.quality>=recipe.required_quality
    return Plan(tuple(steps),complete,s.quality,s.progress,'Estimated complete' if complete else 'Not completed',initial_cp=cp)


def plan_rotation(level, craftsmanship, control, cp, recipe, initial_quality=0, manipulation=False):
    err=_validate(level,craftsmanship,control,cp,recipe,initial_quality)
    if err:return Plan((),False,0,0,err)
    return _plan_cached(level,craftsmanship,control,cp,recipe,initial_quality,manipulation)

@lru_cache(maxsize=32)
def _plan_cached(level, craftsmanship, control, cp, recipe, initial_quality, manipulation):
    r=recipe; bp,bq=_base(level,craftsmanship,control,r)
    start=_State(quality=initial_quality,durability=r.durability,cp=cp)
    # Keep the existing successful route as a floor. Explore a wider, quality-
    # oriented beam if that route falls short. Never prefer an unfinished path
    # or intentionally finish the craft before the selected quality actions.
    available=[a for a,v in _ACTIONS.items() if v[0]<=level and (a!='Manipulation' or manipulation)]
    legacy=[a for a in available if a!='Trained Perfection']
    best=_search(level,r,bp,bq,manipulation,legacy,start,(),False)
    if best is None or best[0].quality<r.quality:
        alternatives=[_search(level,r,bp,bq,manipulation,available,start,(),True)]
        if level==100 and 'Groundwork' in available and cp>=160:
            # A common efficient opener: reserve a free Groundwork, keep its
            # progress below completion, then search the remaining actions.
            # Stopping before completion is mandatory even if stats are high.
            cur=start;prefix=()
            for a in ('Muscle Memory','Trained Perfection','Waste Not II','Veneration'):
                n=_apply(cur,a,level,r,bp,bq,manipulation)
                if n is None or n.progress>=r.difficulty:break
                cur=n;prefix+=(a,)
            if len(prefix)==4:
                for _ in range(4):
                    n=_apply(cur,'Groundwork',level,r,bp,bq,manipulation)
                    if n is None or n.progress>=r.difficulty:break
                    cur=n;prefix+=('Groundwork',)
                alternatives.append(_search(level,r,bp,bq,manipulation,available,cur,prefix,True))
        for candidate in alternatives:
            if candidate and (not best or _result_rank(candidate[0])>_result_rank(best[0])):best=candidate
    if best is None:return Plan((),False,0,0,'No safe rotation found within the search limit. Check stats, skills and trial synthesis.')
    return simulate_rotation(level,craftsmanship,control,cp,r,best[1],initial_quality,manipulation)


def _result_rank(n):
    return (n.quality,-n.step,n.cp)


def _search(level,r,bp,bq,manipulation,available,start,prefix,quality_first):
    beam=[(start,prefix)]; best=None
    # A bounded, diversified beam, not a proof of global optimality.
    for _ in range(40-len(prefix)):
        candidates={}
        for s,path in beam:
            for a in available:
                if a in ('Waste Not','Waste Not II') and s.wn>1:continue
                if a=='Veneration' and s.ven>1:continue
                if a=='Innovation' and s.inn>1:continue
                if a=='Great Strides' and (s.gs or s.quality>=r.quality):continue
                if a=='Manipulation' and s.manip>1:continue
                if a in ("Master's Mend",'Immaculate Mend') and r.durability-s.durability<20:continue
                n=_apply(s,a,level,r,bp,bq,manipulation)
                if n is None:continue
                if n.progress>=r.difficulty:
                    if n.quality>=r.required_quality:
                        if best is None or _result_rank(n)>_result_rank(best[0]):best=(n,path+(a,))
                    continue
                if best and best[0].quality>=r.quality:continue
                if n not in candidates:candidates[n]=path+(a,)
        if best and best[0].quality>=r.quality:break
        if not candidates:break
        def rank(n):
            if quality_first:
                return (n.quality/max(1,r.quality)*165 + n.progress/r.difficulty*90 + n.iq*6 + n.cp*.10 + n.durability*.45 + n.wn*1.1 + n.manip*1.3 + n.mm*2 + n.gs + n.inn*.7 + (7 if level==100 and n.perfection!=2 else 0))
            return (n.quality/max(1,r.quality)*120 + n.progress/r.difficulty*34 + n.iq*2.7 + n.cp*0.095 + n.durability*0.55 + n.wn*1.1 + n.manip*1.3 + n.mm*2 + n.gs + n.inn*0.7)
        # Diversity prevents all paths from consuming their CP/solidité on quality alone.
        scores={n:rank(n) for n in candidates}
        groups={}
        for n in sorted(candidates,key=scores.__getitem__,reverse=True):
            key=(min(5,n.progress*6//r.difficulty),min(5,n.quality*6//max(1,r.quality)))
            group=groups.setdefault(key,[])
            if len(group)<(24 if quality_first else 12):group.append((n,candidates[n]))
        beam=sorted((p for group in groups.values() for p in group),key=lambda p:scores[p[0]],reverse=True)[:450 if quality_first else 240]
    return best
