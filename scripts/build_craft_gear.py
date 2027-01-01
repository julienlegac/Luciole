"""Build a small offline crafter gear catalogue from Luciole's pinned item data."""
# SPDX-License-Identifier: GPL-3.0-only
import argparse
import gzip
import json
from pathlib import Path
if __package__:
    from .build_catalogs import DATA_REF, rows, number, yes, emit
else:
    from build_catalogs import DATA_REF, rows, number, yes, emit

JOBS = dict(zip(("CRP","BSM","ARM","GSM","LTW","WVR","ALC","CUL"),range(8,16)))
# EquipSlotCategory rows; exclude multi-slot/belt/crystal entries deliberately.
SLOTS = {1:"main",2:"off",3:"head",4:"body",5:"hands",7:"legs",8:"feet",9:"ears",10:"neck",11:"wrists",12:"ring"}
PARAMS=(70,71,11)  # Craftsmanship, Control, CP, validated against pinned BaseParam


def item_stats(item, special=False):
    suffix='Special' if special else ''
    result=[0,0,0]
    for i in range(6):
        param=number(item.get(f'BaseParam{suffix}[{i}]'))
        if param in PARAMS:result[PARAMS.index(param)]+=number(item.get(f'BaseParamValue{suffix}[{i}]'))
    return result


def gear_data(items,categories,recipe_catalog,recipe_rows=()):
    eligible={r['#']:[job for tag,job in JOBS.items() if yes(r.get(tag))] for r in categories}
    crafts={}
    books={number(r.get("#")):number(r.get("SecretRecipeBook")) for r in recipe_rows}
    for ident,job,level,result,qty,hq,ingredients in recipe_catalog.get('recipes',[]):
        if ingredients and qty>0 and level>0:
            crafts.setdefault(result,[]).append((ident,job,level,books.get(ident,0)))
    result=[]
    for item in items:
        ident=number(item.get('#'));slot=SLOTS.get(number(item.get('EquipSlotCategory')))
        jobs=eligible.get(item.get('ClassJobCategory'),());level=number(item.get('LevelEquip'))
        if not (ident>0 and slot and jobs and 1<=level<=100 and item.get('Name')):continue
        if yes(item.get('IsPvP')) or yes(item.get('AlwaysCollectable')):continue
        if slot in ('main','off') and len(jobs)!=1:continue # actual job-specific tool only
        base=item_stats(item)
        if any(v<0 for v in base) or not any(base[:2]):continue
        hq=None
        if yes(item.get('CanBeHq')):
            hq=[a+b for a,b in zip(base,item_stats(item,True))]
            if any(v<0 for v in hq):continue
        market=not yes(item.get('IsUntradable')) and number(item.get('ItemSearchCategory'))>0
        recipes=sorted(crafts.get(ident,()),key=lambda r:(r[2],r[0]))
        if not market and not recipes:continue
        # All craftable rows already have translations in the existing recipe catalog.
        # Exclude unlocalized market-only names rather than guessing translations.
        if not all(recipe_catalog.get('names',{}).get(lang,{}).get(str(ident)) for lang in ('en','fr','de','ja')):continue
        result.append([ident,slot,list(jobs),level,number(item.get('LevelItem')),base,hq,market,recipes])
    return result


def build(ref,output,english_items=None,categories=None,recipe_rows=None):
    with gzip.open(output/'recipes.json.gz','rt',encoding='utf-8') as f:recipe_catalog=json.load(f)
    if recipe_catalog.get('source')!=ref:raise ValueError('Recipe catalogue version does not match gear data')
    params={number(r['#']):r['Name'] for r in rows(ref,'en','BaseParam')}
    if tuple(params.get(i) for i in PARAMS)!=('Craftsmanship','Control','CP'):raise ValueError('Unexpected parameter schema')
    records=gear_data(english_items if english_items is not None else rows(ref,'en','Item'),categories if categories is not None else rows(ref,'en','ClassJobCategory'),recipe_catalog,recipe_rows if recipe_rows is not None else rows(ref,'en','Recipe'))
    if len(records)<100 or set().union(*(set(row[2]) for row in records))!=set(JOBS.values()):raise ValueError('Incomplete gear catalogue')
    books={lang:{r['#']:r['Name'] for r in rows(ref,lang,'SecretRecipeBook') if r.get('Name')} for lang in ('en','fr','de','ja')}
    emit(output,'craft_gear',{'source':ref,'gear':records,'books':books})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ref',default=DATA_REF);p.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'engine');a=p.parse_args();build(a.ref,a.output)
