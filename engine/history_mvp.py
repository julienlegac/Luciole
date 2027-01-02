"""Frozen historical rankings: same algorithms and hostile windows as live."""
# SPDX-License-Identifier: GPL-3.0-only
from engine.raid_report import metric, role_for

FORMULA_VERSION = 1
CATEGORIES = ("MVP", "TANK", "DPS", "HEAL")

def capture_rankings(ranks, mvp, category_rank, heal_metric, *, scope, state):
    """Store display rows only; scores are never recalculated for snapshots."""
    all_rows=[v for r in ("DPS","TANK","HEAL") for v in ranks[r]]
    if not all_rows: return None
    modes={"MVP":"score","TANK":"single","DPS":"dps","HEAL":heal_metric(all_rows)}
    tables={}
    for category in CATEGORIES:
        ordered=mvp(ranks,limit=None) if category=="MVP" else category_rank(ranks,category)
        rows=[]
        for i,v in enumerate(ordered,1):
            value=metric(v.get("mvp_score" if category=="MVP" else modes[category]))
            rows.append(dict(name=v.get("name",""),key=v.get("key"),job=v.get("job"),role=v.get("role"),
                rank=v.get("mvp_rank") if category=="MVP" else i,value=value,deaths=metric(v.get("deaths")),
                partial=bool(v.get("mvp_partial")) if category=="MVP" else False,
                coverage=metric(v.get("mvp_coverage")) if category=="MVP" else None,
                missing=list(v.get("mvp_missing",())) if category=="MVP" else []))
        tables[category]=rows
    return dict(version=FORMULA_VERSION,scope=scope,state=state,metrics=modes,tables=tables)

def history_rankings(data,mvp,category_rank,heal_metric):
    if "mvp_snapshot" in data:
        snap=data["mvp_snapshot"]
        return snap if isinstance(snap,dict) and isinstance(snap.get("tables"),dict) else None
    # Old summaries have a different scope. All recorded players must have
    # measured core inputs and confirmed roles to recompute, never assume zeros.
    players=[a for a in data.get("actors",[]) if a.get("type")=="player"]
    ranks={r:[] for r in ("DPS","TANK","HEAL")}
    required=("dps","hps","heal","single","deaths","aggro_hits","tankbuster_hits")
    for a in players:
        role=role_for(a.get("job"))
        if role not in ranks or any(metric(a.get(k)) is None for k in required): return None
        v=dict(a,key=a.get("id"),role=role)
        for k in ("ehps","heal_coverage","overheal_sample","absorbed_hps","mitigation_score"):v[k]=metric(a.get(k))
        ranks[role].append(v)
    meta=data.get("comparison");state=meta.get("state","legacy") if isinstance(meta,dict) else "legacy"
    return capture_rankings(ranks,mvp,category_rank,heal_metric,scope="recalculated",state=state)
