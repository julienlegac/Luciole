"""Private, local rotation review from observed own PvE action executions.

This is not a rotation simulator. Public metadata defines available actions,
GCD and combo links; advice is conditional on mechanics and verified data.
Never reads raw traffic, player files, or other players' action sequences.
"""
# SPDX-License-Identifier: GPL-3.0-only
from __future__ import annotations
import collections
import functools
import gzip
import json
from pathlib import Path

CATALOG=Path(__file__).with_name("coach_actions.json.gz")
@functools.lru_cache(maxsize=1)
def catalogue():
    try:
        with gzip.open(CATALOG,"rt",encoding="utf-8") as f:data=json.load(f)
        return {int(k):v for k,v in data["actions"].items()}, {int(k):v for k,v in data["caps"].items()}
    except (OSError,ValueError,TypeError,KeyError):return {},{}

# Verified replacements where the public ActionCombo link uses the earlier
# version of the ability. Uncertain job-specific gimmicks stay unscored.
ALIASES={36963:7477,7527:7504,7528:7512,7529:7516,45960:7504,45961:7512,45962:7516,
         7411:2866,7412:2868,7413:2873}
SAFE_COMBOS=frozenset((1,3,4,19,21,22,29,30,31,32,34,35,37,38,39))
# These are explicitly recommendations to review, not mandatory use-on-CD
# rules. Families handle trait upgrades/shared buttons without double counting.
BURSTS={
    1:(("Fight or Flight",),("Spirits Within","Expiacion"),("Circle of Scorn",)),
    19:(("Fight or Flight",),("Requiescat","Imperator"),("Spirits Within","Expiacion"),("Circle of Scorn",)),
    3:(("Berserk","Inner Release"),),21:(("Berserk","Inner Release"),("Upheaval","Orogeny")),
    32:(("Blood Weapon","Delirium"),("Salted Earth",),("Carve and Spit","Abyssal Drain"),("Living Shadow",)),
    37:(("No Mercy",),("Danger Zone","Blasting Zone"),("Bow Shock",),("Bloodfest",)),
    2:(("Riddle of Fire",),),20:(("Riddle of Fire",),("Brotherhood",),("Riddle of Wind",)),
    4:(("Lance Charge",),),22:(("Lance Charge",),("Battle Litany",),("Jump","High Jump"),("Geirskogul",)),
    29:(("Mug","Dokumori"),),30:(("Mug","Dokumori"),("Trick Attack","Kunai's Bane"),("Kassatsu",)),
    34:(("Meikyo Shisui",),("Ikishoten",),("Hissatsu: Guren","Hissatsu: Senei")),
    39:(("Arcane Circle",),),41:(("Serpent's Ire",),),
    5:(("Raging Strikes",),),23:(("Raging Strikes",),("Battle Voice",)),
    31:(("Reassemble",),("Hot Shot","Air Anchor"),("Drill",),("Chain Saw",)),
    38:(("Standard Step",),("Technical Step",),("Devilment",)),
    7:(("Ley Lines",),),25:(("Ley Lines",),),
    26:(("Energy Drain","Energy Siphon"),),27:(("Searing Light",),("Energy Drain","Energy Siphon")),
    35:(("Fleche",),("Contre Sixte",),("Embolden",),("Manafication",)),
    42:(("Starry Muse",),),
    6:(("Presence of Mind",),),24:(("Presence of Mind",),("Assize",)),
    28:(("Chain Stratagem",),),33:(("Divination",),),40:(("Psyche",),),
}

