"""Bounded local encounter chronology from already decoded events only."""
# SPDX-License-Identifier: GPL-3.0-only
from bisect import bisect_right
from collections import OrderedDict
from math import isfinite

MAX_EVENTS = 4000
MAX_BATTLES = 200
GAP_MS = 5000
VERSION = 1


class TimelineCapture:
    def __init__(self):
        self.events = []
        self.seen = OrderedDict()
        self.omitted = 0
        self.revision = 0
        self.saved_signature = None

    def _record(self, t, segment, kind, value, job, key):
        if not isfinite(t) or t < 0: return False
        key = (segment, kind, key)
        last = self.seen.get(key)
        if last is not None and abs(t-last) < 2: return False
        self.seen[key] = t; self.seen.move_to_end(key)
        if len(self.seen) > 1024: self.seen.popitem(last=False)
        if len(self.events) >= MAX_EVENTS:
            self.omitted += 1
        else:
            self.events.append((t, segment, kind, value, job))
        self.revision += 1
        return True

    def action(self, t, segment, job, action, sequence):
        if type(action) is not int or action <= 0 or action in (7,8): return False
        return self._record(t,segment,"action",action,job,(sequence,action))

    def ko(self, t, segment, actor):
        # Actor ID already belongs to the battle summary; no extra names or payload.
        if not isinstance(actor,str) or len(actor)!=8 or not actor.startswith("1"): return False
        return self._record(t,segment,"ko",actor,0,actor)

    def snapshot(self, start, spans):
        # Same observed encounter windows as history; no inferred opening/ending
        # dead time. Preserve zone boundaries to avoid counting travel as idle.
        spans=sorted((a,b) for a,b in spans if a<=b)
        starts=[a for a,_ in spans]
        rows=[]
        for t,segment,kind,value,job in sorted(self.events, key=lambda x:x[0]):
            index=bisect_right(starts,t+.001)-1
            if index<0 or t>spans[index][1]+.001: continue
            rows.append((max(0,round((t-start)*1000)),segment,index,kind,value,job))
        return {"version":VERSION,"events":rows,"omitted":self.omitted}


def timeline_rows(data, local_id, filter_kind="all"):
    if not isinstance(data,dict) or data.get("version")!=VERSION:return None
    rows=[]; previous=None
    for event in data.get("events",())[:MAX_EVENTS]:
        if not isinstance(event,(list,tuple)) or len(event)!=6: continue
        at,segment,window,kind,value,job=event
        if type(at) is not int or at<0:continue
        if kind=="action" and type(value) is int and value>0:
            # Interval only between two observed personal actions of the same
            # job, same combat window and zone segment, no local KO in between.
            if previous and (segment,window,job)==previous[1:] and at-previous[0]>=GAP_MS:
                rows.append((at,"gap",at-previous[0],previous[0]))
            rows.append((at,"action",value,job));previous=(at,segment,window,job)
        elif kind=="ko" and isinstance(value,str):
            rows.append((at,"ko",value,0))
            if value==local_id:previous=None
    return rows if filter_kind=="all" else [row for row in rows if row[1]==filter_kind]


def time_label(ms):
    n=max(0,int(ms))
    return f"{n//60000:02d}:{(n//1000)%60:02d}.{(n//100)%10}"
