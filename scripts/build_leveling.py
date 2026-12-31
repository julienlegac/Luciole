# SPDX-License-Identifier: GPL-3.0-only
'''Public, pinned duty, FATE and hunting-log metadata; no player data.'''
from pathlib import Path
from build_catalogs import DATA_REF, LANGS, rows, number, yes, lookup, emit

def build(ref=DATA_REF, output=Path(__file__).resolve().parents[1]/"engine"):
    conditions=rows(ref,"en","ContentFinderCondition")
    duties={}
    for d in conditions:
        kind=number(d.get("ContentType"));lvl=number(d.get("ClassJobLevelRequired"))
        if not (1<=lvl<=100 and d.get("Name") and yes(d.get("IsInDutyFinder")) and not yes(d.get("PvP")) and not yes(d.get("HighEndDuty"))):continue
        category=("dungeon" if kind==2 and yes(d.get("LevelingRoulette")) else
                  "trial" if kind==4 and yes(d.get("TrialRoulette")) else
                  "alliance" if kind==5 and yes(d.get("AllianceRoulette")) else
                  "raid" if kind==5 and yes(d.get("NormalRaidRoulette")) else None)
        if category:duties[d["#"]]=[category,lvl,number(d.get("ItemLevelRequired"))]
    targets={r["#"]:r for r in rows(ref,"en","MonsterNoteTarget")}
    hunts={}
    for note in rows(ref,"en","MonsterNote"):
        ident=number(note.get("#"));job,entry=divmod(ident,10000)
        if job not in (1,2,3,4,5,6,7,26,29) or not 1<=entry<=50:continue
        for n in range(4):
            t=targets.get(note.get(f"MonsterNoteTarget[{n}]"),{});npc=number(t.get("BNpcName"));count=number(note.get(f"Count[{n}]"))
            if npc and count:
                zones=[number(t.get(f"PlaceNameZone[{i}]")) for i in range(3)]
                hunts.setdefault(str(job),[]).append([entry,npc,count,[z for z in zones if z]])
    names={}
    for lang in LANGS:
        dd=lookup(rows(ref,lang,"ContentFinderCondition"),"Name")
        pp=lookup(rows(ref,lang,"PlaceName"),"Name")
        names[lang]={"duties":{k:dd[k] for k in duties if k in dd},
             "places":{str(k):pp[str(k)] for ls in hunts.values() for _,_,_,zs in ls for k in zs if str(k) in pp}}
    if len(duties)<80 or len(hunts)<9:raise ValueError(f"Incomplete leveling metadata: {len(duties)}, {len(hunts)}")
    emit(output,"leveling",{"source":ref,"duties":duties,"hunts":hunts,"names":names})
if __name__=="__main__":build()
