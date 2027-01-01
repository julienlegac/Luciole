# SPDX-License-Identifier: GPL-3.0-only
"""Conservative personal history comparisons; no inferred bosses or scores."""
from __future__ import annotations
import math

MAX_RECORDS = 20
SYNC_MODES = frozenset(("unknown", "synced", "unsynced"))

def sync_mode(battle):
    """Explicit game confirmation or deliberate override, never inferred from level or DPS."""
    value=battle.get("sync_mode")
    if value in ("synced","unsynced"):return value
    # An automatic positive is supported only by an explicit game message.
    meta=battle.get("comparison")
    return "synced" if isinstance(meta,dict) and meta.get("auto_sync")=="synced" else "unknown"
TANKS = frozenset(('GLA','MRD','PLD','WAR','DRK','GNB'))
HEALERS = frozenset(('CNJ','WHM','SCH','AST','SGE'))
COMBAT = TANKS | HEALERS | frozenset(('PGL','LNC','ARC','THM','ACN','MNK','DRG','BRD','BLM','SMN','ROG','NIN','MCH','SAM','RDM','BLU','DNC','RPR','VPR','PCT'))


def metric(value):
    return value if type(value) in (float,int) and math.isfinite(value) and value >= 0 else None


def positive_int(value):
    try:
        result = int(value)
        return result if result > 0 else None
    except (ValueError,TypeError,OverflowError):
        return None


def context(battle, duties):
    """Only a real mapped instance + explicitly recorded personal actor/job.

    Legacy records do not imply a boss, clear, level or level sync. Unknown
    context is grouped separately; a recorded level is not a verified sync.
    """
    if not isinstance(battle,dict):return None
    zone = positive_int(battle.get('zone_id'))
    own = battle.get('local_id')
    if not zone or not isinstance(own,str) or len(own)!=8 or not own.startswith('1'):return None
    duty = duties.get(zone)
    if not duty:return None
    actors = [a for a in battle.get('actors',[]) if a.get('type')=='player' and a.get('id')==own]
    if len(actors)!=1:return None
    actor = actors[0]; job=actor.get('job');name=actor.get('name')
    if job not in COMBAT or not isinstance(name,str) or not name or name in (own,'Vous (nom en attente)'):return None
    duration = metric(battle.get('duration'))
    started=metric(battle.get('started'))
    if not duration or duration<30 or started is None:return None
    meta=battle.get('comparison')
    if isinstance(meta,dict):
        if meta.get('mixed') or positive_int(meta.get('duty'))!=duty:return None
        level=positive_int(meta.get('level'));state=meta.get('state')
        # Active live samples never appear in the trend. A closed session is
        # not necessarily a clear; keep explicit victories separate.
        if state not in ('clear','closed'):return None
    else:
        personal=battle.get('personal') or {}
        if personal.get('job') not in (None,job):return None
        rotation=personal.get('rotation') or {}
        level=positive_int(rotation.get('reported_level'));state='legacy'
    if level is not None and level>100:return None
    return (duty,own,name,job,level,state,sync_mode(battle))


def record(battle):
    actor=next(a for a in battle['actors'] if a.get('id')==battle['local_id'] and a.get('type')=='player')
    return dict(id=battle.get('id'),started=battle['started'],duration=battle['duration'],
                **{k:metric(actor.get(k)) for k in ('dps','hps','ehps','dtps','deaths')})


def compare(anchor,candidates,duties):
    key=context(anchor,duties)
    if key is None:return None,[]
    rows=[record(anchor)]
    for battle in candidates:
        if battle.get('id')==anchor.get('id') or context(battle,duties)!=key:continue
        if battle['started']>anchor['started']:continue
        rows.append(record(battle))
        if len(rows)>=MAX_RECORDS:break
    rows.sort(key=lambda r:r['started'])
    return key,rows


def delta(current,previous):
    """Absolute difference, not a normative better/worse judgment."""
    return None if current is None or previous is None else current-previous
