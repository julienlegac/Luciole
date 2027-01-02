"""Independent observed wall-clock time for a mapped FFXIV instance."""
# SPDX-License-Identifier: GPL-3.0-only
from dataclasses import dataclass
from math import isfinite

@dataclass
class DutyDuration:
    started: float
    entered: bool = False
    last: float = 0
    victory: float | None = None
    stopped: float | None = None
    stop_reason: str = ""
    pending_entry: bool = False

    def observe(self,t):
        if self.stopped is None and isfinite(t): self.last=max(self.last,self.started,t)

    def confirm_entry(self,t):
        if self.pending_entry and t>=self.started:
            self.started=t;self.entered=True;self.pending_entry=False;self.observe(t)

    def complete(self,t):
        self.observe(t)
        if self.stopped is None and t>=self.started:self.victory=t

    def hostile(self,t):
        self.observe(t)
        if self.stopped is None and self.victory is not None and t>self.victory:self.victory=None

    def close(self,t,reason):
        if self.stopped is not None:return
        if self.victory is not None:
            self.stopped=self.victory;self.stop_reason="victory"
        elif reason=="exit":
            self.stopped=max(self.started,self.last,t);self.stop_reason="exit"
        else:
            self.stopped=max(self.started,self.last);self.stop_reason="interrupted"

    def snapshot(self,now=None):
        end=self.stopped if self.stopped is not None else self.victory if self.victory is not None else max(self.last,self.started,now if now is not None and isfinite(now) else self.started)
        reason=self.stop_reason or ("victory" if self.victory is not None else "active")
        return {"seconds":max(0,end-self.started),"entry_observed":self.entered,"end":reason,"complete":self.entered and reason in ("victory","exit")}

def duty_duration_label(meta,lang="en",short=False):
    fr=lang=="fr"
    if not isinstance(meta,dict):return ("Instance : N/D" if fr else "Duty: N/A")
    n=meta.get("seconds")
    if not isinstance(n,(int,float)) or not isfinite(n) or n<0:return "Instance : N/D" if fr else "Duty: N/A"
    n=int(n);clock=f"{n//60:02d}:{n%60:02d}"
    if meta.get("complete"):suffix=""
    elif meta.get("end")=="active" and meta.get("entry_observed"):suffix=" (en cours)" if fr else " (ongoing)"
    else:suffix=" (partiel)" if fr else " (partial)"
    return ("Instance : " if fr else "Duty: ")+clock+suffix