def analyse(job,reported_level,duty,windows,events,stats,metadata=None):
    """Return bounded aggregate evidence; never persist the full action trace."""
    actions,caps=metadata if metadata is not None else catalogue()
    if not actions or not windows:return None
    def allowed(action):
        v=actions.get(action)
        return v if v and job in v[1] else None
    trace=[(t,a) for t,a in events if a not in (7,8) and any(x-.01<=t<=y+.01 for x,y in windows)]
    observed=[(t,a,allowed(a)) for t,a in sorted(trace)]
    known=[(t,a,m) for t,a,m in observed if m is not None]
    if not known:return None
    floor=max(m[2] for _,_,m in known)
    cap=caps.get(duty)
    # A recorded high-level action proves at least that level was available,
    # even if the player entered a duty unrestricted.
    safe=max(floor,min(reported_level,cap or reported_level)) if reported_level and (not cap or floor<=cap) else floor
    if cap and floor>cap:safe=floor
    advice=[];combos=collections.Counter();ok=0;checked=0;gaps=[];gcd_count=0;gcd_times=[]
    for start,end in windows:
        previous=None;last=None;bypass=0;bypass_until=0
        for t,a,m in observed:
            if not start-.01<=t<=end+.01:continue
            if m is None:
                # Unknown button may affect combo. Never judge the next link.
                previous=None;continue
            if a==7499 and job==34:bypass=3;bypass_until=t+20
            if not m[3]:continue
            gcd_count+=1;gcd_times.append(t)
            if last is not None:
                gap=t-last
                if gap>5:gaps.append(gap)
                if gap>30:previous=None
            last=t
            expected=ALIASES.get(m[4],m[4]);canon=ALIASES.get(a,a)
            bypassed=job==34 and bool(bypass) and t<=bypass_until and bool(expected)
            if bypassed:bypass-=1
            if job in SAFE_COMBOS and expected and allowed(m[4]) and previous is not None and not bypassed:
                checked+=1
                if previous==expected:ok+=1
                else:combos[(m[4],a,previous)]+=1
            if not m[5] or m[4]:previous=canon
    if combos:
        (expected,action,previous),n=combos.most_common(1)[0]
        advice.append({"kind":"combo","expected":expected,"action":action,"previous":previous,"n":n,"total":checked})
    elif checked>=3:advice.append({"kind":"combo_ok","n":ok})
    # Only an observed long interval with continuous GCD activity is useful
    # evidence of a cooldown to review. Never infer burst misalignment.
    counts=collections.Counter(a for _,a,_ in known)
    duration=sum(max(0,b-a) for a,b in windows)
    for family in BURSTS.get(job,()):
        candidates=[(a,m) for a,m in actions.items() if job in m[1] and m[0] in family and m[2]<=safe and m[8] and m[6]>=150]
        if not candidates or gcd_count<8:continue
        family_ids={a for a,_ in candidates}
        used=[(t,a,m) for t,a,m in known if a in family_ids]
        selected=max(candidates,key=lambda x:(x[1][2],x[0]))[0]
        cd=max(15,min(m[6]/10 for _,m in candidates))
        if not used and duration>=cd*1.25:
            advice.append({"kind":"cooldown_missing","action":selected,"cd":round(cd)})
            continue
        if len(used)>=2:
            for (a,_,m),(b,used_id,_) in zip(used,used[1:]):
                cooldown=m[6]/10
                if cooldown<15 or b-a<=max(cooldown+12,cooldown*1.3):continue
                inside=[x for x in gcd_times if a<=x<=b]
                if len(inside)>=4 and max(y-x for x,y in zip([a]+inside,inside+[b]))<=8:
                    advice.append({"kind":"cooldown_gap","action":used_id,"gap":round(b-a),"cd":round(cooldown)})
                    break
    if gaps and gcd_count>=5:advice.append({"kind":"gcd_gap","n":len(gaps),"gap":round(max(gaps),1)})
    if job in (1,3,19,21,32,37) and stats.get("guard_checked",0)>=3:
        advice.append({"kind":"guard","n":stats.get("guard_observed",0),"total":stats["guard_checked"]})
    if job in (6,24,28,33,40) and stats.get("heal_coverage") is not None and stats.get("overheal_sample") is not None:
        advice.append({"kind":"overheal","over":round(stats["overheal_sample"]),"coverage":round(stats["heal_coverage"])})
    if not advice:advice=[{"kind":"review"}]
    # Show up to three real, level-compatible combo chains, favoring observed
    # finishers. Upgraded actions actually seen replace their older aliases.
    variants={ALIASES.get(a,a):a for _,a,_ in known if a in ALIASES}
    chains=[]
    if job in SAFE_COMBOS:
        for a,m in actions.items():
            if job not in m[1] or not m[3] or not m[4] or m[2]>safe:continue
            chain=[a];prev=m[4]
            while prev and prev not in chain and len(chain)<5:
                pm=allowed(prev)
                if not pm or pm[2]>safe:break
                chain.insert(0,prev);prev=pm[4]
            if len(chain)>=2 and not prev:
                chain=tuple(variants.get(ALIASES.get(x,x),x) for x in chain)
                if chain not in chains and any(counts[x] for x in chain):chains.append(chain)
        chains=[p for p in chains if not any(len(q)>len(p) and q[:len(p)]==p for q in chains)]
        chains.sort(key=lambda x:(-counts[x[-1]],-sum(counts[a] for a in x),-len(x),x))
    reference=None
    first_reference={32:(40,"drk"),34:(50,"sam"),35:(50,"rdm"),25:(60,"blm"),
                     19:(2,"pld"),21:(50,"war"),37:(2,"gnb"),
                     24:(30,"whm"),28:(30,"sch"),33:(30,"ast"),40:(70,"sge")}
    rule=first_reference.get(job)
    if rule and safe>=rule[0]:reference=rule[1]
    return {"schema":1,"level":safe,"reference":reference,"level_floor":floor,"duty_cap":cap,"reported_level":reported_level,
            "known":len(known),"total":len(observed),"gcd":gcd_count,"combo_ok":ok,"combo_checked":checked,
            "gaps":len(gaps),"longest":round(max(gaps),1) if gaps else None,"advice":advice[:8],"paths":[list(x) for x in chains[:3]]}
