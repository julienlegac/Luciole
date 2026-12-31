"""Build the offline craft coach metadata from the same pinned public CSVs."""
# SPDX-License-Identifier: GPL-3.0-only
import argparse
from pathlib import Path
from build_catalogs import DATA_REF, rows, number, yes, emit, LANGS

BUFFS={'Waste Not','Waste Not II','Veneration','Great Strides','Innovation','Manipulation'}

def build(ref, output):
    levels={r['#']:r for r in rows(ref,'en','RecipeLevelTable')}
    result={}
    for r in rows(ref,'en','Recipe'):
        l=levels.get(r['RecipeLevelTable'],{})
        if not number(r['ItemResult']) or not number(l.get('ClassJobLevel')):continue
        diff=number(l.get('Difficulty'))*number(r['DifficultyFactor'])//100
        qual=number(l.get('Quality'))*number(r['QualityFactor'])//100
        dur=number(l.get('Durability'))*number(r['DurabilityFactor'])//100
        pd=number(l.get('ProgressDivider'));qd=number(l.get('QualityDivider'))
        if min(diff,dur,pd,qd)<=0:continue
        result[r['#']]=[number(l['ClassJobLevel']),diff,qual,dur,pd,qd,number(l['ProgressModifier']),number(l['QualityModifier']),yes(r['IsExpert']),bool(number(r['MaxAdjustableJobLevel'])),number(r['RequiredCraftsmanship']),number(r['RequiredControl']),number(r['RequiredQuality']),bool(number(r['CollectableMetadataKey']))]
    act={r['#']:r['Name'] for r in rows(ref,'en','CraftAction') if r.get('ClassJob')=='9' and number(r['ClassJobLevel'])>0}
    buffs={r['#']:r['Name'] for r in rows(ref,'en','Action') if r.get('Name') in BUFFS}
    names={'en':{n:n for n in list(act.values())+list(buffs.values())}}
    for lang in LANGS:
        if lang=='en':continue
        names[lang]={act[r['#']]:r['Name'] for r in rows(ref,lang,'CraftAction') if r['#'] in act and r.get('Name')}
        names[lang].update({buffs[r['#']]:r['Name'] for r in rows(ref,lang,'Action') if r['#'] in buffs and r.get('Name')})
    if len(result)<1000:raise ValueError('Incomplete recipe data')
    emit(output,'craft_recipes',{'source':ref,'recipes':result,'names':names})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ref',default=DATA_REF);p.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'engine');a=p.parse_args();build(a.ref,a.output)
