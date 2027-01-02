# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Ozzlo
from __future__ import annotations
import argparse, collections, ctypes, datetime as dt, json, os, sys, time, gzip, functools, string, base64, math
from engine.icons import IconCache
from engine import diagnostics
from engine.moogle_mode import MoogleMode
from engine.focus_return import WindowReturn, focus_options, focus_allowed, FOCUS_SETTINGS_VERSION
from engine.moogle_mascot import MoogleMascot
from engine.nav_icons import draw_icon as draw_navigation_icon
from engine.game_version import running_client, version_matches
from engine.coach import analyse as analyse_coach
from engine.farm_tools_ui import FarmToolsUI, FARM_TOOLS_I18N
from engine.planner_dashboard import PlannerDashboard, PLANNER_I18N
from engine.coach_dashboard import CoachDashboard
from engine.history_dashboard import HistoryDashboard
from engine.player_review import review_player
from engine.history_mvp import capture_rankings, history_rankings
from engine.duty_duration import DutyDuration, duty_duration_label
from engine.performance import context as performance_context, compare as compare_performance, SYNC_MODES
from engine.raid_report import build_report as build_raid_report, render_html as render_raid_report, label as raid_report_label
from engine.timeline import TimelineCapture, MAX_BATTLES as TIMELINE_MAX_BATTLES, VERSION as TIMELINE_VERSION
from engine.breadcrumbs import BreadcrumbUI, BREADCRUMB_I18N
from engine.professions_dashboard import ProfessionsDashboard, DASH_I18N, dashboard_variant, draw_close_glyph
from engine.leveling_ui import LevelingUI, LEVEL_I18N
from engine.recipes import Catalog as RecipeCatalog, ResourceCatalog, value as recipe_value, level_groups, accordion_rows
from engine.avatars import sprite as avatar_sprite, combat_motion, combat_fx, status_fx, ANIMATION_LENGTH, FX_LENGTH, farm_pose, waiting_sprite
from pathlib import Path
from dataclasses import dataclass, field
import tkinter as tk
import importlib.machinery, importlib.util, subprocess, threading, urllib.request, re, sqlite3, uuid, webbrowser, queue

JOBS = {1:"GLA",2:"PGL",3:"MRD",4:"LNC",5:"ARC",6:"CNJ",7:"THM",19:"PLD",20:"MNK",21:"WAR",22:"DRG",23:"BRD",24:"WHM",25:"BLM",26:"ACN",27:"SMN",28:"SCH",29:"ROG",30:"NIN",31:"MCH",32:"DRK",33:"AST",34:"SAM",35:"RDM",36:"BLU",37:"GNB",38:"DNC",39:"RPR",40:"SGE",41:"VPR",42:"PCT"}
TANKS = {1,3,19,21,32,37}
HEALS = {6,24,28,33,40}
COLORS={"DPS":"#ee727d","TANK":"#6daffb","HEAL":"#73ddae","COMP":"#edc66c"}
ROLE_TAB_ORDER=(0,2,1,3,4,5)
def normalize_role_tabs(value):
    order=[]
    if isinstance(value,(list,tuple)):
        for mode in value:
            if type(mode) is int and mode in ROLE_TAB_ORDER and mode not in order:order.append(mode)
    return order+[mode for mode in ROLE_TAB_ORDER if mode not in order]
def reordered_role_tabs(order,source,index,show_mvp=True):
    order=normalize_role_tabs(order)
    visible=[mode for mode in order if mode!=5 or show_mvp]
    if source not in visible or index is None or not 0<=index<len(visible):return order
    visible.remove(source);visible.insert(index,source)
    it=iter(visible)
    return [mode if mode==5 and not show_mvp else next(it) for mode in order]
def own_player(actor_id,local_id):
    return bool(local_id and actor_id==local_id)
def role(job): return "TANK" if job in TANKS else "HEAL" if job in HEALS else "DPS"
def hx(x): return int(x or "0",16)
def player(x): return len(x)==8 and x.startswith("1")
def timestamp(x): return dt.datetime.fromisoformat(x).timestamp()
@functools.lru_cache(maxsize=1)
def duty_catalog():
    try:
        with gzip.open(Path(__file__).with_name("engine")/"duties.json.gz","rt",encoding="utf-8") as f:
            return {int(k):int(v) for k,v in json.load(f).items() if int(v)>0}
    except (OSError,ValueError,TypeError):return {}
def all_players(ranks):
    return [v for r in ("DPS","TANK","HEAL") for v in ranks[r]]
def heal_metric(rows):
    # Compare like with like, never compare raw healing with effective healing.
    return "ehps" if all(v["heal"]==0 or v.get("ehps") is not None for v in rows) else "hps"
def role_ranking(ranks,category):
    rows=all_players(ranks)
    metric={"DPS":"dps","TANK":"single","HEAL":heal_metric(rows)}[category]
    return sorted(rows,key=lambda v:(-(v.get(metric) or 0),v["deaths"],-v["dps"],v["name"]))
@functools.lru_cache(maxsize=4096)
def enemy_auto_action(action):
    # The game's public English catalogue includes enemy-specific basic
    # attacks (e.g. 4190 and 870), not only the player auto IDs 7/8.
    # Only ordinary "attack" names qualify; named mechanics stay excluded.
    return action in (7,8) or (game_lookup("en","actions",action) or "").casefold()=="attack"

# Reviewed encounter-specific tank-directed abilities. Strict territory
# scoping prevents identically named mechanics in other encounters matching.
# Sources: https://ffxiv.consolegameswiki.com/wiki/The_Singularity_Reactor
# https://ffxiv.consolegameswiki.com/wiki/The_Minstrel%27s_Ballad%3A_Thordan%27s_Reign
TANKBUSTERS={437:frozenset((4191,3962)),448:frozenset((5246,5255))}
def known_tankbuster(zone,action):
    try:return action in TANKBUSTERS.get(int(zone),())
    except (ValueError,TypeError):return False

def effective_heal_bounds(v):
    """Exact direct-heal bounds: unknown raw heals may be wholly useful or wasted.
    Never extrapolate a partially observed overheal ratio to the rest of the fight.
    """
    raw=max(0,v.get("hps") or 0)
    if v.get("ehps") is not None:
        exact=min(raw,max(0,v["ehps"]))
        return exact,exact
    checked=v.get("heal_coverage");over=v.get("overheal_sample")
    if checked is None or over is None:return 0.0,raw
    checked=raw*max(0,min(100,checked))/100
    waste=checked*max(0,min(100,over))/100
    return checked-waste,raw-waste

def mvp_ranking(ranks,limit=4):
    """Provisional contribution, not an absolute assessment of player skill."""
    rows=[v for v in all_players(ranks) if v.get("job") in JOBS.values() and v["job"]!="?"]
    peers={r:[v for v in rows if v["role"]==r] for r in ("DPS","TANK","HEAL")}
    def curve(ratio):return min(1.5,math.sqrt(max(0,ratio)))/1.5
    def relative(v,key,group):
        values=[x.get(key) for x in group]
        if v.get(key) is None or any(x is None for x in values):return None
        total=sum(values)
        return curve(v[key]*len(group)/total) if total else None
    def targets(v):return (v.get("aggro_hits") or 0)+(v.get("tankbuster_hits") or 0)
    all_targets=sum(targets(v) for v in all_players(ranks))
    tank_targets=sum(targets(v) for v in peers["TANK"])
    aggro=tank_targets/all_targets if all_targets else None
    shield_known=all(v.get("absorbed_hps") is not None for v in peers["HEAL"])
    effective_known=all(v.get("ehps") is not None or not v.get("hps") for v in peers["HEAL"])
    # Fair, uniform optimistic direct-heal assumption: subtract ONLY proven
    # overheal for everyone, using the upper bound where samples are incomplete.
    # This is explicitly provisional, not a measured total effective HPS.
    heal_rows=[]
    for v in rows:
        lo,hi=effective_heal_bounds(v)
        absorption=(v.get("absorbed_hps") or 0) if shield_known else 0
        heal_rows.append(dict(v,mvp_heal=hi+absorption,mvp_heal_low=lo,mvp_heal_high=hi))
    heal_peers=[v for v in heal_rows if v["role"]=="HEAL"]
    heal_total=sum(v["mvp_heal"] for v in heal_rows)
    team_heal_known=all(v.get("ehps") is not None or not v.get("hps") for v in rows)
    out=[]
    for v,h in zip(rows,heal_rows):
        r=v["role"];metric="dps" if r=="DPS" else "aggro_hits" if r=="TANK" else "ehps" if effective_known else "hps"
        secondary=relative(v,"dps",peers[r])
        if secondary is None and v.get("dps")==0:secondary=0.0
        missing=[];individual=None
        if r=="DPS":parts=[("dps",1,secondary)]
        elif r=="TANK":
            primary=curve(aggro/.75) if aggro is not None else None
            individual=targets(v)/tank_targets if tank_targets else 0.0 if all_targets else None
            # 35% shared coverage, 15% individual participation. One tank
            # uses the same measured group reference rather than a free max.
            personal=(primary if len(peers[r])==1 else curve(individual*len(peers[r]))) if individual is not None else None
            mitigation=v.get("mitigation_score")
            parts=[("aggro",.35,primary),("individual",.15,personal),("mitigation",.30,mitigation),("dps",.20,secondary)]
            if primary is None:missing.append("aggro")
            if mitigation is None:missing.append("mitigation")
        else:
            primary=relative(h,"mvp_heal",heal_peers)
            if len(heal_peers)==1 and heal_total:
                primary=curve(h["mvp_heal"]/heal_total/.75)
                if not team_heal_known:missing.append("team_healing")
            if primary is None and h["mvp_heal"]==0 and (heal_total or sum(v.get("heal",0) for v in peers["HEAL"])):primary=0.0
            parts=[("healing",.80,primary),("dps",.20,secondary)]
            if not effective_known:missing.append("effective")
            if not shield_known:missing.append("shield")
            if primary is None:missing.append("healing")
        coverage=sum(w for _,w,x in parts if x is not None)
        divisor=1+.1*v["deaths"]
        if r!="DPS" and parts[0][2] is None:score=None
        else:score=100*sum(w*x for _,w,x in parts if x is not None)/coverage/divisor if coverage else None
        if score==0 and r=="DPS":continue
        points=[(key,weight,100*weight*value/coverage/divisor if value is not None and coverage and score is not None else None) for key,weight,value in parts]
        out.append(dict(v,mvp_score=score,mvp_metric=metric,mvp_partial=bool(missing) or coverage<.999,
                        mvp_missing=tuple(missing),mvp_coverage=coverage,mvp_aggro=aggro if r=="TANK" else None,
                        mvp_individual=individual,mvp_parts=points,
                        mvp_heal_low=h["mvp_heal_low"],mvp_heal_high=h["mvp_heal_high"]))
    ordered=sorted(out,key=lambda v:(v["mvp_score"] is None,-(v["mvp_score"] or 0),v["deaths"],v["name"]))
    for i,v in enumerate(ordered,1):v["mvp_rank"]=i if v["mvp_score"] is not None else None
    return ordered if limit is None else ordered[:limit]
def heal_values(s,duration):
    if s["heal"]<=0:return None,None
    if s["heal_checked"]!=s["heal"] or not 0<=s["effective_heal"]<=s["heal_checked"]:return None,None
    return s["effective_heal"]/duration,100*(s["heal"]-s["effective_heal"])/s["heal"]
def heal_sample(s):
    """Confirmed portion only, never extrapolate it into total effective HPS."""
    raw,checked,useful=s["heal"],s["heal_checked"],s["effective_heal"]
    if not 0<checked<=raw or not 0<=useful<=checked:return None,None
    return 100*(checked-useful)/checked,100*checked/raw

def amount(x):
    v=hx(x)
    return (v>>16)+((v&255)*65536 if v&0x4000 else 0)

# Tiny original job-inspired pixel sprites; drawn from a 24 x 26 pixel grid.
# No game assets, memory reads, or external image downloads.
PIXEL_JOBS={
    "WAIT":("#62638d","#d3c4ff","#8d573b","cap","none","coat"),
    "PLD":("#486a8f","#dcecff","#eacb8c","helmet","swordshield","plate"),
    "WAR":("#9b493c","#f2aa66","#584031","horns","axe","plate"),
    "DRK":("#302d45","#b85083","#171826","darkhelm","greatsword","plate"),
    "GNB":("#374a68","#c8c0a3","#bda26f","cap","gunblade","coat"),
    "WHM":("#e2e8e5","#d45c73","#d3b49b","hood","staff","robe"),
    "SCH":("#375c4d","#dbc680","#8a522e","glasses","book","coat"),
    "AST":("#4e3b78","#f0c65e","#bb835c","tiara","globe","robe"),
    "SGE":("#426b9a","#c8f6ff","#8d9cb8","visor","noulith","coat"),
    "MNK":("#c38537","#ffe4a0","#533c28","band","fists","coat"),
    "DRG":("#454578","#ae8eea","#283049","dragon","spear","plate"),
    "NIN":("#263743","#8ab4a5","#323244","mask","daggers","coat"),
    "SAM":("#8e3947","#e8e1c9","#332431","straw","katana","robe"),
    "RPR":("#283a46","#8de8d0","#342738","hood","scythe","coat"),
    "VPR":("#435f46","#d9d3a6","#b98c67","band","twinblade","coat"),
    "BRD":("#426d47","#e9ce76","#b57547","feather","bow","coat"),
    "MCH":("#325d70","#e6bb73","#a47558","goggles","gun","coat"),
    "DNC":("#954d73","#fcc498","#65415d","tiara","chakram","robe"),
    "BLM":("#3d3158","#d2a3f1","#19191e","magehat","staff","robe"),
    "SMN":("#527b49","#e2d772","#b9a468","summon","book","coat"),
    "RDM":("#9a3547","#eee4dc","#7d402f","redhat","rapier","coat"),
    "PCT":("#557ba2","#ef96c1","#b88b60","beret","brush","coat"),
    "BLU":("#35599a","#e9c764","#594478","mask","staff","robe"),
    "CRP":("#986d45","#e9c28a","#68472b","band","saw","apron"),
    "BSM":("#555963","#e1a15e","#453126","band","hammer","apron"),
    "ARM":("#50677b","#bdc9ca","#59403a","goggles","tongs","apron"),
    "GSM":("#a28550","#f2da8a","#4a3435","glasses","pliers","apron"),
    "LTW":("#79513b","#cab68c","#75513c","cap","knife","apron"),
    "WVR":("#80517f","#eac6c3","#7e4f43","beret","needle","apron"),
    "ALC":("#4e8575","#c9e6d3","#725139","glasses","flask","coat"),
    "CUL":("#ded9cc","#bd544f","#775243","chef","pan","apron"),
    "MIN":("#6f6470","#d9a14b","#503c36","miner","pickaxe","coat"),
    "BTN":("#55794c","#d5c88c","#805b3b","straw","hatchet","coat"),
    "FSH":("#4e7e9b","#e2d4a9","#7b5136","cap","rod","coat"),
}
CLASS_SPRITES={"GLA":"PLD","PGL":"MNK","MRD":"WAR","LNC":"DRG","ARC":"BRD","CNJ":"WHM","THM":"BLM","ACN":"SMN","ROG":"NIN"}
PIXEL_CACHE={}
def pixel_sprite(job):
    """Original 32×36 SNES/JRPG-inspired chibi sprites, in three-quarter battle poses."""
    job=CLASS_SPRITES.get(job,job)
    if job in PIXEL_CACHE:return PIXEL_CACHE[job]
    armor,trim,hair,head,weapon,body=PIXEL_JOBS.get(job,("#5b657a","#c6bb98","#684b3d","cap","swordshield","coat"))
    edge="#191b2a"; skin="#e9b18a"; skinshade="#ba775c"; skinlight="#ffe0ad"
    steel="#8eabbc"; steelhi="#e0eaf0"; steeldark="#4d617a"
    def shade(c,k):
        v=[int(c[i:i+2],16) for i in (1,3,5)]
        return "#"+"".join(f"{min(255,max(0,int(n*k))):02x}" for n in v)
    low=shade(armor,.57);mid=shade(armor,.83);high=shade(armor,1.30)
    trimlow=shade(trim,.61);trimhi=shade(trim,1.22);hairlow=shade(hair,.58);hairhi=shade(hair,1.38)
    p={}
    def point(x,y,c):
        if 0<=x<32 and 0<=y<36:p[x,y]=c
    def box(x,y,w,h,c):
        for yy in range(y,y+h):
            for xx in range(x,x+w):point(xx,yy,c)
    def line(x1,y1,x2,y2,c,width=1):
        steps=max(abs(x2-x1),abs(y2-y1),1)
        for k in range(steps+1):box(round(x1+(x2-x1)*k/steps),round(y1+(y2-y1)*k/steps),width,width,c)
    def poly(verts,c):
        # Pixel centers, even-odd fill. Edges remain square rather than anti-aliased.
        xmin,xmax=min(x for x,y in verts),max(x for x,y in verts)
        ymin,ymax=min(y for x,y in verts),max(y for x,y in verts)
        for y in range(ymin,ymax+1):
            for x in range(xmin,xmax+1):
                inside=False;j=len(verts)-1
                for i,(xi,yi) in enumerate(verts):
                    xj,yj=verts[j]
                    if ((yi>y+.5)!=(yj>y+.5)) and x+.5<(xj-xi)*(y+.5-yi)/(yj-yi)+xi:inside=not inside
                    j=i
                if inside:point(x,y,c)
        for i,(x,y) in enumerate(verts):
            nx,ny=verts[(i+1)%len(verts)];line(x,y,nx,ny,c)

    # Cloak silhouette and asymmetrical legs. Far leg is darker and set back.
    if body in ("robe","coat") or job in ("DRK","PLD","DRG"):
        poly([(11,15),(21,15),(24,26),(22,32),(8,31),(6,26)],edge)
        poly([(12,17),(20,17),(22,26),(20,30),(9,29),(8,25)],low)
        poly([(11,18),(14,18),(13,28),(9,29),(9,25)],mid)
        line(20,25,19,29,trimlow)
    poly([(12,25),(18,25),(18,29),(16,33),(10,33),(10,30)],edge)
    poly([(13,26),(17,26),(17,29),(15,31),(11,31),(12,29)],low)
    poly([(18,25),(23,25),(24,30),(22,34),(17,34),(17,30)],edge)
    poly([(19,26),(22,26),(23,30),(21,32),(18,32),(19,29)],armor)
    poly([(10,30),(15,30),(16,33),(14,34),(9,34),(8,33),(8,32)],edge)
    box(10,31,5,2,mid);box(9,33,5,1,steeldark);point(12,31,high)
    poly([(18,30),(23,30),(25,32),(24,34),(17,34),(17,32)],edge)
    box(19,31,4,2,armor);box(18,33,6,1,steeldark);point(23,32,high)
    if body=="plate":
        line(13,27,12,30,trimlow,2);line(21,27,21,30,trim,2)
    # Back arm, body tunic, sleeves, waist.
    poly([(10,15),(14,15),(15,21),(11,25),(8,23),(8,19)],edge)
    poly([(10,16),(13,16),(13,21),(10,23),(9,22),(9,19)],mid)
    box(8,22,3,2,skinshade)
    poly([(12,14),(20,14),(23,16),(24,22),(23,27),(12,28),(10,24),(10,18)],edge)
    poly([(12,15),(20,15),(22,17),(23,22),(22,25),(12,26),(11,23),(11,18)],armor)
    poly([(12,16),(15,16),(15,24),(12,25),(11,22),(11,18)],low)
    poly([(17,16),(21,16),(22,18),(21,21),(16,21),(15,18)],high)
    if body=="plate":
        poly([(8,16),(10,14),(14,14),(16,17),(14,20),(9,20)],edge)
        poly([(10,15),(13,15),(14,17),(12,19),(9,18)],mid)
        line(10,15,12,15,trim);point(13,16,trimhi)
        poly([(16,16),(21,15),(24,17),(22,20),(17,21),(15,19)],edge)
        poly([(17,17),(21,16),(23,17),(21,19),(17,20)],armor)
        line(17,17,21,16,high);line(21,17,22,18,trim)
        line(15,21,18,23,trimlow);line(18,23,21,21,trim);point(19,20,trimhi)
        poly([(14,24),(22,24),(23,27),(18,29),(13,27)],edge)
        poly([(15,25),(21,25),(22,26),(18,27),(14,26)],mid)
        line(15,25,20,25,trim)
    elif body=="robe":
        poly([(12,17),(16,18),(15,24),(13,29),(11,29),(11,24)],trimlow)
        line(14,17,13,25,trim,2);line(20,17,21,26,trim)
        line(12,27,21,27,high)
        if job=="WHM":
            for y in (18,21,24):box(12,y,2,1,trim)
        if job=="SAM":
            box(13,21,9,2,trim);line(15,24,17,27,high)
        if job=="DNC":
            box(15,20,6,2,skin);point(14,19,trimhi);point(21,20,trimhi)
    else:
        line(15,17,15,24,trim,2);line(21,17,20,24,trimlow)
        line(17,18,19,18,trimhi);point(17,23,trimhi)
        box(13,24,8,2,low)
        if job=="MCH":box(15,23,3,2,trim);box(19,23,3,2,trimlow)
        if job=="NIN":line(16,16,21,20,trimlow,2)
    if body=="apron":
        poly([(15,17),(20,17),(22,26),(21,30),(12,29),(13,23)],edge)
        poly([(16,18),(19,18),(21,26),(20,29),(13,28),(14,23)],trimlow)
        line(16,19,15,27,trim);box(17,24,3,3,trim);point(18,24,trimhi)
    box(12,25,10,2,edge);box(13,25,8,1,trimlow);box(17,25,3,2,trim);point(18,25,trimhi)
    # Front arm, elbow and glove, naturally angled towards the weapon.
    poly([(21,16),(24,16),(25,19),(24,22),(27,23),(27,26),(24,27),(21,25),(20,21)],edge)
    poly([(22,17),(23,17),(24,19),(23,22),(25,24),(24,25),(22,23),(21,20)],high)
    box(24,23,2,2,low);box(25,24,2,2,skinshade);point(26,24,skinlight)
    if body=="plate":line(22,18,24,19,trim);box(24,23,2,1,trim)
    # Hair and face in 3/4 view: lit front, shaded temple and distinct ear/nose.
    poly([(11,5),(14,3),(20,3),(23,6),(24,9),(24,13),(21,16),(15,16),(11,13),(10,9)],edge)
    poly([(12,6),(14,4),(20,4),(22,6),(23,9),(22,13),(20,15),(15,15),(12,12),(11,9)],hairlow)
    poly([(13,7),(15,5),(21,6),(23,9),(23,12),(21,14),(19,15),(15,14),(13,12)],skin)
    poly([(13,8),(15,8),(16,13),(15,14),(12,12),(12,10)],skinshade)
    box(12,10,2,3,skin);point(12,11,skinlight)
    poly([(16,8),(22,8),(23,11),(22,12),(19,13),(17,12)],skinlight)
    point(18,10,edge);point(21,10,edge);point(18,9,hairlow);point(21,9,hairlow)
    point(23,11,skinshade);box(20,13,2,1,skinshade);point(21,13,"#965a54")
    # Layered hair clusters make individual head shapes instead of single squares.
    poly([(11,8),(11,5),(14,3),(20,3),(23,5),(24,8),(20,9),(20,6),(16,8),(14,10),(12,10)],hairlow)
    poly([(12,6),(14,4),(19,4),(22,6),(20,7),(17,6),(15,8),(13,8)],hair)
    line(14,5,18,4,hairhi);line(14,6,13,8,hairhi);box(17,5,3,1,hairhi)
    point(19,7,hair);point(12,9,hair)
    # Distinctive headgear, with highlights and deep shadows.
    if head in ("helmet","darkhelm","dragon","horns"):
        poly([(10,9),(9,6),(12,3),(16,2),(21,3),(24,5),(25,10),(24,13),(21,15),(12,13)],edge)
        poly([(11,8),(11,5),(14,4),(16,3),(20,4),(23,5),(24,9),(22,12),(13,12)],low)
        poly([(12,5),(15,3),(19,3),(22,5),(20,7),(13,8)],armor)
        line(14,4,18,3,high);line(20,4,22,6,high)
        if head=="darkhelm":
            poly([(10,8),(8,3),(9,1),(12,5),(15,7),(22,7),(25,3),(27,2),(25,9),(22,12),(15,12)],edge)
            poly([(11,7),(10,3),(12,5),(14,7),(22,7),(25,4),(24,8),(22,10),(14,10)],mid)
            line(11,5,14,7,trimlow);line(23,7,25,4,trimlow);line(14,9,22,8,high)
            box(16,10,7,3,edge);point(18,10,"#fb688e");point(21,10,"#fb688e");box(18,13,3,1,trimlow)
        elif head=="dragon":
            poly([(10,8),(7,4),(8,2),(12,5),(16,5),(18,1),(20,4),(24,5),(27,3),(25,9),(21,11),(14,11)],edge)
            line(11,6,9,4,trim);line(16,5,18,2,trim);line(23,6,26,4,trim)
            box(16,9,7,3,shade(armor,.35));point(18,10,trimhi);point(21,10,trimhi)
        elif head=="horns":
            poly([(11,7),(8,6),(5,3),(5,2),(9,4),(12,5)],trimlow)
            line(6,3,10,5,trimhi)
            poly([(22,5),(26,4),(28,2),(28,5),(25,8),(22,8)],trimlow);line(25,5,27,3,trimhi)
            box(14,8,9,2,edge);box(16,9,6,3,skin)
            point(18,10,edge);point(21,10,edge)
        else:
            box(14,8,9,2,trimlow);line(14,8,22,8,trimhi)
            box(16,10,6,3,skin);point(18,10,edge);point(21,10,edge)
    elif head=="miner":
        poly([(8,9),(9,5),(12,3),(20,2),(24,4),(25,8),(28,9),(26,11),(9,11)],edge)
        poly([(10,8),(11,5),(15,3),(20,3),(23,5),(24,8),(26,9),(10,9)],trim)
        line(12,5,20,3,trimhi);line(9,9,26,9,trimlow);box(20,5,5,4,edge);box(21,6,3,2,"#fff3ba");point(22,6,"#ffffff")
    elif head=="chef":
        poly([(10,8),(9,5),(11,2),(15,1),(18,3),(21,1),(25,3),(26,6),(23,9),(12,9)],edge)
        poly([(11,7),(10,5),(12,3),(15,2),(18,4),(21,2),(24,3),(25,6),(23,8),(12,8)],"#efebe0")
        line(12,7,23,7,"#adb3b4");line(12,5,14,3,"#ffffff");line(20,4,22,3,"#ffffff")
    elif head=="hood":
        poly([(9,14),(9,8),(11,4),(15,2),(21,3),(25,7),(25,14),(21,18),(12,17)],edge)
        poly([(10,13),(10,8),(12,5),(15,3),(21,4),(24,7),(24,14),(21,16),(12,16)],armor)
        line(12,5,15,3,high);line(15,4,21,5,trim);line(12,7,12,13,trimlow)
        poly([(15,7),(20,6),(23,8),(23,12),(20,15),(16,14),(14,11)],low)
        poly([(16,8),(21,7),(23,9),(22,12),(20,13),(16,12)],skin);point(18,10,edge);point(21,10,edge);point(22,11,skinlight)
    elif head=="straw":
        poly([(7,8),(10,6),(12,3),(17,2),(21,3),(24,6),(28,8),(27,10),(10,10),(7,9)],edge)
        poly([(8,8),(12,6),(13,4),(17,3),(21,4),(23,6),(27,8),(26,9),(10,9)],"#c59a53")
        line(9,8,26,8,"#ffe0a0");line(12,6,23,6,"#8d643b");line(14,4,18,3,"#f3cc7a")
        point(15,5,"#f3cc7a");point(19,5,"#f3cc7a");point(22,7,"#e4bc6c")
    elif head in ("magehat","redhat"):
        poly([(7,9),(11,7),(13,4),(14,1),(18,0),(21,2),(22,6),(27,8),(28,10),(21,11),(9,11)],edge)
        poly([(8,9),(12,7),(14,4),(15,2),(18,1),(20,3),(21,6),(26,8),(26,9),(20,10),(10,10)],armor)
        poly([(14,5),(15,2),(18,1),(19,3),(18,6),(13,7)],high)
        line(12,7,22,7,trimlow);line(11,8,24,8,trim);point(17,7,trimhi)
        if head=="redhat":
            poly([(21,6),(22,3),(25,0),(26,0),(25,4),(23,7)],skinlight)
            line(22,5,25,1,steelhi)
        else:
            box(15,10,8,4,edge);point(18,11,"#ffe27c");point(21,11,"#ffe27c")
    elif head in ("cap","beret","feather"):
        poly([(10,7),(11,4),(15,2),(21,3),(24,5),(24,7),(27,8),(25,9),(11,9)],edge)
        poly([(11,7),(12,4),(15,3),(20,3),(23,5),(23,7),(25,8),(12,8)],armor)
        line(13,4,19,3,high);line(12,7,23,7,trim)
        if head=="feather":poly([(21,6),(22,2),(26,0),(27,1),(25,4),(23,7)],trimhi);line(23,5,26,1,trimlow)
        if head=="beret":box(16,1,3,2,trim);point(17,1,trimhi)
    elif head in ("glasses","goggles","visor"):
        if head=="goggles":
            box(14,5,9,2,edge);box(15,5,3,2,trim);box(19,5,3,2,trim);point(16,5,steelhi);point(20,5,steelhi)
        else:
            line(14,9,23,9,edge);box(16,9,3,2,edge);box(20,9,3,2,edge);point(17,10,trimhi);point(21,10,trimhi)
        if head=="visor":box(14,8,10,2,trim);line(16,8,22,8,trimhi)
    elif head=="mask":
        box(14,11,9,4,low);line(15,11,22,11,trim);line(15,13,21,13,mid)
        line(14,9,23,9,edge);point(18,10,trimhi);point(21,10,trimhi)
    elif head in ("band","tiara","summon"):
        line(11,7,23,7,trimlow,2);line(13,7,22,7,trim);point(19,7,trimhi)
        if head=="tiara":poly([(16,7),(17,4),(19,6),(21,3),(22,7)],trimhi);point(20,6,"#f4aad2")
        if head=="summon":poly([(16,6),(16,3),(18,0),(20,1),(19,5),(18,7)],trimlow);line(18,2,17,5,trimhi)
        if head=="band":line(11,8,6,12,trimlow,2);line(10,8,7,10,trim)
    # Weapons use separate dark outlines, midtones, polished-edge pixels.
    if weapon in ("swordshield","greatsword","gunblade","katana","rapier"):
        if weapon=="greatsword":
            poly([(26,27),(25,22),(27,4),(30,1),(31,4),(30,22),(29,27)],edge)
            poly([(27,22),(28,5),(30,3),(30,21),(28,24)],steeldark)
            line(29,5,28,21,steel);line(30,5,30,20,steelhi)
            line(28,9,28,19,trimlow);box(24,23,7,2,edge);box(25,23,5,1,trim)
            box(26,25,2,5,edge);point(26,29,trimhi)
        elif weapon=="katana":
            line(25,25,28,19,edge,2);line(28,19,30,6,edge,2)
            line(28,18,30,7,steelhi);line(27,22,28,18,steel);box(24,22,6,2,edge);box(25,22,4,1,trim);box(25,24,2,3,hairlow)
        elif weapon=="rapier":
            line(25,24,30,6,steeldark,2);line(26,23,30,6,steelhi)
            poly([(23,23),(27,21),(29,23),(27,26),(24,26)],trimlow);line(24,23,27,22,trimhi);box(25,25,2,3,edge)
        else:
            poly([(26,25),(25,22),(27,7),(29,4),(31,7),(29,23),(28,25)],edge)
            poly([(27,22),(28,7),(29,6),(30,8),(28,22)],steel)
            line(29,8,28,22,steelhi);box(24,22,7,2,edge);box(25,22,5,1,trim)
            box(26,24,2,5,edge)
            if weapon=="gunblade":
                box(25,15,5,6,edge);box(26,15,3,5,steeldark);box(26,16,3,1,steelhi);point(29,20,trim)
            if weapon=="swordshield":
                poly([(3,15),(7,14),(12,16),(11,23),(8,27),(5,25),(3,21)],edge)
                poly([(4,16),(7,15),(11,17),(10,22),(8,25),(6,24),(4,20)],trimlow)
                poly([(5,17),(8,16),(10,17),(9,23),(7,24),(5,20)],armor)
                line(7,17,7,23,trimhi);line(5,20,9,20,trim);point(7,19,steelhi)
    elif weapon=="pickaxe":
        line(25,29,28,8,edge,3);line(26,28,29,9,hairhi)
        poly([(20,7),(23,4),(27,3),(31,5),(31,7),(27,6),(24,7),(22,10)],edge)
        line(21,7,24,5,steel);line(24,5,27,4,steelhi);line(27,4,30,6,steel)
    elif weapon=="hatchet":
        line(25,29,28,11,edge,3);line(26,28,29,12,hairhi)
        poly([(24,9),(28,7),(31,8),(31,13),(27,16),(24,14)],edge)
        poly([(25,10),(28,8),(30,9),(30,12),(27,14),(25,13)],steel);line(30,9,30,12,steelhi)
    elif weapon=="rod":
        line(25,27,24,17,edge,2);line(24,17,26,4,hairlow);line(26,4,28,1,trimhi)
        line(28,1,31,9,"#dce8f0");line(31,9,31,19,"#a4d5e5");point(31,20,"#ff9376")
        box(24,21,3,3,edge);box(25,22,1,1,steelhi)
    elif weapon=="saw":
        poly([(23,23),(24,18),(29,10),(31,11),(29,20),(26,25)],edge)
        line(25,21,30,12,steel,2);line(26,21,31,12,steelhi)
        for x,y in ((27,19),(28,17),(29,15),(30,13)):point(x,y,edge)
        box(23,22,4,5,hairlow);box(24,23,2,2,hairhi)
    elif weapon=="hammer":
        line(25,29,27,13,edge,3);line(26,28,28,14,hairhi)
        poly([(23,9),(26,7),(31,8),(31,13),(27,14),(23,12)],edge);box(24,9,6,3,steel);line(24,9,29,9,steelhi)
    elif weapon in ("tongs","pliers"):
        line(25,28,27,17,edge,2);line(27,17,24,10,steeldark,2);line(27,17,31,10,steel,2)
        point(24,10,steelhi);point(31,10,steelhi);point(27,17,trimhi)
        if weapon=="pliers":line(25,23,24,28,trimlow,2);line(27,23,29,28,trimhi,2)
    elif weapon=="knife":
        line(25,26,27,19,edge,2);poly([(26,19),(29,9),(31,8),(31,14),(28,20)],edge)
        line(28,18,30,10,steelhi);box(25,22,2,3,hairhi)
    elif weapon=="needle":
        line(25,25,30,10,edge,2);line(26,24,30,11,steelhi)
        poly([(24,23),(28,22),(31,24),(30,29),(25,30),(23,27)],edge);box(25,24,5,4,trimlow);line(25,25,29,25,trimhi)
    elif weapon=="flask":
        box(26,14,3,4,edge);box(27,15,1,3,steelhi)
        poly([(26,18),(29,18),(31,22),(31,26),(24,26),(23,23)],edge)
        poly([(26,19),(29,19),(30,22),(30,25),(25,25),(24,23)],"#84cbbb")
        box(25,23,5,2,"#7cbb67");point(26,21,"#e3ffee")
    elif weapon=="pan":
        line(25,26,29,19,edge,3);line(26,25,30,19,hairhi)
        poly([(24,15),(27,12),(31,13),(31,18),(28,20),(24,18)],edge)
        poly([(25,15),(28,13),(30,14),(30,17),(28,19),(25,17)],"#4e5368")
        line(25,15,30,14,steelhi);point(27,16,"#dfa16a")
    elif weapon=="axe":
        line(25,29,28,7,edge,3);line(26,28,29,8,hairhi)
        poly([(24,6),(27,4),(31,5),(31,11),(28,14),(24,12)],edge)
        poly([(25,7),(28,5),(30,6),(30,10),(28,12),(25,11)],steel)
        line(29,6,30,10,steelhi);box(25,9,3,2,steeldark);point(26,9,trimhi)
    elif weapon in ("staff","spear","scythe","brush"):
        line(26,32,28,6,edge,2);line(27,30,29,7,hairhi)
        if weapon=="staff":
            poly([(25,5),(28,2),(30,4),(31,7),(29,10),(26,9),(24,7)],edge)
            poly([(26,5),(28,3),(30,5),(30,7),(28,9),(26,8),(25,7)],trimlow)
            box(27,5,2,2,trim);point(27,4,trimhi);point(28,6,steelhi)
        elif weapon=="spear":
            poly([(28,1),(31,5),(29,10),(27,8),(26,5)],edge)
            poly([(28,2),(30,5),(29,8),(27,5)],steel);line(28,3,28,7,steelhi)
        elif weapon=="scythe":
            poly([(28,6),(25,2),(20,1),(16,3),(14,7),(17,5),(22,5),(26,8),(28,10)],edge)
            poly([(27,5),(24,3),(20,2),(17,3),(16,5),(21,4),(26,7)],steel);line(17,3,20,2,steelhi);line(24,3,26,5,trim)
        else:
            poly([(25,3),(27,1),(30,1),(31,4),(30,8),(26,9),(25,7)],edge)
            poly([(26,3),(28,2),(30,2),(30,5),(29,7),(26,7)],"#e999c6");line(26,3,29,2,"#f6c6e5");box(26,7,4,2,steel)
    elif weapon=="book":
        poly([(23,18),(26,17),(29,18),(31,17),(31,23),(28,25),(25,24),(23,25)],edge)
        poly([(24,19),(26,18),(28,19),(28,23),(25,22),(24,23)],"#ecdfaa")
        poly([(28,19),(30,18),(30,23),(28,24)],trimlow);line(25,20,27,20,hairlow);point(29,20,trimhi)
    elif weapon=="globe":
        poly([(25,7),(28,6),(31,8),(31,12),(28,14),(25,13),(23,10)],edge)
        poly([(26,8),(28,7),(30,9),(30,12),(28,13),(25,12),(24,10)],trimlow)
        box(26,9,3,3,armor);point(27,9,trimhi);point(29,11,steelhi);point(23,7,trimhi);point(31,15,trimhi)
        line(25,14,26,19,trim)
    elif weapon=="noulith":
        for x,y in ((3,7),(4,18),(27,5),(28,18)):
            poly([(x+1,y),(x+3,y+1),(x+3,y+5),(x+1,y+8),(x,y+5),(x,y+2)],edge)
            line(x+1,y+1,x+1,y+6,steelhi);point(x+2,y+2,trim)
    elif weapon=="fists":
        for x,y in ((4,19),(25,22)):
            poly([(x,y+1),(x+2,y),(x+5,y+1),(x+6,y+4),(x+4,y+6),(x+1,y+5)],edge)
            box(x+1,y+2,4,3,trimlow);line(x+2,y+1,x+4,y+1,trimhi);point(x+2,y+3,steelhi);point(x+4,y+3,steelhi)
    elif weapon in ("daggers","twinblade"):
        for x,y,endx,endy in ((6,24,3,13),(26,25,30,13)):
            line(x,y,endx,endy,edge,3);line(x,y-2,endx,endy,steel);line(x+1,y-2,endx+1,endy,steelhi)
            box(x-1,y-1,4,2,trimlow);box(x,y+1,2,2,edge)
        if weapon=="twinblade":line(4,17,3,9,trimhi);line(29,17,30,9,trimhi)
    elif weapon=="bow":
        line(27,5,31,11,edge,2);line(31,11,31,18,edge);line(31,18,26,26,edge,2)
        line(27,6,30,11,trim);line(30,11,30,18,trim);line(30,18,26,25,trim)
        line(27,6,26,25,steelhi);line(24,16,30,12,steel)
        point(29,12,trimhi)
    elif weapon=="gun":
        poly([(23,19),(26,17),(31,17),(31,20),(27,21),(27,26),(24,26),(24,22),(22,22)],edge)
        box(25,18,6,2,steeldark);line(25,18,30,18,steelhi);box(24,21,2,4,hairlow);point(29,20,trim)
    elif weapon=="chakram":
        for x,y in ((3,18),(25,20)):
            poly([(x+1,y),(x+4,y),(x+6,y+2),(x+6,y+5),(x+4,y+7),(x+1,y+7),(x,y+5),(x,y+2)],edge)
            line(x+1,y+1,x+4,y+1,trimhi);line(x+5,y+2,x+5,y+5,trim);line(x+1,y+6,x+4,y+6,trimlow);line(x+1,y+2,x+1,y+5,trim);box(x+2,y+2,3,3,"#22232f");point(x+3,y+3,skinlight)
    PIXEL_CACHE[job]=p
    return p

WAIT_PIXEL_CACHE={}
def waiting_pixels(phase):
    # Same 32x36 base art as job avatars; only the near boot bends/lifts.
    phase=int(phase)%4
    if phase in WAIT_PIXEL_CACHE:return WAIT_PIXEL_CACHE[phase]
    pix={}
    for (x,y),color in pixel_sprite("WAIT").items():
        if x>=17 and y>=30:
            if phase==1:y-=2
            elif phase==2:y-=3;x+=1
        pix[x,y]=color
    if phase==3:
        # A tiny impact accent, not an entire sprite bob.
        for x,y in ((26,32),(27,31),(28,34),(29,34)):pix[x,y]="#d3c4ff"
    WAIT_PIXEL_CACHE[phase]=pix
    return pix

def draw_waiting_sprite(canvas,phase,ox,oy,scale=2,tag="waiting_sprite"):
    canvas.delete(tag)
    art=waiting_sprite(canvas,phase)
    if art:
        if scale==1:
            # Keep the small variant alive and reuse its four transparent frames.
            small=canvas.__dict__.setdefault("_luciole_wait_small_frames",{})
            if phase not in small:small[phase]=art.subsample(2,2)
            art=small[phase]
        canvas.create_image(ox+16*scale,oy+18*scale,image=art,tags=(tag,))
        return
    rows=collections.defaultdict(dict)
    for (x,y),color in waiting_pixels(phase).items():rows[y][x]=color
    for y,line in rows.items():
        xs=sorted(line);a=last=xs[0];col=line[a]
        def run(x0,x1,color):
            canvas.create_rectangle(ox+x0*scale,oy+y*scale,ox+(x1+1)*scale,oy+(y+1)*scale,fill=color,outline="",tags=(tag,))
        for x in xs[1:]:
            if x!=last+1 or line[x]!=col:
                run(a,last,col);a=x;col=line[x]
            last=x
        run(a,last,col)

class AvatarState:
    def __init__(self):
        self.local="";self.name="";self.job=0;self.level=None;self.craft_stats=None;self.hp=0;self.maxhp=0
        self.dead=False;self.anim="idle";self.anim_until=0.0;self.anim_start=0.0;self.number=0;self.death_time=0
        self.shield=None;self.effects={}
    def active_effects(self,now):
        return {k:t for k,t in self.effects.items() if 0<=now-t<FX_LENGTH[k]} if not self.dead else {}
    def react(self,kind,t,value=0):
        now=time.time()
        # Never replay old packets; status effects do not interrupt body poses.
        if not -1<=now-t<=2.0:return
        if kind in FX_LENGTH:
            if not self.dead and now-self.effects.get(kind,-100)>.30:self.effects[kind]=now
            return
        if self.dead and kind!="ko":return
        priorities={"idle":0,"attack":1,"heal":2,"hit":3,"heavy":4,"revive":5,"ko":6}
        if kind=="ko":self.effects.clear()
        if now<self.anim_until and priorities.get(kind,0)<priorities.get(self.anim,0) and not (kind=="heal" and self.anim in ("hit","heavy") and now-self.anim_start>=.20):return
        if kind==self.anim and now<self.anim_until:return
        self.anim=kind;self.anim_start=now;self.number=value
        self.anim_until=now+ANIMATION_LENGTH.get(kind,.35)
    def observe_shield(self,value,t):
        if value is None or not 0<=value<=100:return
        previous=self.shield;self.shield=value
        if previous is not None and value>previous:self.react("shield",t)
    def observe_status(self,event,previous,t):
        kind=status_fx(event.effect)
        if not kind or event.duration<=0:return
        # Same status snapshots are not fresh applications. A meaningful
        # extension, or a new source/status, is a refresh.
        if previous is not None and event.t/1000+event.duration<=previous.t/1000+previous.duration+1.5:return
        self.react(kind,t)
    def health(self,hp,mx,t):
        try:hp=int(hp);mx=int(mx)
        except (ValueError,TypeError):return
        if mx<=0:return
        was=self.dead;self.hp=max(0,min(hp,mx));self.maxhp=mx
        if self.hp==0:
            self.dead=True;self.effects.clear();self.shield=None
        elif not was or t>self.death_time+.3:
            self.dead=False
            if was:self.anim_until=0;self.react("revive",t)
def draw_avatar(canvas,avatar,now,compact,offset_y=0,gender="m"):
    canvas.delete("avatar")
    if not avatar:return
    job=JOBS.get(avatar.job,"?")
    mode="ko" if avatar.dead else avatar.anim if now<avatar.anim_until else "idle"
    elapsed=max(0,now-avatar.anim_start)
    pix=pixel_sprite(job);scale=1.5 if compact else 2;ox=10;oy=4+offset_y
    pose,dx,dy,_,_=combat_motion(job,mode,elapsed,now)
    def rect(x,y,w,h,col):
        canvas.create_rectangle(round(ox+x*scale),round(oy+y*scale),round(ox+(x+w)*scale),round(oy+(y+h)*scale),fill=col,outline="",tags=("avatar",))
    size=48 if compact else 60
    art=avatar_sprite(canvas,job,gender,size,pose)
    if art:
        canvas.create_image((34 if compact else 41)+dx,oy+size/2+dy,image=art,tags=("avatar",))
    else:
        # Draw contiguous horizontal pixels together for a crisp, low-overhead sprite.
        rows=collections.defaultdict(dict)
        for (x,y),col in pix.items():
            if mode=="ko":x,y=34-y,15+x//2
            if mode in ("hit","heavy") and elapsed<.14 and col not in ("#10131f","#222b3c"):
                col="#ff9d9a" if mode=="heavy" else "#e48a86"
            rows[y+dy][x+dx]=col
        for yy,line in rows.items():
            xs=sorted(line);a=last=xs[0];col=line[a]
            for x in xs[1:]:
                if x!=last+1 or line[x]!=col:
                    rect(a,yy,last-a+1,1,col);a=x;col=line[x]
                last=x
            rect(a,yy,last-a+1,1,col)
    combat_fx(canvas,job,mode,elapsed,now,34 if compact else 41,oy+size/2,size,avatar.active_effects(now))
    hp=avatar.hp;mx=avatar.maxhp
    bar_y=(57 if compact else 73)+offset_y
    canvas.create_rectangle(12,bar_y,61 if compact else 74,bar_y+4,fill="#283344",outline="",tags=("avatar",))
    ratio=hp/mx if mx else 0
    color="#ed6f79" if ratio<=.30 else "#70d49f"
    if ratio>0:canvas.create_rectangle(13,bar_y,13+(48 if compact else 61)*ratio,bar_y+4,fill=color,outline="",tags=("avatar",))
    if not avatar.dead and avatar.shield:
        shield_width=(48 if compact else 61)*min(100,avatar.shield)/100
        canvas.create_rectangle(13,bar_y-3,13+shield_width,bar_y-1,fill="#86ddff",outline="",tags=("avatar",))
    if mx and 0<ratio<=.30 and int(now*4)%2:
        rect(1,1,2,2,"#ed6f79")
    canvas.create_text(34 if compact else 41,bar_y+9,text=job,fill="#c9b8ff",font=("Segoe UI",7,"bold"),tags=("avatar",))

@dataclass
class Session:
    zone_id: str
    zone: str
    start: float
    end: float=0
    party: set=field(default_factory=set)
    active: set=field(default_factory=set)
    local_id: str=""
    names: dict=field(default_factory=dict)
    jobs: dict=field(default_factory=dict)
    owners: dict=field(default_factory=dict)
    pet_names: dict=field(default_factory=dict)
    pet_types: dict=field(default_factory=dict)
    pet_events: list=field(default_factory=list)
    pet_skill_events: list=field(default_factory=list)
    skill_events: list=field(default_factory=list)
    victory: float=0
    events: list=field(default_factory=list)
    official: list=field(default_factory=list)
    hostile: list=field(default_factory=list)
    activity: dict=field(default_factory=lambda:collections.defaultdict(list))
    last: float=0
    history_id: str=field(default_factory=lambda:uuid.uuid4().hex)
    full_stats: dict=field(default_factory=lambda:collections.defaultdict(collections.Counter))
    full_meta: dict=field(default_factory=dict)
    full_skills: dict=field(default_factory=lambda:collections.defaultdict(lambda:collections.defaultdict(collections.Counter)))
    full_start: float=0
    full_last: float=0
    history_dirty: bool=False
    duty_id: int=0
    duty_clock: DutyDuration|None=None
    zone_segment: int=0
    timeline: TimelineCapture=field(default_factory=TimelineCapture)
    coach_actions: list=field(default_factory=list)
    coach_seen: dict=field(default_factory=dict)
    comparison_auto_sync: str="unknown"
    comparison_jobs: set=field(default_factory=set)
    comparison_levels: set=field(default_factory=set)
    coach_level: int|None=None
    coach_job_id: int=0
    @property
    def eligible(self): return bool(self.party and self.hostile)

    def add(self,t,key,stat,value):
        self.events.append((t,key,stat,value))

    def credited_source(self,actor):
        # Chocobos stay separate; all confirmed job summons contribute to
        # their owner's outgoing metrics, not their incoming damage or KOs.
        return self.owners.get(actor,actor) if self.pet_types.get(actor)=="PET" else actor

    def pet_add(self,t,actor,stat,value):
        owner=self.owners.get(actor)
        name=self.pet_names.get(actor)
        if not owner or owner not in self.active or not name:return
        key=(owner,name,self.pet_types.get(actor,"PET"))
        self.pet_events.append((t,key,stat,value))

    def windows(self):
        # Closed encounters use ACT's precise history boundaries. The still-live
        # encounter, not yet in history, is inferred only from hostile actions.
        spans=list(self.official)
        pending=[t for t in self.hostile if not spans or t>spans[-1][1]+0.5]
        if pending and (not self.end or not spans):
            events=sorted(pending); start=last=events[0]
            for t in events[1:]:
                if t-last>20:spans.append((start,last));start=t
                last=t
            spans.append((start,last))
        return spans

    def duration(self):
        return max(1,sum(max(1,e-s) for s,e in self.windows()))

    def ranked(self):
        duration=max(self.duration(),1)
        result={r:[] for r in ("DPS","TANK","HEAL")}
        stats=collections.defaultdict(collections.Counter)
        windows=self.windows()
        for t,key,stat,n in self.events:
            if any(start-0.001<=t<=end+0.001 for start,end in windows):stats[key][stat]+=n
        for key in self.party:
            s=stats[key]
            if key not in self.names:continue
            j=self.jobs.get(key,0); r=role(j);ehps,overheal=heal_values(s,duration);oh_sample,oh_coverage=heal_sample(s)
            result[r].append(dict(key=key,name=self.names[key],job=JOBS.get(j,"?"),role=r,is_local=own_player(key,self.local_id),
                dps=s["damage"]/duration,hps=s["heal"]/duration,ehps=ehps,overheal=overheal,overheal_sample=oh_sample,heal_coverage=oh_coverage,
                dtps=s["taken"]/duration,crit_pct=100*s["crit"]/s["hits"] if s["hits"] else None,
                direct_pct=100*s["direct"]/s["hits"] if s["hits"] else None,
                deaths=s["deaths"],taken=s["taken"],single=s["single"],aggro_hits=s["aggro_hits"],tankbuster_hits=s["tankbuster_hits"],
                mitigation_score=None,absorbed_hps=None,guard_checked=s["guard_checked"],guard_observed=s["guard_observed"],shield_observed=s["shield_observed"],damage=s["damage"],heal=s["heal"],received_heal=s["received_heal"]))
        for r,rows in result.items():
            if r=="DPS": rows.sort(key=lambda x:(-x["dps"],x["deaths"],x["name"]))
            elif r=="HEAL":rows.sort(key=lambda x:(-x["hps"],x["deaths"],-x["dps"],x["name"]))
            else:rows.sort(key=lambda x:(-x["single"],x["deaths"],-x["dps"],x["name"]))
        result["COMP"]=self.companion_ranked(windows,duration)
        return result

    def coach_action(self,t,job,action,sequence,level):
        if action in (7,8) or job not in JOBS or len(self.coach_actions)>=12000:return
        self.comparison_jobs.add(job)
        if level is not None:self.comparison_levels.add(level)
        key=(self.zone_segment,sequence,action)
        if key in self.coach_seen and 0<=t-self.coach_seen[key]<2:return
        self.coach_seen[key]=t
        if self.coach_job_id and self.coach_job_id!=job:
            # Do not silently combine different job sequences.
            self.coach_actions.clear();self.coach_seen.clear();self.coach_level=None
            self.coach_seen[key]=t
        self.coach_job_id=job
        if level is not None:self.coach_level=level
        self.coach_actions.append((t,action));self.history_dirty=True

    def personal_summary(self):
        """Observed own non-auto-attack damage/heal effects, not a GCD or skill score."""
        key=self.local_id
        if not key or key not in self.party or self.jobs.get(key) not in JOBS:return None
        spans=self.windows()
        if not spans:return None
        # All targets of an AOE with the same timestamp/action count only once.
        observed=sorted({(t,skill) for t,who,skill,kind,n,_ in self.skill_events
                         if who==key and isinstance(skill,int) and skill>0 and skill not in (7,8)
                         and kind in ("damage","heal") and n>0})
        count=0;gaps=[]
        for a,b in spans:
            actions=[(t,skill) for t,skill in observed if a-.001<=t<=b+.001]
            count+=len(actions)
            times=sorted({t for t,_ in actions})
            gaps.extend(y-x for x,y in zip(times,times[1:]))
        duration=self.duration()
        deaths=sum(n for t,who,stat,n in self.events if who==key and stat=="deaths" and any(a-.001<=t<=b+.001 for a,b in spans))
        summary=dict(job=JOBS[self.jobs[key]],count=count,rate=count*60/duration if duration>=30 else None,
                    longest=max(gaps) if gaps else None,gaps=sum(g>5 for g in gaps) if gaps else None,deaths=deaths)
        if self.coach_job_id==self.jobs[key] and self.coach_actions:
            stat=collections.Counter()
            for t,who,field,n in self.events:
                if who==key and any(a-.001<=t<=b+.001 for a,b in spans):stat[field]+=n
            over,coverage=heal_sample(stat)
            rotation=analyse_coach(self.coach_job_id,self.coach_level,self.duty_id,spans,self.coach_actions,
                                   dict(stat,overheal_sample=over,heal_coverage=coverage))
            if rotation:summary["rotation"]=rotation
        return summary

    def player_details(self,key):
        spans=self.windows()
        stats=collections.defaultdict(collections.Counter)
        crit=collections.Counter();hits=collections.Counter()
        for t,who,skill,kind,n,critical in (*self.skill_events,*self.pet_skill_events):
            if who!=key or not any(a-.001<=t<=b+.001 for a,b in spans):continue
            stats[skill][kind]+=n
            if critical is not None:
                hits[kind]+=1;crit[kind]+=critical
        return stats,crit,hits

    def companion_ranked(self,windows=None,duration=None):
        windows=self.windows() if windows is None else windows
        duration=max(self.duration(),1) if duration is None else duration
        # Merge re-summons of the same named companion and owner.
        stats=collections.defaultdict(collections.Counter)
        kinds={}
        for t,(owner,name,kind),stat,n in self.pet_events:
            if any(start-0.001<=t<=end+0.001 for start,end in windows):
                key=owner,name
                stats[key][stat]+=n
                if kind=="CHOCO" or key not in kinds:kinds[key]=kind
        rows=[]
        for (owner,name),v in stats.items():
            rows.append(dict(name=name,owner=self.names.get(owner,owner),job=kinds[owner,name],role="COMP",
                dps=v["damage"]/duration,hps=v["heal"]/duration,ehps=None,overheal=None,dtps=v["taken"]/duration,
                deaths=v["deaths"],taken=v["taken"],single=v["single"],damage=v["damage"],heal=v["heal"]))
        rows.sort(key=lambda x:(-x["dps"],-x["hps"],x["owner"],x["name"]))
        return rows

# Direct-only adapter: receives decoded events; never opens ACT logs or API.
def load_lab():
    path=Path(__file__).parent/"engine"/"decoder.py"
    loader=importlib.machinery.SourceFileLoader("dotty_direct_lab",str(path))
    spec=importlib.util.spec_from_loader(loader.name,loader)
    module=importlib.util.module_from_spec(spec);sys.modules[loader.name]=module
    loader.exec_module(module)
    return module
LAB=load_lab()
JOBS.update(LAB.JOBS)
def load_gathering():
    path=Path(__file__).parent/"engine"/"gathering.py"
    loader=importlib.machinery.SourceFileLoader("luciole_gather_engine",str(path))
    spec=importlib.util.spec_from_loader(loader.name,loader)
    module=importlib.util.module_from_spec(spec);sys.modules[loader.name]=module
    loader.exec_module(module)
    return module
GATHER=load_gathering()
DEVELOPER_NAME="Ozzlo"
DEVELOPER_GITHUB="https://github.com/julienlegac"
DEVELOPER_LINKS=(("GitHub",DEVELOPER_GITHUB),("X","https://x.com/Ozzlo_"),("Instagram","https://www.instagram.com/ozzlo/"))
DEUCALION_INSTALLED="1.5.1"
LUCIOLE_INSTALLED=Path(__file__).with_name("VERSION").read_text(encoding="ascii").strip()
LUCIOLE_RELEASE_API="https://api.github.com/repos/julienlegac/Luciole/releases/latest"
DEUCALION_RELEASE_API="https://api.github.com/repos/ff14wed/deucalion/releases/latest"
def version_tuple(tag):
    m=re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)",tag.strip(),flags=re.I)
    if not m:raise ValueError("Invalid version tag")
    return tuple(map(int,m.groups()))
class ReleaseCheck:
    def __init__(self,installed=DEUCALION_INSTALLED,api=DEUCALION_RELEASE_API):
        self.installed=installed;self.api=api
        self.state="idle";self.latest=None;self.checked=None;self.worker=None
    def refresh(self):
        if self.worker and self.worker.is_alive():return
        self.state="checking"
        self.worker=threading.Thread(target=self.check,daemon=True);self.worker.start()
    def check(self):
        try:
            request=urllib.request.Request(self.api,headers={"Accept":"application/vnd.github+json","User-Agent":"Dotty-Raid-Meter-release-check"})
            with urllib.request.urlopen(request,timeout=6) as response:
                raw=response.read(256001)
            if len(raw)>256000:raise ValueError("Release response too large")
            data=json.loads(raw);tag=data["tag_name"]
            if data.get("draft") or data.get("prerelease"):raise ValueError("Not a stable release")
            installed=version_tuple(self.installed);latest=version_tuple(tag)
            self.latest=".".join(map(str,latest));self.checked=dt.datetime.now()
            self.state="newer" if latest>installed else "current" if latest==installed else "older"
        except (OSError,ValueError,TypeError,KeyError):
            self.checked=dt.datetime.now();self.state="error"


def coach_job_stats(records,job):
    rows=[r for r in records if r["summary"]["job"]==job]
    rates=[r["summary"]["rate"] for r in rows if r["summary"].get("rate") is not None]
    longest=[r["summary"]["longest"] for r in rows if r["summary"].get("longest") is not None]
    return rows,dict(fights=len(rows),without_ko=sum(not r["summary"]["deaths"] for r in rows),
                     rate=sum(rates)/len(rates) if rates else None,samples=len(rates),
                     longest=max(longest) if longest else None)

class HistoryStore:
    """Local summaries and bounded observed chronology; no raw traffic or remote storage."""
    def __init__(self,offline=False):
        self.persistent=not offline;self.coach_cache=None;self.coach_candidate_cache=None;self.timeline_cache=None;self.performance_cache=None
        try:self.db=sqlite3.connect(":memory:" if offline else str(Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"DottyRaidMeterDirect.history.sqlite3"),timeout=1)
        except sqlite3.Error:self.db=sqlite3.connect(":memory:");self.persistent=False
        self.db.execute("CREATE TABLE IF NOT EXISTS battles (id TEXT PRIMARY KEY, started REAL, zone TEXT, duration REAL, actors INTEGER, data TEXT)")
        self.db.execute("CREATE INDEX IF NOT EXISTS battles_started ON battles(started DESC)");self.db.commit()
        self.timeline_available=True
        try:
            self.db.execute("CREATE TABLE IF NOT EXISTS battle_timeline (id TEXT PRIMARY KEY, started REAL, payload TEXT)")
            self.db.execute("CREATE INDEX IF NOT EXISTS timeline_started ON battle_timeline(started DESC)");self.db.commit()
        except sqlite3.Error:
            self.timeline_available=False
            self.db.rollback()
        # User annotations survive regular battle-summary replacement. They are
        # separate from observed data and from the bounded timeline retention.
        self.sync_modes_available=True
        try:
            self.db.execute("CREATE TABLE IF NOT EXISTS battle_sync (id TEXT PRIMARY KEY, mode TEXT NOT NULL CHECK(mode IN ('synced','unsynced')))")
            self.db.commit()
        except sqlite3.Error:
            self.sync_modes_available=False;self.db.rollback()
    def save(self,session):
        if not session or not session.full_stats or not session.history_dirty:return
        duration=session.duration() if session.duty_id else max(1,session.full_last-session.full_start)
        actors=[]
        for key,v in session.full_stats.items():
            meta=session.full_meta.get(key,{"name":key,"type":"npc","job":"","owner":""})
            ehps,overheal=heal_values(v,duration);oh_sample,oh_coverage=heal_sample(v)
            actors.append(dict(id=key,**meta,dps=v["damage"]/duration,hps=v["heal"]/duration,
                damage=v["damage"],heal=v["heal"],taken=v["taken"],received_heal=v["received_heal"],
                deaths=v["deaths"],crit=100*v["crit"]/v["hits"] if v["hits"] else 0,
                direct_pct=100*v["direct"]/v["hits"] if v["hits"] else None,
                dtps=v["taken"]/duration,single=v["single"],aggro_hits=v["aggro_hits"],tankbuster_hits=v["tankbuster_hits"],guard_checked=v["guard_checked"],guard_observed=v["guard_observed"],shield_observed=v["shield_observed"],overheal=overheal,ehps=ehps,overheal_sample=oh_sample,heal_coverage=oh_coverage,
                skills=[dict(id=label if isinstance(label,int) else None,name=translated_game_name("en","actions",label) if isinstance(label,int) else label,damage=c["damage"],heal=c["heal"],hits=c["hits"]) for label,c in session.full_skills.get(key,{}).items()]))
        data=dict(id=session.history_id,started=session.full_start,zone=session.zone,zone_id=session.zone_id,duration=duration,actors=actors,local_id=session.local_id,personal=session.personal_summary())
        observed_jobs=session.comparison_jobs
        local_job=session.jobs.get(session.local_id)
        if session.duty_clock is not None:data["duty_duration"]=session.duty_clock.snapshot()
        data["comparison"]=dict(duty=session.duty_id,level=next(iter(session.comparison_levels)) if len(session.comparison_levels)==1 else None,
            auto_sync=session.comparison_auto_sync,
            mixed=len(observed_jobs)>1 or len(session.comparison_levels)>1 or bool(observed_jobs and local_job not in observed_jobs),
            state="clear" if session.victory else "closed" if session.end else "active")
        # Snapshot exactly what live rankings compute for hostile windows.
        # Whole duty, including internal phases; never compare a later fight.
        snapshot=getattr(session,"history_mvp_final",None)
        if snapshot is None and session.hostile:
            snapshot=capture_rankings(session.ranked(),mvp_ranking,role_ranking,heal_metric,scope="duty" if session.duty_id else "fight",state=data["comparison"]["state"])
        if session.end and snapshot is not None:session.history_mvp_final=snapshot
        data["mvp_snapshot"]=snapshot
        try:
            self.db.execute("INSERT OR REPLACE INTO battles VALUES (?,?,?,?,?,?)",(session.history_id,session.full_start,session.zone,duration,len(actors),json.dumps(data,ensure_ascii=False)))
            self.db.commit();session.history_dirty=False;self.coach_cache=None;self.coach_candidate_cache=None;self.performance_cache=None
        except sqlite3.Error:return
        # Optional chronology never blocks the original battle summary/coach.
        if self.timeline_available:
            capture=session.timeline
            sig=(capture.revision,session.full_last,len(session.hostile),len(session.official))
            if capture.saved_signature!=sig:
                try:
                    payload=capture.snapshot(session.full_start,session.windows())
                    self.db.execute("INSERT OR REPLACE INTO battle_timeline VALUES (?,?,?)",(session.history_id,session.full_start,json.dumps(payload,separators=(",",":"))))
                    self.db.execute("DELETE FROM battle_timeline WHERE id IN (SELECT id FROM battle_timeline ORDER BY started DESC,id DESC LIMIT -1 OFFSET ?)",(TIMELINE_MAX_BATTLES,))
                    self.db.commit();capture.saved_signature=sig;self.timeline_cache=None
                except (sqlite3.Error,ValueError,TypeError):self.db.rollback()
    def list(self,offset,limit):
        return self.db.execute("SELECT id,started,zone,duration,actors,json_extract(data,'$.zone_id'),json_extract(data,'$.comparison.duty'),json_extract(data,'$.duty_duration') FROM battles ORDER BY started DESC LIMIT ? OFFSET ?",(limit,offset)).fetchall()
    def count(self):return self.db.execute("SELECT count(*) FROM battles").fetchone()[0]
    def get_timeline(self,ident):
        if self.timeline_cache is not None and self.timeline_cache[0]==ident:return self.timeline_cache[1]
        if not self.timeline_available:return None
        try:row=self.db.execute("SELECT payload FROM battle_timeline WHERE id=?",(ident,)).fetchone()
        except sqlite3.Error:return None
        data=None
        if row:
            try:
                candidate=json.loads(row[0])
                if isinstance(candidate,dict) and candidate.get("version")==TIMELINE_VERSION and isinstance(candidate.get("events"),list):data=candidate
            except (ValueError,TypeError):pass
        self.timeline_cache=(ident,data);return data
    def performance(self,anchor):
        ident=anchor.get("id")
        if self.performance_cache is not None and self.performance_cache[0]==ident:return self.performance_cache[1]
        duties=duty_catalog();key=performance_context(anchor,duties)
        if key is None:return None,[]
        duty,own,_,job,_,_,_=key
        zones=[str(z) for z,d in duties.items() if d==duty]
        # Only the selected player's previous recordings from this real duty.
        # Bound actual decoded rows and cache until the next successful save.
        marks=",".join("?" for _ in zones)
        annotation="s.mode" if self.sync_modes_available else "NULL"
        join="LEFT JOIN battle_sync s ON s.id=b.id" if self.sync_modes_available else ""
        query=f"""SELECT b.data,{annotation} FROM battles b {join} WHERE b.started<=? AND b.id!=?
                   AND json_extract(b.data,'$.local_id')=? AND CAST(json_extract(b.data,'$.zone_id') AS TEXT) IN ({marks})
                   AND EXISTS (SELECT 1 FROM json_each(b.data,'$.actors') a WHERE json_extract(a.value,'$.id')=? AND json_extract(a.value,'$.job')=?)
                   ORDER BY b.started DESC LIMIT 1000"""
        def candidates():
            for row,mode in self.db.execute(query,(anchor["started"],ident,own,*zones,own,job)):
                try:
                    data=json.loads(row);data["sync_mode"]=mode;yield data
                except (ValueError,TypeError):continue
        try:result=compare_performance(anchor,candidates(),duties)
        except (sqlite3.Error,ValueError,TypeError):result=(key,[])
        self.performance_cache=(ident,result)
        return result
    def coach_candidates(self):
        if self.coach_candidate_cache is None:
            self.coach_candidate_cache=[]
            query="""SELECT json_extract(a.value,'$.id'),json_extract(a.value,'$.name'),count(*)
                     FROM battles b,json_each(b.data,'$.actors') a WHERE json_extract(a.value,'$.type')='player'
                     GROUP BY 1,2 ORDER BY 3 DESC,2"""
            for k,name,n in self.db.execute(query):
                if isinstance(k,str) and player(k) and isinstance(name,str) and name and name!=k and name!="Vous (nom en attente)":
                    self.coach_candidate_cache.append((k,name,n))
        return self.coach_candidate_cache

    def coach_records(self,identities=()):
        key=frozenset(identities)
        if self.coach_cache is None or self.coach_cache[0]!=key:
            records=[];known=set(key)
            query="SELECT id,started,zone,duration,json_extract(data,'$.zone_id'),json_extract(data,'$.local_id'),json_extract(data,'$.personal') FROM battles WHERE json_type(data,'$.personal')='object' ORDER BY started DESC"
            for ident,started,zone,duration,zone_id,local_id,summary in self.db.execute(query):
                try:
                    v=json.loads(summary)
                    if v.get("job") not in JOBS.values() or not local_id:continue
                    records.append(dict(id=ident,started=started,zone=zone,zone_id=zone_id,duration=duration,local_id=local_id,summary=v))
                except (ValueError,TypeError):continue
            # New records mark the real local actor. A confirmed old identity must
            # match both actor ID and name; ambiguous legacy rows are left alone.
            q="""SELECT json_extract(a.value,'$.id'),json_extract(a.value,'$.name') FROM battles b,json_each(b.data,'$.actors') a
                 WHERE json_extract(a.value,'$.type')='player' AND json_extract(a.value,'$.id')=json_extract(b.data,'$.local_id')"""
            known.update((k,n) for k,n in self.db.execute(q) if isinstance(k,str) and player(k) and n and n!=k and n!="Vous (nom en attente)")
            if known:
                q="""SELECT b.id,b.started,b.zone,b.duration,json_extract(b.data,'$.zone_id'),a.value
                       FROM battles b,json_each(b.data,'$.actors') a WHERE COALESCE(json_type(b.data,'$.personal'),'null')!='object'
                       AND json_extract(a.value,'$.type')='player' ORDER BY b.started DESC"""
                matches=collections.defaultdict(list)
                for ident,started,zone,duration,zone_id,actor in self.db.execute(q):
                    try:
                        v=json.loads(actor);local_id=v.get("id")
                        if (local_id,v.get("name")) not in known or v.get("job") not in JOBS.values():continue
                        summary=dict(job=v["job"],count=None,rate=None,longest=None,gaps=None,deaths=int(v.get("deaths",0)),legacy=True,
                                     dps=v.get("dps"),hps=v.get("hps"),ehps=v.get("ehps"),single=v.get("single"))
                        matches[ident].append(dict(id=ident,started=started,zone=zone,zone_id=zone_id,duration=duration,local_id=local_id,summary=summary))
                    except (ValueError,TypeError):continue
                records.extend(rows[0] for rows in matches.values() if len(rows)==1)
            records.sort(key=lambda r:r["started"],reverse=True)
            self.coach_cache=(key,(self.count(),records))
        return self.coach_cache[1]
    def get(self,id):
        row=self.db.execute("SELECT data FROM battles WHERE id=?",(id,)).fetchone()
        if not row:return None
        data=json.loads(row[0]);data.pop("sync_mode",None)
        if self.sync_modes_available:
            try:
                annotation=self.db.execute("SELECT mode FROM battle_sync WHERE id=?",(id,)).fetchone()
                if annotation:data["sync_mode"]=annotation[0]
            except sqlite3.Error:pass
        return data
    def set_sync_mode(self,ident,mode):
        if not self.sync_modes_available or not isinstance(mode,str) or mode not in SYNC_MODES:return False
        try:
            data=self.get(ident)
            if not data or performance_context(data,duty_catalog()) is None:return False
            if mode=="unknown":self.db.execute("DELETE FROM battle_sync WHERE id=?",(ident,))
            else:self.db.execute("INSERT OR REPLACE INTO battle_sync VALUES (?,?)",(ident,mode))
            self.db.commit();self.performance_cache=None;return True
        except (sqlite3.Error,ValueError,TypeError):
            self.db.rollback();return False
    def close(self):self.db.close()

# Only the fixed, local Luciole collector requests explicit Windows UAC consent.
# The Python overlay remains unprivileged; no changes to game or Windows ACLs.
def start_collector(exe,log):
    exe=exe.resolve(strict=True)
    shell=Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe"
    env=dict(os.environ,LUCIOLE_COLLECTOR_EXE=str(exe))
    command=("$ErrorActionPreference='Stop'; "
             "if (@(Get-Process -Name ffxiv_dx11 -ErrorAction SilentlyContinue).Count -ne 1) { exit 3 }; "
             "try { $p=Start-Process -FilePath $env:LUCIOLE_COLLECTOR_EXE "
             "-ArgumentList '--start-ffxiv' -WorkingDirectory (Split-Path -LiteralPath $env:LUCIOLE_COLLECTOR_EXE) "
             "-Verb RunAs -WindowStyle Hidden -PassThru -Wait; exit $p.ExitCode } "
             "catch { Write-Output $_.Exception.Message; exit 7 }")
    return subprocess.Popen([str(shell),"-NoProfile","-NonInteractive","-Command",command],
                            stdout=log,stderr=subprocess.STDOUT,env=env,creationflags=subprocess.CREATE_NO_WINDOW)

class Reader:
    def __init__(self,offline=False,standalone=False):
        self.offline=offline;self.standalone=standalone and not offline;self.bootstrap_attempted=False;self.bootstrap=None;self.bootstrap_until=0;self.bootstrap_reported=False;self.collector_log=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"Luciole.collector.log";self.live=None;self.model=None
        self.current=None;self.last_combat=None;self.latest_victory=None;self.avatar=AvatarState();self.history=HistoryStore(offline);self.history_next=0
        self.zones=LAB.zone_names();self.duties=duty_catalog();self.next_try=0;self.status="connecting"
        self.initialized=False;self.targeted=set();self.targeted_order=collections.deque()
        self.frames=0;self.unknown=0;self.invalid=0
        self.gather_queue=collections.deque(maxlen=4096)
        # Strict current-session identity: no previous actor/name/job files.
        self.identity_confirmed=False;self.job_confirmed=False;self.pending_zone=None
        self.farm_trace_until=0;self.farm_trace_count=0;self.farm_trace_path=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"Luciole.farm.trace.jsonl"
        request=self.farm_trace_path.with_suffix(".request")
        if not offline and request.is_file():
            try:
                request.unlink()
                self.farm_trace_path.write_text("",encoding="utf-8")
                self.farm_trace_until=time.monotonic()+180
            except OSError:pass
        self.collect_trace_until=0;self.collect_trace_count=0;self.collect_trace_buffer=collections.deque(maxlen=32)
        self.collect_trace_path=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"Luciole.collect.trace.jsonl"
        request=self.collect_trace_path.with_suffix(".request")
        if not offline and request.is_file():
            try:
                request.unlink()
                self.collect_trace_path.write_text("",encoding="utf-8")
                self.collect_trace_until=time.monotonic()+240
            except OSError:pass
        self.reset_model()
    def reset_model(self,actions=None):
        self.remember(time.time())
        self.model=LAB.Combat(actions=actions)
        self.current=None;self.latest_victory=None;self.avatar=AvatarState();self.initialized=False;self.targeted.clear();self.targeted_order.clear();self.enemies=set();self.finished=False
        self.identity_confirmed=False;self.job_confirmed=False;self.pending_zone=None;self.pending_heals={};self.hp_dirty=set();self.last_hp_effect={};self.defense_snapshots={}
    def confirm_self(self,actor,job,t,name=None):
        key=LAB.actor_id(actor)
        if not 0x10000000<=actor<0x20000000:return
        name=name or self.model.names.get(actor)
        was_same=self.identity_confirmed and self.avatar.local==key
        if not was_same:self.job_confirmed=False
        if self.current is None:self.start_live_session(t,self.model.zone)
        # A receipt is positive proof of the local recipient, but not of the job.
        # Only a job observed in a verified event is attributed to the receipt.
        if job not in JOBS and not self.job_confirmed:
            if self.avatar.local==key:self.avatar.job=0
        self.identity_confirmed=True
        if job in JOBS:self.job_confirmed=True
        self.refresh_local(actor,job,t,name)
        self.model.local_actor=actor
        if name:self.model.names[actor]=name
        elif self.avatar.name and self.avatar.local==key:self.model.names[actor]=self.avatar.name
        if self.job_confirmed:self.model.actor_jobs[actor]=self.avatar.job
    def connect(self):
        try:
            profile=LAB.profile_path();version,opcodes=LAB.load_profile(profile)
            client=running_client()
            if client is None:
                self.status="connecting";return
            pid,executable=client
            if not version_matches(executable,version):
                self.status="version";return
            try:pipe=LAB.find_live_pipe()
            except OSError:
                if not self.standalone:raise
                if not self.bootstrap_attempted:
                    self.bootstrap_attempted=True
                    exe=Path(__file__).with_name("collector")/"bin"/"Deucalion.exe"
                    try:
                        with self.collector_log.open("w",encoding="utf-8") as log:
                            log.write(f"Luciole collector startup: {dt.datetime.now().isoformat()}\n")
                            log.flush()
                            self.bootstrap=start_collector(exe,log)
                        self.bootstrap_until=0
                    except OSError as exc:
                        try:
                            with self.collector_log.open("a",encoding="utf-8") as log:log.write(f"Unable to launch collector: {exc}\n")
                        except OSError:pass
                code=self.bootstrap.poll() if self.bootstrap else 1
                if code is not None and not self.bootstrap_reported:
                    self.bootstrap_reported=True
                    if code==0:self.bootstrap_until=time.monotonic()+12
                    try:
                        with self.collector_log.open("a",encoding="utf-8") as log:log.write(f"Collector exit code: {code}\n")
                    except OSError:pass
                if code==3:
                    # No single game client: wait without repeatedly asking for UAC.
                    self.bootstrap_attempted=False;self.bootstrap_reported=False;self.bootstrap=None
                    self.status="connecting"
                else:
                    self.status="collector_start" if (code is None or code==0 and time.monotonic()<self.bootstrap_until) else "collector_failed"
                return
            _,actions=LAB.read_profile_metadata(profile)
            self.reset_model(actions)
            if time.monotonic()<self.farm_trace_until:
                opcodes=dict(opcodes);opcodes.update({k:v for k,v in LAB.FARM_TRACE_OPCODES.items() if k not in opcodes})
            if time.monotonic()<self.collect_trace_until:
                opcodes=dict(opcodes);opcodes.update(LAB.COLLECT_TRACE_OPCODES)
            self.live=LAB.LiveReader(opcodes,source=lambda:pipe);self.live.start();self.status="connecting"
        except (OSError,ValueError,TypeError,KeyError):self.status="unavailable"
    def close(self):
        if self.live is not None:
            self.live.stop()
            for e in self.live.drain():self.feed(e)
            self.live=None
        self.remember(time.time());self.history.save(self.current);self.history.close()
    def update(self):
        if self.offline:return
        if self.live is None:
            if time.monotonic()>=self.next_try:
                self.next_try=time.monotonic()+3;self.connect()
            return
        reader=self.live
        for e in reader.drain():self.feed(e)
        if time.monotonic()>=self.history_next:
            self.history.save(self.current);self.history_next=time.monotonic()+2
        if len(self.model.events)>20000:del self.model.events[:-1000]
        self.frames=reader.framer.received
        self.unknown=sum(reader.decoder.unknown.values());self.invalid=sum(reader.decoder.invalid.values())
        if reader.state=="arrêté":
            self.status="unavailable";self.initialized=False;self.live=None
        elif reader.state=="connecté":self.status="live"
    @property
    def selected(self):
        if self.initialized and self.current and self.current.hostile:return self.current
        return self.last_combat or (self.current if self.initialized else None)
    def remember(self,t,reason="interrupted"):
        if self.current and self.current.duty_clock is not None:self.current.duty_clock.close(t,reason)
        if self.current and self.current.hostile:
            self.current.end=self.current.last or t
            self.current.history_dirty=True
            self.last_combat=self.current;self.history.save(self.current)
    def new_combat(self,t):
        old=self.current
        self.remember(t)
        self.current=Session(old.zone_id,old.zone,t,local_id=old.local_id,names=dict(old.names),jobs=dict(old.jobs),owners=dict(old.owners),pet_names=dict(old.pet_names),pet_types=dict(old.pet_types))
        self.targeted.clear();self.targeted_order.clear();self.enemies.clear();self.finished=False;self.latest_victory=None;self.pending_heals.clear();self.last_hp_effect.clear();self.defense_snapshots.clear()
    def sync(self,actor):
        if self.current is None:return
        k=LAB.actor_id(actor)
        self.current.names[k]=self.live_actor_name(actor)
        job=self.model.job(actor)
        if job in JOBS:self.current.jobs[k]=job
        if k in self.current.full_stats:self.history_meta(actor)
        # Later authoritative identity also repairs an unresolved name in the most
        # recent encounter, without rewriting its historical job.
        last=self.last_combat
        if last and last is not self.current and actor in self.model.names and actor not in self.model.cached and k in last.full_stats:
            if last.names.get(k,k) in (k,"Vous (nom en attente)"):
                last.names[k]=self.model.names[actor]
                if k in last.full_meta:last.full_meta[k]["name"]=self.model.names[actor]
                last.history_dirty=True;self.history.save(last)
    def live_actor_name(self,actor):
        if actor in self.model.names:return self.model.names[actor]
        if self.identity_confirmed and actor==self.model.local_actor:return "Vous (nom en attente)"
        return self.model.name(actor)
    def history_key(self,actor):
        key=LAB.actor_id(actor)
        ss=self.current
        return f"{key}@{ss.zone_segment}" if ss and ss.zone_segment and not player(key) else key
    def history_meta(self,actor):
        ss=self.current
        if not ss:return
        raw=LAB.actor_id(actor);k=self.history_key(actor)
        name=self.live_actor_name(actor)
        owner=ss.owners.get(raw,"")
        typ="companion" if owner else "player" if player(raw) else "monster"
        ss.full_meta[k]=dict(name=name,type=typ,job=JOBS.get(self.model.job(actor),"") if typ=="player" else "",owner=ss.names.get(owner,owner),npc_id=self.model.npc_ids.get(actor) if typ=="monster" else None)
        if k in ss.full_stats:ss.history_dirty=True
    def history_effect(self,e):
        ss=self.current;t=e.t/1000
        raw=LAB.actor_id(e.source)
        credited=ss.credited_source(raw)
        source=int(credited,16)
        src=self.history_key(source);dst=self.history_key(e.target)
        if not ss.full_start:ss.full_start=t
        ss.full_last=max(t,ss.full_last);ss.history_dirty=True
        self.history_meta(source);self.history_meta(e.target)
        if e.kind=="damage":
            ss.full_stats[src]["damage"]+=e.amount;ss.full_stats[src]["hits"]+=1;ss.full_stats[src]["crit"]+=int(e.critical);ss.full_stats[src]["direct"]+=int(e.direct)
            ss.full_stats[dst]["taken"]+=e.amount
        elif e.kind=="heal":
            ss.full_stats[src]["heal"]+=e.amount;ss.full_stats[dst]["received_heal"]+=e.amount
        skill=ss.full_skills[src][e.action]
        skill[e.kind]+=e.amount;skill["hits"]+=1
    def start_live_session(self,t,zone=None):
        self.current=Session(str(zone) if zone is not None else "unknown",self.zones.get(zone,f"Zone #{zone}") if zone is not None else "Zone inconnue",t,duty_id=self.duties.get(zone,0))
        if self.current.duty_id:self.current.duty_clock=DutyDuration(t,last=t)
        self.initialized=True;self.latest_victory=None;self.targeted.clear();self.targeted_order.clear();self.enemies.clear();self.finished=False;self.pending_heals.clear();self.hp_dirty.clear();self.last_hp_effect.clear();self.defense_snapshots.clear()
    def refresh_local(self,actor,job,t,name=None):
        key=LAB.actor_id(actor)
        if self.avatar.local and self.avatar.local!=key:
            self.remember(t)
            self.start_live_session(t,self.model.zone)
            self.avatar=AvatarState()
        elif self.avatar.local==key and self.avatar.job in JOBS and job in JOBS and self.avatar.job!=job and self.current and self.current.hostile:
            # Finalize the prior encounter before applying the new job to its metadata.
            if not self.current.duty_id:self.new_combat(t)
        self.avatar.local=key
        if name is not None:self.avatar.name=name
        if job in JOBS:
            if self.avatar.job!=job:self.avatar.level=None;self.avatar.craft_stats=None
            self.avatar.job=job
        if self.current:self.current.local_id=key
    def collect_trace(self,t,kind,fields):
        if time.monotonic()>=self.collect_trace_until or self.collect_trace_count>=60:return
        try:
            with self.collect_trace_path.open("a",encoding="utf-8") as f:f.write(json.dumps(dict(t=t,kind=kind,fields=fields))+"\n")
            self.collect_trace_count+=1
        except OSError:pass
    def feed(self,e):
        if isinstance(e,LAB.DutySync):
            # Accept a positive game message only in a mapped, actually entered
            # duty, for the confirmed local actor and before any recorded combat.
            # Leaving sync is NOT proof of an unsynced duty; if it occurs before
            # the clear, discard the automatic annotation rather than guessing.
            ss=self.current;t=e.t/1000
            if (ss and ss.duty_id and self.identity_confirmed and ss.local_id==self.avatar.local==LAB.actor_id(e.target)
                    and self.pending_zone is None and t>=ss.start and not ss.end):
                if e.active and not ss.full_start:ss.comparison_auto_sync="synced"
                elif not e.active and not ss.victory:ss.comparison_auto_sync="unknown"
                ss.history_dirty=True
            return
        if isinstance(e,LAB.CraftStats):
            # Do not let a stats packet establish identity or job. Keep only the
            # current confirmed local crafting job; no persistence of live stats.
            a=self.avatar
            if self.identity_confirmed and self.job_confirmed and LAB.actor_id(e.actor)==a.local and a.job in range(8,16):
                a.craft_stats=(a.job,e.craftsmanship,e.control,e.cp,e.t)
            elif self.live is not None:self.live.decoder.craft_diagnostics["unattributed"]+=1
            return
        if isinstance(e,LAB.LocalClass):
            self.confirm_self(e.actor,e.job,e.t/1000)
            if e.level is not None:self.avatar.level=e.level
            self.sync(e.actor);return
        if isinstance(e,LAB.ActionUse):
            # Capture only the confirmed local player's executed action IDs;
            # other players never enter the private Coach sequence.
            if self.current and self.identity_confirmed and LAB.actor_id(e.source)==self.avatar.local and self.avatar.job in JOBS:
                ss=self.current
                ss.coach_action(e.t/1000,self.avatar.job,e.action,e.sequence,self.avatar.level)
                if self.job_confirmed and ss.hostile and ss.timeline.action(e.t/1000,ss.zone_segment,self.avatar.job,e.action,e.sequence):ss.history_dirty=True
            return
        if isinstance(e,LAB.GatherReceipt):
            # Own successful resource receipt can establish identity without zoning.
            if 0x10000000<=e.target<0x20000000:
                job=self.model.actor_jobs.get(e.target)
                self.confirm_self(e.target,job,e.t/1000)
                valid_jobs=range(8,16) if e.craft else (16,17,18)
                job=self.avatar.job if self.job_confirmed and self.avatar.job in valid_jobs else 0
                self.gather_queue.append((e.t,e.event,job,e.item,e.quantity))
                if 500000<=e.item<1000000 and time.monotonic()<self.collect_trace_until:
                    for sample in self.collect_trace_buffer:
                        raw=sample.fields[5]
                        item=raw-500000 if 500000<=raw<1000000 else raw
                        if sample.target==e.target and item==e.item-500000 and abs(sample.t-e.t)<=2500:
                            self.collect_trace(sample.t,sample.message,sample.fields)
                    self.collect_trace_buffer.clear()
                    self.collect_trace(e.t,"collect_receipt",(e.item,e.quantity,int(e.craft)))
            return
        if isinstance(e,LAB.FarmTrace):
            if e.message=="collect_slot":
                if time.monotonic()<self.collect_trace_until and 0x10000000<=e.target<0x20000000:
                    # Buffer only candidate collectible slot fields; persist only if
                    # local identity has been confirmed or matching receipt follows.
                    if self.avatar.local and LAB.actor_id(e.target)==self.avatar.local:self.collect_trace(e.t,e.message,e.fields)
                    elif not self.identity_confirmed:self.collect_trace_buffer.append(e)
                return
            if time.monotonic()<self.farm_trace_until and self.farm_trace_count<180 and self.avatar.job in (16,17,18) and self.avatar.local and LAB.actor_id(e.target)==self.avatar.local:
                try:
                    record=dict(t=e.t,job=self.avatar.job,kind=e.message,fields=e.fields)
                    with self.farm_trace_path.open("a",encoding="utf-8") as file:file.write(json.dumps(record)+"\n")
                    self.farm_trace_count+=1
                except OSError:pass
            return
        model=self.model;t=e.t/1000
        if self.current and self.current.duty_clock is not None:self.current.duty_clock.observe(t)
        if isinstance(e,LAB.Zone):
            # One transition can emit both PrepareZoning and InitZone. Do not
            # reset identities or fight data twice when the arrival confirms it.
            pending=self.pending_zone
            if e.phase=="init" and pending and pending[0]==e.territory and 0<=t-pending[1]<=30:
                self.pending_zone=None
                model.zone=e.territory
                if self.current:
                    if self.current.duty_clock is not None:self.current.duty_clock.confirm_entry(t);self.current.history_dirty=True
                    self.current.zone_id=str(e.territory);self.current.zone=self.zones.get(e.territory,f"Zone #{e.territory}");self.current.duty_id=self.duties.get(e.territory,0)
                if e.actor and not self.identity_confirmed:self.confirm_self(e.actor,model.actor_jobs.get(e.actor),t)
                return
            self.pending_zone=(e.territory,t) if e.phase=="prepare" else None
            ss=self.current
            same_duty=bool(ss and ss.duty_id and ss.duty_id==self.duties.get(e.territory) and
                           (not e.actor or not model.local_actor or e.actor==model.local_actor))
            if same_duty:
                model.add(e,preserve_players=True)
                ss.zone_id=str(e.territory);ss.zone=self.zones.get(e.territory,f"Zone #{e.territory}")
                ss.zone_segment+=1
                ss.owners.clear();ss.pet_names.clear();ss.pet_types.clear()
                self.targeted.clear();self.targeted_order.clear();self.enemies.clear()
                self.pending_heals.clear();self.hp_dirty.clear();self.last_hp_effect.clear();self.defense_snapshots.clear();self.finished=False
                return
            # A matching local actor may retain its fresh identity across a real
            # transition. Other player identities are re-observed in the new duty.
            same_local=bool(e.actor and self.identity_confirmed and e.actor==model.local_actor
                            and e.actor in model.names and e.actor not in model.cached)
            local_name=model.names.get(e.actor) if same_local else None
            local_job=model.actor_jobs.get(e.actor) if same_local and self.job_confirmed else None
            next_duty=self.duties.get(e.territory,0)
            actor_compatible=not e.actor or not model.local_actor or e.actor==model.local_actor
            observed_transition=bool(ss and ss.zone_id!="unknown" and ss.zone_id!=str(e.territory) and ss.duty_id!=next_duty and actor_compatible)
            self.remember(t,"exit" if observed_transition else "interrupted");model.add(e)
            self.start_live_session(t,e.territory)
            if self.current.duty_clock is not None and observed_transition:
                if e.phase=="init":self.current.duty_clock.entered=True
                elif e.phase=="prepare":self.current.duty_clock.pending_entry=True
            old_level=self.avatar.level if same_local and local_job else None
            self.avatar=AvatarState();self.identity_confirmed=False;self.job_confirmed=False
            if e.actor:
                if local_name:self.confirm_self(e.actor,local_job,t,local_name);self.avatar.level=old_level;self.sync(e.actor)
                else:
                    self.avatar.local=LAB.actor_id(e.actor);self.current.local_id=self.avatar.local
                    self.identity_confirmed=True
            return
        # An ordinary HP snapshot may precede the matching action result.
        # Keep an isolated pending heal only while snapshots are consistent;
        # never assign an unrelated action result or guess the missing HP.
        if isinstance(e,LAB.State):
            if e.full_status is not None:self.defense_snapshots[e.actor]=(e.t,e.full_status)
            pending=self.pending_heals.get(e.actor)
            if pending:
                ss,heal,before,credit=pending
                maximum=e.maxhp or (before.maxhp if before else None)
                expected=min(before.maxhp,before.hp+heal.amount) if before else None
                valid=ss is self.current and 0<=e.t-heal.t<=2000 and (before is None or maximum==before.maxhp)
                useful=None
                if valid and heal.sequence and e.sequence==heal.sequence:
                    if before is not None and e.hp==expected:
                        useful=e.hp-before.hp
                    elif before is None and e.maxhp and heal.amount<=e.hp<e.maxhp:
                        # An isolated, matched full result below the HP cap
                        # confirms the whole direct heal fit. At the cap it
                        # cannot reveal how much was wasted without prior HP.
                        useful=heal.amount
                if useful is not None:
                    ht=heal.t/1000
                    ss.add(ht,credit,"heal_checked",heal.amount);ss.add(ht,credit,"effective_heal",useful)
                    ss.full_stats[credit]["heal_checked"]+=heal.amount;ss.full_stats[credit]["effective_heal"]+=useful
                    ss.history_dirty=True
                    self.pending_heals.pop(e.actor,None)
                elif not (valid and e.sequence is None and before is not None and e.hp in (before.hp,expected)):
                    self.pending_heals.pop(e.actor,None)
            # A delayed result for another action does not establish a fresh
            # before-HP for the next heal. Sequence zero is not a correlation.
            latest=self.last_hp_effect.get(e.actor)
            if latest and (e.t<latest[0] or (e.sequence is not None and (not e.sequence or e.sequence!=latest[1]))):
                self.hp_dirty.add(e.actor)
            else:self.hp_dirty.discard(e.actor)
        if isinstance(e,LAB.Death):
            self.pending_heals.pop(e.actor,None);self.hp_dirty.add(e.actor);self.last_hp_effect.pop(e.actor,None);self.defense_snapshots.pop(e.actor,None)
        # Any competing effect invalidates attribution; don't guess a prior HP.
        if isinstance(e,LAB.Effect):
            prior=model.states.get(e.target)
            clean=e.target not in self.hp_dirty and e.target not in self.pending_heals
            earlier=self.last_hp_effect.get(e.target)
            # If a distinct, strictly later sequence follows an unresolved
            # effect, only a new matched result below the HP cap can prove
            # the full latest heal; the stale before-HP cannot be reused.
            isolated_latest=bool(earlier and e.t>earlier[0] and e.sequence and earlier[1] and e.sequence!=earlier[1])
            self.last_hp_effect[e.target]=(e.t,e.sequence)
            self.pending_heals.pop(e.target,None);self.hp_dirty.add(e.target)
        # Observe recognized new/renewed positive status effects, including
        # buffs the local character grants to others. No mitigation inference.
        if isinstance(e,LAB.Status) and self.avatar.local and self.avatar.local in (LAB.actor_id(e.actor),LAB.actor_id(e.source)):
            self.avatar.observe_status(e,model.statuses.get((e.actor,e.effect,e.source)),t)
        if isinstance(e,LAB.Status):
            kind=status_fx(e.effect)
            old=model.statuses.get((e.actor,e.effect,e.source))
            snap=self.defense_snapshots.get(e.actor)
            if kind in ("guard","shield") and snap and e.t>snap[0] and not any(k==e.effect and source==e.source and abs(snap[0]/1000+duration-(e.t/1000+e.duration))<=1.5 for k,source,duration in snap[1]):
                # An intervening new/renewed effect makes the old full
                # snapshot unsuitable as evidence of protection at impact.
                self.defense_snapshots.pop(e.actor,None)
            if kind=="shield" and e.duration>0 and self.current and self.current.hostile and (old is None or e.t/1000+e.duration>old.t/1000+old.duration+1.5):
                ss=self.current
                credit=ss.credited_source(LAB.actor_id(e.source))
                if player(credit) and player(LAB.actor_id(e.actor)) and credit in ss.party:
                    # Observations of shielding, NOT absorbed HP or casts.
                    ss.add(t,credit,"shield_observed",1);ss.full_stats[credit]["shield_observed"]+=1;ss.history_dirty=True
        model.add(e)
        # The territory and identity are metadata, not prerequisites for recording effects.
        # Unknown values stay unknown; do not infer a local player from unrelated actors.
        if self.current is None and isinstance(e,(LAB.Identity,LAB.NpcIdentity,LAB.State,LAB.Effect)):
            self.start_live_session(t,model.zone)
        if isinstance(e,LAB.Identity):
            if e.local:self.confirm_self(e.actor,e.job,t,e.name)
            self.sync(e.actor);return
        if isinstance(e,LAB.NpcIdentity):
            if self.current:
                key=LAB.actor_id(e.actor)
                if 0x10000000<=e.owner<0x20000000:
                    owner=LAB.actor_id(e.owner)
                    kind="CHOCO" if e.base_id==952 and e.name_id==0 else "PET"
                    self.current.owners[key]=owner
                    self.current.pet_names[key]=e.custom_name or ("Chocobo" if kind=="CHOCO" else self.live_actor_name(e.actor))
                    self.current.pet_types[key]=kind
                    self.enemies.discard(e.actor)
                    self.sync(e.owner)
                else:
                    self.current.owners.pop(key,None);self.current.pet_names.pop(key,None);self.current.pet_types.pop(key,None)
                if self.history_key(e.actor) in self.current.full_stats:self.history_meta(e.actor)
            return
        if isinstance(e,LAB.State):
            if (self.identity_confirmed and LAB.actor_id(e.actor)==self.avatar.local) or e.actor==model.local_actor:
                self.confirm_self(e.actor,e.job,t)
                self.avatar.health(e.hp,e.maxhp or self.avatar.maxhp,t)
                if not self.avatar.dead:self.avatar.observe_shield(e.shield,t)
            self.sync(e.actor)
            if e.hp==0 and e.actor in self.enemies:
                self.enemies.discard(e.actor)
                if not self.enemies:self.finished=True
            return
        if not self.initialized or self.current is None:return
        ss=self.current
        if isinstance(e,LAB.Effect):
            # Actions give actor handles and skill IDs, not player names.
            # Resolve names exclusively from fresh identity events.
            src=LAB.actor_id(e.source);dst=LAB.actor_id(e.target)
            if src==self.avatar.local and not self.job_confirmed and model.job(e.source) in JOBS:
                self.avatar.job=model.job(e.source)
            is_src=player(src);is_dst=player(dst)
            pet_src=src in ss.owners;pet_dst=dst in ss.owners
            known_enemy=(e.source in self.enemies or e.target in self.enemies) and bool(ss.hostile)
            if not(is_src or is_dst or pet_src or pet_dst or known_enemy):return
            # A zone transition preserved the previous battle. In the same zone,
            # a confirmed KO or 20s without effects separates ordinary encounters.
            # Do not replace a finished ranking with an out-of-combat heal.
            if ss.hostile and (self.finished or t-ss.last>20):
                if e.kind!="damage":return
                if not ss.duty_id:self.new_combat(t);ss=self.current
                else:
                    self.finished=False;self.enemies.clear()
                    if ss.victory:ss.victory=0;self.latest_victory=None
                    self.targeted.clear();self.targeted_order.clear()
            credit=ss.credited_source(src)
            credited_player=player(credit)
            if e.kind=="heal" and credited_player and (clean or isolated_latest) and e.amount>0:
                before=prior if clean and prior and prior.maxhp and 0<=prior.hp<=prior.maxhp and 0<=e.t-prior.t<=2000 else None
                self.pending_heals[e.target]=(ss,e,before,credit)
            if e.kind=="damage":
                if ss.duty_clock is not None:ss.duty_clock.hostile(t)
                if is_src or pet_src:
                    if not (is_dst or pet_dst):self.enemies.add(e.target)
                elif is_dst or pet_dst:self.enemies.add(e.source)
            self.history_effect(e)
            for k,pet in ((src,pet_src),(dst,pet_dst)):
                if pet:
                    owner=ss.owners[k];ss.active.add(owner)
                    self.sync(int(owner,16))
            if pet_src:
                ss.pet_add(t,src,e.kind,e.amount)
                if credited_player:
                    ss.party.add(credit);ss.active.add(credit)
            if pet_dst:
                ss.pet_add(t,dst,"taken" if e.kind=="damage" else "received_heal",e.amount)
                if e.kind=="damage" and not is_src and not pet_src and e.target_count==1 and e.amount>0:ss.pet_add(t,dst,"single",1)
            for actor,k,ok in ((e.source,src,is_src),(e.target,dst,is_dst)):
                if ok:
                    ss.party.add(k);ss.active.add(k);self.sync(actor)
            ss.hostile.append(t);ss.last=t
            # The network action effect is a raw amount. No guessed effective healing.
            if e.kind=="damage":
                if credited_player:
                    ss.add(t,credit,"damage",e.amount);ss.add(t,credit,"hits",1);ss.add(t,credit,"crit",int(e.critical));ss.add(t,credit,"direct",int(e.direct))
                    (ss.skill_events if is_src else ss.pet_skill_events).append((t,credit,e.action,"damage",e.amount,int(e.critical)))
                    if is_src:ss.activity[src].append(t)
                if is_dst:
                    ss.add(t,dst,"taken",e.amount)
                    if not is_src and not pet_src and e.target_count==1 and (e.amount>0 or enemy_auto_action(e.action) or known_tankbuster(ss.zone_id,e.action)):
                        key=(e.source,e.target,e.sequence)
                        if key not in self.targeted:
                            self.targeted.add(key);self.targeted_order.append(key)
                            if e.amount>0:ss.add(t,dst,"single",1);ss.full_stats[dst]["single"]+=1
                            if enemy_auto_action(e.action):
                                ss.add(t,dst,"aggro_hits",1);ss.full_stats[dst]["aggro_hits"]+=1
                            elif known_tankbuster(ss.zone_id,e.action):
                                ss.add(t,dst,"tankbuster_hits",1);ss.full_stats[dst]["tankbuster_hits"]+=1
                            if enemy_auto_action(e.action) or known_tankbuster(ss.zone_id,e.action):
                                snap=self.defense_snapshots.get(e.target)
                                if snap and 0<=e.t-snap[0]<=1500:
                                    ss.add(t,dst,"guard_checked",1);ss.full_stats[dst]["guard_checked"]+=1
                                    if any(status_fx(k)=="guard" and source==e.target and duration>(e.t-snap[0])/1000 for k,source,duration in snap[1]):
                                        ss.add(t,dst,"guard_observed",1);ss.full_stats[dst]["guard_observed"]+=1
                            if len(self.targeted_order)>16000:self.targeted.discard(self.targeted_order.popleft())
                if dst==self.avatar.local and e.amount>0:
                    big=self.avatar.maxhp>0 and e.amount>=self.avatar.maxhp*.12
                    self.avatar.react("heavy" if big else "hit",t,e.amount)
                elif src==self.avatar.local and e.amount>0:self.avatar.react("attack",t,e.amount)
            elif e.kind=="heal":
                if credited_player:
                    ss.add(t,credit,"heal",e.amount)
                    (ss.skill_events if is_src else ss.pet_skill_events).append((t,credit,e.action,"heal",e.amount,int(e.critical)))
                if is_dst:ss.add(t,dst,"received_heal",e.amount)
                if src==self.avatar.local and e.amount>0:self.avatar.react("heal",t,e.amount)
                elif dst==self.avatar.local and e.amount>0:self.avatar.react("received_heal",t,e.amount)
        elif isinstance(e,LAB.Death):
            if e.actor in self.enemies:
                self.enemies.discard(e.actor)
                if not self.enemies:self.finished=True
            key=LAB.actor_id(e.actor);hist_key=self.history_key(e.actor)
            if hist_key in ss.full_stats or player(key) and ss.full_stats:
                self.history_meta(e.actor);ss.full_stats[hist_key]["deaths"]+=1;ss.full_last=max(ss.full_last,t);ss.history_dirty=True
            if player(key):
                # Only deaths of players already present in this battle, not strangers
                # whose unrelated packets happen to be observed nearby.
                if ss.full_stats and (key in ss.party or key==ss.local_id) and ss.timeline.ko(t,ss.zone_segment,key):ss.history_dirty=True
                ss.party.add(key);self.sync(e.actor);ss.hostile.append(t);ss.add(t,key,"deaths",1)
            if key in ss.owners:
                ss.active.add(ss.owners[key]);ss.hostile.append(t);ss.pet_add(t,key,"deaths",1)
            if key==self.avatar.local:
                self.avatar.hp=0;self.avatar.dead=True;self.avatar.shield=None;self.avatar.death_time=t;self.avatar.react("ko",t)
        elif isinstance(e,LAB.Victory):
            if ss.eligible and ss.local_id:
                ss.victory=t;self.latest_victory=ss;self.finished=True;ss.history_dirty=True
                if ss.duty_clock is not None:ss.duty_clock.complete(t)

def sample(reader):
    s=reader.selected
    if not s:print("No eligible instance");return 2
    print(json.dumps({"zone":s.zone,"party":len(s.party),"seconds":round(s.duration(),1),"ranks":s.ranked()},ensure_ascii=True,indent=2))
    return 0

def clock(n):
    n=int(n);return f"{n//60:02d}:{n%60:02d}"

DEFAULT_KEYS={"previous":(0x21,0),"next":(0x22,0),"toggle":(0x2D,0)}
ACTION_NAMES={"previous":"Catégorie précédente","next":"Catégorie suivante","toggle":"Afficher / masquer"}
KEY_NAMES={0x08:"Retour",0x09:"Tab",0x0D:"Entrée",0x20:"Espace",0x21:"Pg haut",0x22:"Pg bas",0x23:"Fin",0x24:"Début",0x25:"Gauche",0x26:"Haut",0x27:"Droite",0x28:"Bas",0x2D:"Inser",0x2E:"Suppr",0x6A:"Pavé *",0x6B:"Pavé +",0x6D:"Pavé -",0x6E:"Pavé .",0x6F:"Pavé /"}
KEY_NAMES.update({i:chr(i) for i in range(0x30,0x3A)})
KEY_NAMES.update({i:chr(i) for i in range(0x41,0x5B)})
KEY_NAMES.update({i:f"Pavé {i-0x60}" for i in range(0x60,0x6A)})
KEY_NAMES.update({i:f"F{i-0x70+1}" for i in range(0x70,0x88)})
LANGUAGES={'fr':'Français','en':'English','de':'Deutsch','ja':'日本語'}
I18N={'general': ('Général', 'General', 'Allgemein', '一般'), 'shortcuts': ('Raccourcis', 'Hotkeys', 'Tasten', 'ショートカット'), 'settings': ('PARAM.', 'SETTINGS', 'OPTIONEN', '設定'), 'previous': ('Catégorie précédente', 'Previous category', 'Vorige Kategorie', '前のカテゴリ'), 'next': ('Catégorie suivante', 'Next category', 'Nächste Kategorie', '次のカテゴリ'), 'toggle': ('Afficher / masquer', 'Show / hide', 'Ein-/ausblenden', '表示／非表示'), 'quit': ('Quitter l’overlay', 'Exit overlay', 'Overlay beenden', 'オーバーレイ終了'), 'opacity': ('Opacité', 'Opacity', 'Deckkraft', '不透明度'), 'avatar': ('Avatar animé', 'Animated avatar', 'Animierter Avatar', 'アニメーションアバター'), 'on': ('Activé', 'On', 'An', 'オン'), 'off': ('Désactivé', 'Off', 'Aus', 'オフ'), 'language': ('Langue', 'Language', 'Sprache', '言語'), 'press': ('Appuie sur une touche…', 'Press a key…', 'Taste drücken…', 'キーを押す…'), 'conflict': ('Déjà utilisé : {action}', 'Already used: {action}', 'Belegt: {action}', '使用中：{action}'), 'saved': ('Raccourci enregistré : {key}', 'Hotkey saved: {key}', 'Taste gespeichert: {key}', 'キーを保存：{key}'), 'cancelled': ('Annulé', 'Cancelled', 'Abgebrochen', 'キャンセル'), 'reset_done': ('Raccourcis réinitialisés', 'Hotkeys reset', 'Tasten zurückgesetzt', '初期設定に戻しました'), 'hint_capture': ('Échap annule. Ctrl, Maj et Alt acceptés.', 'Esc cancels. Ctrl, Shift and Alt supported.', 'Esc bricht ab. Strg, Umschalt, Alt möglich.', 'Escで取消。Ctrl・Shift・Alt使用可。'), 'hint_keys': ('Clique sur un raccourci pour le modifier.', 'Click a hotkey to change it.', 'Zum Ändern eine Taste anklicken.', 'クリックしてキーを変更。'), 'reset': ('Par défaut', 'Reset hotkeys', 'Zurücksetzen', '初期設定'), 'close': ('Fermer via ⚙', 'Close with ⚙', 'Schließen: ⚙', '⚙で閉じる'), 'autosave': ('Modifications enregistrées automatiquement.', 'Changes are saved automatically.', 'Änderungen werden automatisch gespeichert.', '設定は自動保存されます。'), 'DPS': ('DÉGÂTS / S', 'DAMAGE / S', 'SCHADEN / S', '与ダメージ / 秒'), 'TANK': ('TANK • coups ciblés', 'TANK • targeted hits', 'TANK • gezielte Treffer', 'タンク • 単体被弾数'), 'HEAL': ('SOINS / S • utiles ≈', 'HEAL / S • effective ≈', 'HEILUNG / S • effektiv ≈', '回復量 / 秒 • 有効 ≈'), 'COMP': ('COMPAGNONS • DPS / HPS', 'COMPANIONS • DPS / HPS', 'BEGLEITER • DPS / HPS', 'バディ・ペット • DPS / HPS'), 'death': ('{n} mort(s)', '{n} death(s)', '{n} Tod(e)', '戦闘不能 {n} 回'), 'raw_hps': ('{n:.0f} HPS bruts', '{n:.0f} raw HPS', '{n:.0f} HPS brutto', '{n:.0f} 総HPS'), 'taken': ('{n:,} reçus', '{n:,} damage taken', '{n:,} erlitt. Schaden', '被ダメージ {n:,}'), 'wait': ('En attente d’un combat…', 'Waiting for combat…', 'Warte auf Kampf…', '戦闘待機中…'), 'combat': ('{n} joueurs • {time} de combat • {state}', '{n} players • {time} combat • {state}', '{n} Spieler • {time} Kampf • {state}', '{n} 人 • 戦闘 {time} • {state}'), 'live': ('EN COURS', 'LIVE', 'AKTIV', '戦闘中'), 'last': ('DERNIER', 'LAST', 'LETZTER', '直近'), 'no_comp': ('Aucun compagnon en combat dans les logs.', 'No companion combat in the logs.', 'Keine Begleiterkämpfe im Log.', 'ログにバディ・ペットの戦闘なし。'), 'footer': ('{prev}/{next} catégories • {toggle} masquer • {quit} quitter', '{prev}/{next} categories • {toggle} hide • {quit} exit', '{prev}/{next} Kategorien • {toggle} ausbl. • {quit} Ende', '{prev}/{next} 切替 • {toggle} 非表示 • {quit} 終了'), 'mode_TOP': ('Global', 'Global', 'Gesamt', '総合'), 'mode_DPS': ('DPS', 'DPS', 'DPS', 'DPS'), 'mode_TANK': ('TANK', 'TANK', 'TANK', 'タンク'), 'mode_HEAL': ('HEAL', 'HEAL', 'HEILUNG', 'ヒーラー'), 'mode_COMP': ('COMP.', 'COMP.', 'BEGL.', 'バディ')}
LOCAL_KEYS={'en': {8: 'Backspace', 9: 'Tab', 13: 'Enter', 32: 'Space', 33: 'PgUp', 34: 'PgDn', 35: 'End', 36: 'Home', 37: 'Left', 38: 'Up', 39: 'Right', 40: 'Down', 45: 'Ins', 46: 'Del'}, 'de': {8: 'Rücktaste', 9: 'Tab', 13: 'Enter', 32: 'Leertaste', 33: 'Bild↑', 34: 'Bild↓', 35: 'Ende', 36: 'Pos1', 37: 'Links', 38: 'Oben', 39: 'Rechts', 40: 'Unten', 45: 'Einfg', 46: 'Entf'}, 'ja': {8: 'Backspace', 9: 'Tab', 13: 'Enter', 32: 'Space', 33: 'PgUp', 34: 'PgDn', 35: 'End', 36: 'Home', 37: '←', 38: '↑', 39: '→', 40: '↓', 45: 'Ins', 46: 'Del'}}
I18N.update({'stats_tab': ('Affichage', 'Display', 'Anzeige', '表示'), 'show_details': ('Fiche joueur', 'Player details', 'Spielerdetails', 'プレイヤー詳細'), 'show_mvp': ('Podium MVP', 'MVP podium', 'MVP-Podium', 'MVP表彰'), 'auto_mvp': ('MVP auto', 'Auto MVP', 'MVP automatisch', '自動MVP'), 'mvp_art': ('Sprites MVP', 'MVP sprites', 'MVP-Sprites', 'MVPドット絵'), 'detail_heal': ('Soins', 'Healing', 'Heilung', '回復'), 'detail_crit': ('Critiques', 'Critical hits', 'Kritische Treffer', 'クリティカル'), 'detail_taken': ('Dégâts reçus', 'Damage taken', 'Erlitt. Schaden', '被ダメージ'), 'detail_deaths': ('Morts', 'Deaths', 'Tode', '戦闘不能'), 'detail_skills': ('Compétences', 'Abilities', 'Fertigkeiten', 'アクション'), 'detail_dps': ('Dégâts', 'Damage', 'Schaden', '与ダメージ'), 'mode_MVP': ('MVP', 'MVP', 'MVP', 'MVP'), 'mode_detail': ('FICHE', 'DETAIL', 'DETAIL', '詳細'), 'back': ('‹ Retour', '‹ Back', '‹ Zurück', '‹ 戻る'), 'hit_crit': ('Critiques dégâts / soins', 'Damage / heal crits', 'Schadens-/Heilkrits', 'ダメージ／回復 クリ率'), 'totals_dps': ('{n:,} dégâts • {rate:.0f} DPS', '{n:,} damage • {rate:.0f} DPS', '{n:,} Schaden • {rate:.0f} DPS', '与ダメージ {n:,} • {rate:.0f} DPS'), 'totals_heal': ('{n:,} soins • {rate:.0f} HPS bruts', '{n:,} healing • {rate:.0f} raw HPS', '{n:,} Heilung • {rate:.0f} HPS brutto', '回復量 {n:,} • {rate:.0f} 総HPS'), 'effective_hps': ('≈ {rate:.0f} HPS utiles', '≈ {rate:.0f} effective HPS', '≈ {rate:.0f} eff. HPS', '≈ {rate:.0f} 有効HPS'), 'skills_head': ('COMPÉTENCES • dégâts / soins', 'ABILITIES • damage / healing', 'FERTIGKEITEN • Schaden / Heilung', 'アクション • ダメージ／回復'), 'dot': ('Dégâts périodiques', 'Damage over time', 'Schaden über Zeit', '継続ダメージ'), 'hot': ('Soins périodiques', 'Healing over time', 'Heilung über Zeit', '継続回復'), 'victory': ('VICTOIRE • MVP PAR RÔLE', 'VICTORY • MVP BY ROLE', 'SIEG • MVP PRO ROLLE', '勝利 • ロール別MVP'), 'provisional': ('MVP PROVISOIRE', 'PROVISIONAL MVP', 'VORLÄUFIGER MVP', '暫定MVP'), 'hits': ('{n} coups ciblés', '{n} targeted hits', '{n} gezielte Treffer', '単体被弾 {n} 回'), 'mvp_empty': ('Aucun résultat pour ce rôle', 'No result for this role', 'Keine Daten für diese Rolle', '該当ロールのデータなし'), 'crit_hint': ('Critiques : impacts directs uniquement.', 'Crits: direct impacts only.', 'Krits: nur direkte Treffer.', 'クリ率：直接効果のみ。'), 'detail_hint': ('Molette : défiler • Retour : classement', 'Wheel: scroll • Back: ranking', 'Rad: scrollen • Zurück: Rangliste', 'ホイール：スクロール • 戻る：順位')})
I18N.update({
"HEAL":("SOINS / S • bruts","HEAL / S • raw","HEILUNG / S • brutto","回復 / 秒・総量"),
"no_comp":("Aucun chocobo en combat.","No chocobo in combat.","Kein Chocobo im Kampf.","戦闘中のバディはいません。"),
"init_direct":("En attente des données du jeu.","Waiting for game data.","Warte auf Spieldaten.","ゲームデータ待機中"),
"partial_direct":("Données partielles : identité/zone à confirmer.","Partial data: identity/zone unconfirmed.","Teildaten: Identität/Zone unbestätigt.","部分データ：キャラクター・ゾーン未確定"),
"direct_unavailable":("Flux Deucalion absent • nouvelle tentative…","Direct stream unavailable • retrying…","Datenstrom nicht verfügbar • neuer Versuch…","直接接続不可・再試行中…"),
"direct_version":("Version du jeu non validée.","Game version not validated.","Spielversion nicht validiert.","ゲームバージョン未検証。"),
"direct_connect":("Connexion au flux direct…","Connecting to direct stream…","Verbindung zum Datenstrom…","直接接続中…"),
"updates":("Mises à jour","Updates","Updates","更新"),
"version_installed":("Installée : {v}","Installed: {v}","Installiert: {v}","インストール済み: {v}"),
"version_latest":("Publiée : {v}","Published: {v}","Veröffentlicht: {v}","公開版: {v}"),
"update_refresh":("Vérifier maintenant","Check now","Jetzt prüfen","今すぐ確認"),
"update_idle":("Vérification disponible.","Check available.","Prüfung verfügbar.","更新確認可能。"),
"update_checking":("Vérification en cours…","Checking…","Prüfe…","確認中…"),
"update_current":("Deucalion est à jour.","Deucalion is up to date.","Deucalion ist aktuell.","最新版です。"),
"update_newer":("Nouvelle version • compatibilité à vérifier","New version • compatibility must be checked","Neue Version • Kompatibilität prüfen","新版あり・互換性要確認"),
"update_older":("Version locale plus récente que la publication.","Local version is newer than release.","Lokale Version ist neuer.","ローカル版の方が新しいです。"),
"update_error":("Vérification impossible • réessaie.","Could not check • retry.","Prüfung fehlgeschlagen • erneut versuchen.","確認失敗・再試行してください。"),
"update_no_auto":("Aucun téléchargement ni remplacement automatique.","No automatic download or replacement.","Kein automatischer Download oder Austausch.","自動ダウンロード・置換なし。"),
"update_checked":("Vérifié à {t}","Checked at {t}","Geprüft um {t}","確認時刻: {t}"),

"collector_start":("Initialisation de Deucalion…","Starting Deucalion…","Deucalion wird initialisiert…","Deucalion 初期化中…"),
"collector_failed":("Deucalion indisponible • vérifie le jeu et l’autorisation Windows, puis relance.","Deucalion unavailable • check game and Windows permission, then restart.","Deucalion nicht verfügbar • Spiel prüfen, neu starten.","Deucalion 接続不可・ゲームを確認後再起動。"),
"received_heal":("{n:,} soins reçus","{n:,} healing received","{n:,} Heilung erhalten","{n:,} 被回復量"),
})
I18N.update({
"history":("HIST.","HISTORY","VERLAUF","履歴"),
"history_title":("Historique des combats","Combat history","Kampfverlauf","戦闘履歴"),
"history_empty":("Aucun combat enregistré pour le moment.","No recorded fights yet.","Noch keine Kämpfe aufgezeichnet.","記録された戦闘はありません。"),
"history_actor":("Nom","Name","Name","名前"),
"history_dps":("DPS","DPS","DPS","DPS"),
"history_hps":("HPS","HPS","HPS","HPS"),
"history_taken":("Dégâts reçus","Damage taken","Schaden erl.","被ダメージ"),
"history_damage":("Dégâts","Damage","Schaden","与ダメージ"),
"history_heal":("Soins","Healing","Heilung","回復"),
"history_received_heal":("Soins reçus","Heal received","Heilung erl.","被回復"),
"history_deaths":("KO","KO","KO","戦闘不能"),
"history_crit":("Crit %","Crit %","Krit %","クリ率"),
"history_type":("Type","Type","Typ","種類"),
"history_job":("Job","Job","Job","ジョブ"),
"history_player":("Joueur","Player","Spieler","プレイヤー"),
"history_monster":("Monstre","Monster","Monster","モンスター"),
"history_companion":("Compagnon","Companion","Begleiter","バディ"),
"history_count":("{n} acteurs","{n} actors","{n} Akteure","{n} 体"),
"history_note":("Soins bruts • acteurs observés","Raw healing • observed actors","Bruttoheilung • beobachtete Akteure","回復量・観測対象"),
"history_session":("Historique temporaire (stockage indisponible).","Temporary history (storage unavailable).","Temporärer Verlauf (Speicher nicht verfügbar).","一時履歴（保存不可）。"),
"history_actions":("Compétences • dégâts / soins","Actions • damage / heal","Aktionen • Schaden / Heilung","アクション・ダメージ/回復"),
})
I18N.update({
"mode_FARM":("MÉTIERS","PROFESSIONS","HANDWERK","製作・採集"),
"farm_world":("Monde","World","Welt","\u30ef\u30fc\u30eb\u30c9"),
"farm_datacenter":("Centre de donn\u00e9es","Data center","Datenzentrum","\u30c7\u30fc\u30bf\u30bb\u30f3\u30bf\u30fc"),
"farm_pick_world":("Choisir","Choose","W\u00e4hlen","\u9078\u629e"),
"farm_job":("M\u00e9tier : {job}","Job: {job}","Beruf: {job}","\u30b8\u30e7\u30d6: {job}"),
"farm_resource":("Ressource","Item","Material","\u7d20\u6750"),
"farm_trade":("M\u00e9tiers","Jobs","Berufe","\u8077"),
"farm_qty":("Qt\u00e9","Qty","Menge","\u6570"),
"farm_total":("Total","Total","Gesamt","\u5408\u8a08"),
"farm_units":("unit\u00e9s","units","St\u00fcck","\u500b"),
"farm_value":("Valeur estim\u00e9e","Estimated value","Gesch\u00e4tzter Wert","\u63a8\u5b9a\u4fa1\u5024"),
"farm_direct":("Dernier gain direct : {when}","Last direct gain: {when}","Letzter direkter Ertrag: {when}","\u6700\u7d42\u63a1\u96c6: {when}"),
"farm_lastwrite":("Journal : {when} (par lots)","Log: {when} (batched)","Log: {when} (blockweise)","\u30ed\u30b0: {when}"),
"farm_since":("Session depuis {when}.","Session since {when}.","Sitzung seit {when}.","\u30bb\u30c3\u30b7\u30e7\u30f3: {when}"),
"farm_delayed":("Journal du jeu : mise \u00e0 jour par lots.","Game log: updates in batches.","Spiellog: Aktualisierung in Bl\u00f6cken.","\u30ed\u30b0\u306f\u4e00\u62ec\u66f4\u65b0"),
"farm_reset":("R\u00e9initialiser","Reset","Zur\u00fccksetzen","\u30ea\u30bb\u30c3\u30c8"),
"farm_confirm_reset":("Confirmer ?","Confirm?","Best\u00e4tigen?","\u78ba\u8a8d?"),
"farm_wait":("En attente de r\u00e9coltes ou crafts.","Waiting for gathering or crafting.","Warte auf Sammeln oder Herstellung.","\u63a1\u96c6\u30ed\u30b0\u5f85\u6a5f\u4e2d"),
"farm_click":("Clic : comparer les mondes du centre. Prix hors taxes.","Click an item: compare worlds in the DC.","Material anklicken: Welten vergleichen.","\u7d20\u6750\u3092\u30af\u30ea\u30c3\u30af\u3057\u6bd4\u8f03"),
"farm_compare_note":("Gils/u : annonces vs ventes, \u00e9cart brut vers ton monde.","Gils/u: listings vs sales, gross gap to your world.","Gils/u: Angebote vs Verk\u00e4ufe, Bruttodifferenz.","\u8ca9\u58f2\u4fa1\u683c\u6bd4\u8f03"),
"farm_buy":("Achat Gils/u","Buy Gils/u","Kauf Gils/u","\u8cfc\u5165"),
"farm_sell":("Vente moy.","Avg sale","Verkauf","\u5e73\u5747"),
"farm_margin":("Ecart brut","Gross gap","Brutto","\u5dee\u984d"),
})
I18N["credit"]=("Développé par {name}", "Developed by {name}", "Entwickelt von {name}", "開発: {name}")
DISPLAY_DEFAULTS={key:True for key in ('show_details', 'show_mvp', 'auto_mvp', 'mvp_art', 'detail_dps', 'detail_heal', 'detail_crit', 'detail_taken', 'detail_deaths', 'detail_skills')}
LANG_INDEX={lang:i for i,lang in enumerate(LANGUAGES)}
I18N.update({
"wait_deucalion":("En attente de Deucalion","Waiting for Deucalion","Warte auf Deucalion","Deucalion \u3092\u5f85\u6a5f\u4e2d"),
"wait_battle":("En attente d'un combat","Waiting for combat","Warte auf Kampf","\u6226\u95d8\u3092\u5f85\u6a5f\u4e2d"),
"wait_damage":("En attente de d\u00e9g\u00e2ts","Waiting for damage","Warte auf Schaden","\u653b\u6483\u3092\u5f85\u6a5f\u4e2d"),
"wait_tank":("En attente de d\u00e9g\u00e2ts encaiss\u00e9s","Waiting for damage taken","Warte auf erlittenen Schaden","\u88ab\u30c0\u30e1\u30fc\u30b8\u3092\u5f85\u6a5f\u4e2d"),
"wait_heal":("En attente de soins","Waiting for healing","Warte auf Heilung","\u56de\u5fa9\u3092\u5f85\u6a5f\u4e2d"),
"wait_companion":("En attente du compagnon","Waiting for companion","Warte auf Begleiter","\u76f8\u68d2\u3092\u5f85\u6a5f\u4e2d"),
"wait_harvest":("En attente d'une r\u00e9colte","Waiting for a harvest","Warte auf Ernte","\u63a1\u96c6\u3092\u5f85\u6a5f\u4e2d"),
"wait_craft":("En attente d'un craft","Waiting for crafting","Warte auf Herstellung","\u88fd\u4f5c\u3092\u5f85\u6a5f\u4e2d"),
"wait_farm":("En attente de r\u00e9colte ou craft","Waiting for gathering or crafting","Warte auf Sammeln oder Herstellung","\u63a1\u96c6\u30fb\u88fd\u4f5c\u3092\u5f85\u6a5f\u4e2d"),
"tab_combat":("Combat","Combat","Kampf","\u6226\u95d8"),
"tab_farm":("Métiers","Professions","Handwerk","製作・採集"),
})
I18N.update({
"cache_tab":("Cache","Cache","Cache","\u30ad\u30e3\u30c3\u30b7\u30e5"),
"cache_disk":("Cache disque","Disk cache","Festplatten-Cache","\u30c7\u30a3\u30b9\u30af"),
"cache_memory":("Cache march\u00e9 (RAM, estim.)","Market cache (RAM, est.)","Marktcache (RAM, gesch.)","\u5e02\u5834\u30ad\u30e3\u30c3\u30b7\u30e5 (RAM)"),
"cache_clear":("Vider les caches","Clear caches","Caches leeren","\u30ad\u30e3\u30c3\u30b7\u30e5\u3092\u6d88\u53bb"),
"cache_confirm":("Confirmer le vidage ?","Confirm clearing?","Leeren best\u00e4tigen?","\u6d88\u53bb\u3092\u78ba\u8a8d?"),
"cache_safe":("Historique, Farm et r\u00e9glages conserv\u00e9s.","History, Farm and settings preserved.","Verlauf, Farm und Einstellungen bleiben.","\u5c65\u6b74\u30fb\u53ce\u96c6\u30fb\u8a2d\u5b9a\u3092\u4fdd\u6301"),
"cache_done":("Caches vid\u00e9s.","Caches cleared.","Caches geleert.","\u30ad\u30e3\u30c3\u30b7\u30e5\u6d88\u53bb\u6e08\u307f"),
"cache_error":("Vidage partiel : {n} fichier(s) bloqu\u00e9(s).","Partial clear: {n} locked file(s).","Teilweise: {n} Datei(en) gesperrt.","\u4e00\u90e8\u30d5\u30a1\u30a4\u30eb: {n}"),
})
I18N.update({
"zone_init_hint":("Donn\u00e9es partielles : change de zone.","Partial data: change zones.","Teildaten: Gebiet wechseln.","\u30c7\u30fc\u30bf\u4e0d\u5b8c\u5168\u30fb\u30a8\u30ea\u30a2\u79fb\u52d5"),
"zone_init_wait":("Change de zone pour tout initialiser.","Change zones to complete initialization.","Gebiet wechseln, um Daten zu laden.","\u30a8\u30ea\u30a2\u79fb\u52d5\u3067\u521d\u671f\u5316"),
})
I18N.update({"zone_current":("Actuelle : {zone}","Current: {zone}","Aktuell: {zone}","\u73fe\u5728: {zone}")})
I18N.update({
"toggle":("R\u00e9duire / restaurer","Minimize / restore","Minimieren / wiederherstellen","\u6700\u5c0f\u5316 / \u5143\u306b\u623b\u3059"),
"footer":("{prev}/{next} cat\u00e9gories \u2022 {toggle} r\u00e9duire \u2022 {quit} quitter","{prev}/{next} categories \u2022 {toggle} minimize \u2022 {quit} exit","{prev}/{next} Kategorien \u2022 {toggle} minimieren \u2022 {quit} Ende","{prev}/{next} \u5207\u66ff \u2022 {toggle} \u6700\u5c0f\u5316 \u2022 {quit} \u7d42\u4e86"),
})
I18N.update({
    "stat_damage":("Dégâts","Damage","Schaden","ダメージ"),
    "stat_heal":("Soins","Healing","Heilung","回復"),
    "stat_taken":("Reçus","Taken","Erlitten","被ダメ"),
    "stat_targets":("Ciblés","Targeted","Gezielt","被弾"),
    "stat_oh_unknown":("Overheal : N/D","Overheal: N/A","Overheal: k.A.","Overheal: 不明"),
    "stat_oh_explain":("Overheal : PV avant/après non confirmés.","Overheal: before/after HP not confirmed.","Overheal: vorherige/nachfolgende LP unbestätigt.","Overheal: HP前後は未確認"),
    "stat_crit":("Crit","Crit","Krit","Crit"),
    "stat_direct":("Direct","Direct","Direkt","DH"),
    "history_direct_pct":("Direct %","Direct %","Direkt %","DH %"),
    "history_dtps":("DTPS","DTPS","DTPS","DTPS"),
    "history_single":("Coups ciblés","Targeted hits","Gezielte Treffer","被弾"),
    "history_overheal":("Overheal %","Overheal %","Overheal %","Overheal %"),
    "history_ehps":("HPS utiles","Effective HPS","Effektive HPS","有効HPS"),
})
I18N.update({
"zone_unknown":("Zone inconnue","Unknown zone","Unbekanntes Gebiet","不明なエリア"),
"zone_number":("Zone #{id}","Zone #{id}","Gebiet #{id}","エリア #{id}"),
"self_pending":("Vous (nom en attente)","You (name pending)","Du (Name ausstehend)","自分（名前待機中）"),
"monster_number":("Monstre #{id}","Monster #{id}","Monster #{id}","モンスター #{id}"),
"item_number":("Objet #{id}","Item #{id}","Gegenstand #{id}","アイテム #{id}"),
"action_number":("Action #{id}","Action #{id}","Aktion #{id}","アクション #{id}"),
"market_untradeable":("Non négociable","Untradeable","Nicht handelbar","取引不可"),
"market_world_missing":("Monde ?","World?","Welt?","ワールド？"),
"flag_hint":("Survole un drapeau pour voir la langue.","Hover a flag to see the language.","Zeige auf eine Flagge, um die Sprache zu sehen.","旗にカーソルを合わせると言語名を表示します。"),
"language_choose":("Choisir la langue","Choose language","Sprache auswählen","言語を選択"),
"confirm":("OK","OK","OK","OK"),
"unavailable":("N/D","N/A","k.A.","不明"),
"game_data_note":("Noms du jeu en anglais si aucune traduction officielle n'existe.","Game names use English when no official translation exists.","Spielnamen auf Englisch, wenn keine offizielle Übersetzung vorliegt.","ゲーム内名称は公式訳がない場合、英語で表示します。"),
"button_language":("Langue","Language","Sprache","言語"),
"chocobo_name":("Chocobo","Chocobo","Chocobo","チョコボ"),
})
LOCALE_DIR=Path(__file__).parent/"engine"/"locales"
def load_locales():
    try:manifest=json.loads((LOCALE_DIR/"languages.json").read_text(encoding="utf-8"))
    except (OSError,ValueError):manifest={"en":["gb","English"],"fr":["fr","Français"],"de":["de","Deutsch"],"ja":["jp","日本語"]}
    catalogs={};available={}
    fmt=string.Formatter()
    def fields(text):return sorted((k,s,c) for _,k,s,c in fmt.parse(text) if k is not None)
    for lang,meta in manifest.items():
        if lang in LANG_INDEX:
            available[lang]=meta;continue
        try:
            table=json.loads((LOCALE_DIR/(lang+".json")).read_text(encoding="utf-8"))
            if not set(table).issubset(I18N) or set(I18N)-{k for k in I18N if k.startswith(("personal_","coach_","recipe_"))}-set(table) or any(not isinstance(v,str) or not v.strip() or "\n" in v or fields(v)!=fields(I18N[k][1]) for k,v in table.items()):continue
            catalogs[lang]=table;available[lang]=meta
        except (OSError,TypeError,ValueError,KeyError):continue
    return available,catalogs
LOCALE_META,LOCALE_CATALOGS=load_locales()
# New optional strings fall back to English in the existing translated catalogs.
I18N.update({
    "stat_oh_sample":("des soins v\u00e9rifi\u00e9s","of healing checked","der Heilung gepr\u00fcft","\u56de\u5fa9\u78ba\u8a8d\u6e08\u307f"),
    "stat_oh_partial":("Partiel","Partial","Teilweise","\u4e00\u90e8"),
    "luciole_update_current":("\u00c0 jour","Up to date","Aktuell","\u6700\u65b0"),
    "luciole_update_newer":("Relancer Luciole.exe pour la mise \u00e0 jour","Reopen Luciole.exe to update","Luciole.exe zum Update neu starten","Luciole.exe\u3092\u518d\u8d77\u52d5\u3057\u3066\u66f4\u65b0"),
    "personal_title":("BILAN PERSONNEL","PERSONAL REVIEW","PERSÖNLICHE AUSWERTUNG","個人レポート"),
    "personal_actions":("Actions observées / min","Observed actions/min","Beobachtete Aktionen/min","観測アクション/分"),
    "personal_gap":("Plus long intervalle observé","Longest observed gap","Längste beobachtete Pause","最長の観測間隔"),
    "personal_gaps":("Intervalles > 5 s","Gaps > 5 s","Pausen > 5 s","5秒超の間隔"),
    "personal_ko":("K.O. observés","Observed KOs","Beobachtete K.O.","戦闘不能"),
    "personal_no_ko":("Aucun K.O. observé","No observed KOs","Keine beobachteten K.O.","戦闘不能なし"),
    "personal_review":("Intervalles à revoir selon le combat","Review gaps in fight context","Pausen im Kampfkontext prüfen","戦闘状況を確認"),
    "personal_note":("Dégâts / soins ; hors attaques auto.","Damage/healing; excludes auto-attacks.","Schaden/Heilung; ohne Autoangriffe.","ダメージ・回復、自動攻撃除外"),
    "recipe_library":("Catalogue","Catalog","Katalog","カタログ"),
    "recipe_resources":("Ressources","Resources","Rohstoffe","素材"),
    "recipe_job_16":("Mineur","Miner","Minenarbeiter","採掘師"),
    "recipe_job_17":("Botaniste","Botanist","Gärtner","園芸師"),
    "recipe_job_18":("Pêcheur","Fisher","Fischer","漁師"),
    "recipe_resource_count":("{n} ressources","{n} resources","{n} Rohstoffe","{n}素材"),
    "recipe_demand_high":("DEMANDE","HIGH","GEFRAGT","高需要"),
    "recipe_demand_24":("24 h : {units} u. / {sales} ventes","24 h: {units} units / {sales} sales","24 h: {units} Stk. / {sales} Käufe","24h: {units}個 / {sales}回"),
    "recipe_demand_14":("14 j : {days}/14 jours forts | méd. {median} u./j","14 d: {days}/14 strong days | median {median} u/day","14 T: {days}/14 starke Tage | Median {median}/T","14日: {days}/14日 | 中央{median}個/日"),
    "recipe_demand_rule":("Fort : 50+ unités et 5+ ventes, 10 jours sur 14 (observés).","High: 50+ units and 5+ sales on 10 of 14 observed days.","Hoch: 50+ Stk. und 5+ Käufe an 10 von 14 Tagen.","14日中10日で数量50+、取引5+"),
    "recipe_demand_partial":("Historique partiel ou ancien","Partial or stale history","Teilweiser/alter Verlauf","一部・古い履歴"),
    "recipe_demand_wait":("Analyse des ventes 14 j","Analyzing 14-day sales","14-Tage-Analyse","14日分分析"),
    "recipe_demand_filter":("Demande","Demand","Nachfrage","需要"),
    "recipe_demand_progress":("{done}/{total} vérifiés | {n} forts","{done}/{total} checked | {n} high","{done}/{total} geprüft | {n} hoch","{done}/{total}確認 | {n}高需要"),
    "recipe_demand_failed":("{n} donnée(s) indisponible(s)","{n} unavailable","{n} nicht verfügbar","{n}件不明"),
    "recipe_favorites":("Favoris","Favorites","Favoriten","お気に入り"),
    "recipe_catalog":("Recettes","Recipes","Rezepte","レシピ"),
    "recipe_choose_job":("Choisis un métier","Choose a craft","Handwerk wählen","製作職を選択"),
    "recipe_count":("{n} recettes","{n} recipes","{n} Rezepte","{n}レシピ"),
    "recipe_search":("Rechercher","Search","Suchen","検索"),
    "recipe_job_8":("Menuisier","Carpenter","Zimmerer","木工師"),
    "recipe_job_9":("Forgeron","Blacksmith","Grobschmied","鍛冶師"),
    "recipe_job_10":("Armurier","Armorer","Plattner","甲冑師"),
    "recipe_job_11":("Orfèvre","Goldsmith","Goldschmied","彫金師"),
    "recipe_job_12":("Tanneur","Leatherworker","Gerber","革細工師"),
    "recipe_job_13":("Couturier","Weaver","Weber","裁縫師"),
    "recipe_job_14":("Alchimiste","Alchemist","Alchemist","錬金術師"),
    "recipe_job_15":("Cuisinier","Culinarian","Gourmet","調理師"),
    "recipe_level":("Niv. {n}","Lv. {n}","St. {n}","Lv. {n}"),
    "recipe_cost":("Coût ingrédients NQ","NQ ingredient cost","NQ-Materialkosten","NQ素材費"),
    "recipe_revenue":("Valeur produite","Output value","Ergebniswert","製品価値"),
    "recipe_margin":("Marge brute","Gross margin","Bruttomarge","粗利益"),
    "recipe_materials":("Ingrédients","Ingredients","Materialien","素材"),
    "recipe_note":("Estimation hors taxes, d'après les ventes.","Sales-based estimate, before tax.","Verkaufsschätzung vor Steuern.","売上推定、税別"),
    "recipe_unavailable":("Catalogue absent : lance Setup.cmd.","Catalog missing: run Setup.cmd.","Katalog fehlt: Setup.cmd starten.","Setup.cmdを実行"),
    "recipe_no_results":("Aucune recette trouvée.","No recipes found.","Keine Rezepte gefunden.","該当レシピなし"),
    "coach_character":("Mon personnage","My character","Mein Charakter","自分のキャラ"),
    "coach_choose":("Choisis ton personnage dans l'historique.","Choose your character from history.","Wähle deinen Charakter im Verlauf.","履歴から自分を選択"),
    "coach_legacy":("Ancien relevé | {metric} | {ko} KO","Earlier record | {metric} | {ko} KO","Alter Kampf | {metric} | {ko} KO","旧データ | {metric} | {ko} KO"),
    "coach_empty":("Aucun bilan enregistré. Fais un combat.","No personal review yet. Enter combat.","Noch keine Auswertung. Kämpfe zuerst.","戦闘レポートなし"),
    "coach_coverage":("{n}/{total} combats analysables","{n}/{total} fights with review","{n}/{total} Kämpfe auswertbar","分析可能 {n}/{total}"),
    "coach_sessions":("{n} combats | {safe} sans K.O.","{n} fights | {safe} without KO","{n} Kämpfe | {safe} ohne K.O.","{n}戦 | {safe}戦 K.O.なし"),
    "coach_rate":("Actions/min moy. : {rate} ({n} combats)","Mean actions/min: {rate} ({n} fights)","Aktionen/min: {rate} ({n} Kämpfe)","平均アクション/分 {rate} ({n}戦)"),
    "coach_record":("{rate} act/min | {gap} s max | {ko} KO","{rate} act/min | {gap}s max | {ko} KO","{rate} Akt/min | {gap}s max | {ko} KO","{rate}/分 | {gap}秒 | {ko} KO"),
    "coach_caution":("Compare des combats similaires, pas les niveaux.","Compare similar fights, not raw levels.","Vergleiche nur ähnliche Kämpfe.","同じ種類の戦闘を比較"),
    "personal_limit":("Observation partielle, pas une note de rotation.","Partial observation, not a rotation score.","Teilbeobachtung, keine Rotationsnote.","部分観測、回しの評価ではない"),
})
I18N.update({
    "farm_native_deferred":("Suivi direct · journal après fermeture du jeu","Live tracking · logs after game exit","Live · Log nach Spielende","ライブ追跡・終了後ログ"),
    "coach_job_reference":("Repère du job","Job priority","Job-Priorität","ジョブの基本"),
    "coach_reference_drk":("Entretiens Ténèbres avec tes attaques de ténèbres. Garde des PM pour Nuit noire si débloquée, et évite de saturer ta jauge.","Maintain Darkside with darkness attacks. Reserve MP for The Blackest Night if unlocked, and avoid gauge overflow.","Dunkle Seite aufrechterhalten; MP für Schwärzeste Nacht reservieren, falls erlernt.","暗黒を維持。ブラックナイト習得済みならMPを確保し、ゲージの過剰蓄積を避ける。"),
    "coach_reference_sam":("Alterne les branches de combo pour obtenir des Sen différents. Sur un boss durable, pense à Higanbana ; trois Sen permettent Midare Setsugekka. Meikyo autorise des exceptions.","Alternate combo branches for distinct Sen. On lasting targets use Higanbana when appropriate; three Sen enable Midare Setsugekka. Meikyo allows exceptions.","Kombozweige für verschiedene Sen wechseln; bei langlebigen Zielen Higanbana, mit drei Sen Midare Setsugekka. Meikyo erlaubt Ausnahmen.","異なる閃をため、長期戦では彼岸花、三閃で乱れ雪月花。明鏡止水は例外。"),
    "coach_reference_rdm":("Utilise un sort court pour déclencher Chaîne magique, puis un sort long instantané. Équilibre mana noire et blanche avant le combo enchanté.","Short cast into Dualcast long spell; balance black and white mana before the enchanted melee combo.","Kurzen Zauber für Doppelzauber nutzen, dann langen spontan wirken. Schwarz- und Weißmana vor Magiekombi ausgleichen.","短詠唱から連続魔の長詠唱へ。黒白マナを均衡させて魔法剣コンボ。"),
    "coach_reference_blm":("Alterne feu astral et glace ombrale : dégâts en feu, récupération de PM en glace. Utilise Feu IV en feu astral si débloqué, sans négliger les déplacements.","Alternate Astral Fire and Umbral Ice for damage and MP recovery. Use Fire IV in Astral Fire when unlocked, while respecting movement.","Astralfeuer und Schatteneis für Schaden und MP wechseln. Feuka in Astralfeuer nutzen, falls erlernt.","アストラルファイアで攻撃、アンブラルブリザードでMP回復。習得済みならファイジャを活用。"),
    "coach_reference_pld":("Regroupe tes actions offensives dans les fenêtres de Combat acharné lorsque possible ; maintiens tes combos hors burst.","Group offensive actions into Fight or Flight windows when possible; maintain combos outside burst.","Angriffe möglichst in Verwegenheit bündeln; Kombinationen außerhalb weiterführen.","ファイト・オア・フライトに攻撃を合わせ、外ではコンボを継続。"),
    "coach_reference_war":("Entretiens le bonus Tempête de l'œil et utilise ta jauge sans la saturer ; garde les défensifs pour les attaques dangereuses.","Maintain Surging Tempest and spend gauge without overcapping; plan defensives for dangerous hits.","Sturmlauf-Bonus halten, Eichung ohne Überlauf ausgeben; Defensiven planen.","シュトルムブレハの与ダメージ上昇を維持し、ビーストゲージをあふれさせない。"),
    "coach_reference_gnb":("Prépare tes cartouches avant Sans pitié et place tes actions offensives dans cette fenêtre si disponibles.","Prepare cartridges before No Mercy and align available offensive actions with that window.","Patronen für Ohne Gnade vorbereiten und Angriffe in dieses Fenster legen.","ノー・マーシー前にソイルを準備し、攻撃アビリティを合わせる。"),
    "coach_reference_whm":("Quand la survie est assurée, utilise tes fenêtres libres pour infliger des dégâts. Adapte les soins à la quantité de PV manquants.","When survival is secure, use free windows for damage; match healing to missing HP.","Wenn alle sicher sind, freie Fenster für Schaden nutzen. Heilung an fehlende LP anpassen.","生存が確保できたら攻撃し、減ったHPに合わせて回復。"),
    "coach_reference_sch":("Anticipe les dégâts avec tes boucliers et ta fée ; privilégie ensuite les dégâts quand le groupe est en sécurité.","Anticipate damage with shields and fairy support; contribute damage when the party is safe.","Schäden mit Schilden und Fee vorbereiten; bei sicherer Gruppe angreifen.","バリアと妖精で先に備え、安全な時は攻撃。"),
    "coach_reference_ast":("Utilise les cartes et tes buffs dans des fenêtres utiles, puis adapte les soins aux dégâts à venir.","Use cards and buffs in useful windows, then plan healing for incoming damage.","Karten und Buffs passend nutzen; Heilung auf kommenden Schaden ausrichten.","カードとバフを適切に使い、次の被弾に備えて回復。"),
    "coach_reference_sge":("Anticipe les dégâts avec tes boucliers ; profite des attaques pour soutenir la cible de Kardia quand c'est possible.","Anticipate damage with shields; attack to support your Kardia target when possible.","Mit Schilden vorbereiten; Angriffe zur Unterstützung des Kardia-Ziels nutzen.","バリアで備え、攻撃でカルディア対象を回復。"),
    "coach_rotation":("ANALYSE DE ROTATION","ROTATION REVIEW","ROTATIONSANALYSE","回し分析"),
    "coach_latest":("Dernier bilan","Latest review","Letzte Analyse","最新分析"),
    "coach_to_review":("À travailler","Review next","Überprüfen","改善ポイント"),
    "coach_strength":("Point fort","Strength","Stärke","良い点"),
    "coach_reference":("Combo repère","Reference combo","Beispiel-Kombo","基本コンボ"),
    "coach_level_safe":("Niv. conseil {level} · synchro normale {cap}","Advice lv. {level} · normal sync {cap}","Hinweis-St. {level} · Sync {cap}","推奨Lv {level} · 同期 {cap}"),
    "coach_gcd_count":("GCD observés","Observed GCDs","GCD beobachtet","観測GCD"),
    "coach_combo_count":("Liens vérifiés","Checked links","Geprüfte Ketten","確認コンボ"),
    "coach_data_note":("Conseils indicatifs : mécaniques, déplacements et buffs peuvent expliquer les écarts.","Review only: mechanics, movement and buffs may explain deviations.","Hinweise: Mechaniken, Bewegung und Buffs können Abweichungen erklären.","参考: ギミック・移動・強化で変化します。"),
    "coach_no_rotation":("Ce combat ancien ne contient pas la séquence des actions. Termine un nouveau combat avec Luciole pour obtenir un conseil de rotation.","This older recording lacks the action sequence. Complete a new fight with Luciole for rotation advice.","Alte Aufzeichnung ohne Aktionsfolge. Für Hinweise einen neuen Kampf abschließen.","旧記録に行動順なし。新しい戦闘で分析できます。"),
    "coach_tip_combo":("{n} lien(s) à vérifier : {action} suit {previous}, mais son prérequis est {expected}. Vérifie les exceptions liées aux buffs.","Review {n} combo link(s): {action} followed {previous}; prerequisite is {expected}. Check buff exceptions.","{n} Ketten prüfen: {action} nach {previous}; erwartet {expected}. Buff-Ausnahmen prüfen.","{n}回確認: {action}の前は{previous}、条件は{expected}。強化効果も確認。"),
    "coach_tip_combo_ok":("{n} liens de combo observés suivent les prérequis. Continue sur cette base.","{n} observed combo links match prerequisites. Keep it up.","{n} beobachtete Ketten passen. Weiter so.","{n}回のコンボ条件が一致。"),
    "coach_tip_cooldown_missing":("{action} non observé(e) : si débloqué(e), pense à l'utiliser lors des fenêtres adaptées (recharge {cd} s).","{action} not observed. If unlocked, use in suitable windows ({cd}s cooldown).","{action} nicht beobachtet. Falls verfügbar, passende Fenster nutzen ({cd}s).","{action}未観測。習得済みなら適切な場面で使用（{cd}秒）。"),
    "coach_tip_cooldown_gap":("{action} : {gap} s entre deux usages pour {cd} s de recharge. Vérifie si tu pouvais le relancer plus tôt.","{action}: {gap}s between uses, {cd}s cooldown. Review whether an earlier use was possible.","{action}: {gap}s Abstand bei {cd}s Abklingzeit. Prüfe frühere Nutzung.","{action}: 使用間隔{gap}秒、再使用{cd}秒。機会を確認。"),
    "coach_tip_gcd_gap":("{n} interruptions de GCD > 5 s (max {gap} s). Vérifie les déplacements et mécaniques avant de conclure à une erreur.","{n} GCD gaps >5s (max {gap}s). Review movement and mechanics before judging.","{n} GCD-Pausen >5s (max. {gap}s). Mechaniken und Bewegung prüfen.","GCD間隔5秒超{n}回（最大{gap}秒）。移動とギミックを確認。"),
    "coach_tip_guard":("Protection personnelle observée sur {n}/{total} coups vérifiés. Anticipe les tankbusters avec tes défensifs ; ce n'est pas une mesure des dégâts évités.","Own protection observed on {n}/{total} checked hits. Plan defensives for tankbusters; not damage prevented.","Eigener Schutz bei {n}/{total} geprüften Treffern. Tankbuster vorbereiten; kein vermiedener Schaden.","確認被弾{total}回中{n}回に自己防御。強攻撃に備える。"),
    "coach_tip_overheal":("Overheal : {over}% sur {coverage}% des soins vérifiés. Ajuste tes soins au besoin réel sans négliger les boucliers ni la survie.","Overheal {over}% on {coverage}% checked. Match healing to need without neglecting shields or survival.","Overheal {over}% bei {coverage}% geprüft. Bedarf, Schilde und Überleben beachten.","確認{coverage}%中の過剰回復{over}%。必要量と生存を重視。"),
    "coach_tip_review":("Pas assez d'écarts vérifiables pour un conseil précis. Enregistre un combat plus long.","Not enough verified deviations for specific advice. Record a longer fight.","Nicht genug überprüfbare Abweichungen. Längeren Kampf aufzeichnen.","具体的な分析には長めの戦闘が必要。"),
    "coach_stats_button":("Statistiques","Statistics","Statistik","統計"),
    "mvp_guard_observed":("Protection perso. sur coups vérifiés","Own protection on checked hits","Schutz bei geprüften Treffern","確認済み被弾の防御"),
    "mvp_shield_observed":("Boucliers observés (pas absorbés)","Shields observed (not absorbed)","Beobachtete Schilde (nicht absorbiert)","観測バリア（吸収量ではない）"),
    "mvp_my_rank":("Ton MVP : {rank} · {score}","Your MVP: {rank} · {score}","Dein MVP: {rank} · {score}","自分のMVP: {rank} · {score}"),
    "mvp_breakdown":("DÉTAIL MVP","MVP BREAKDOWN","MVP-AUSWERTUNG","MVP内訳"),
    "mvp_component":("{label} ({weight} %)","{label} ({weight}%)","{label} ({weight} %)","{label} ({weight}%)"),
    "mvp_part_aggro":("Aggro collective","Team aggro","Team-Aggro","PT敵視"),
    "mvp_part_individual":("Aggro individuelle","Individual aggro","Eigene Aggro","個人敵視"),
    "mvp_part_mitigation":("Mitigation","Mitigation","Mitigation","軽減"),
    "mvp_part_dps":("Dégâts (DPS)","Damage (DPS)","Schaden (DPS)","DPS"),
    "mvp_part_healing":("Soins utiles","Effective healing","Effektive Heilung","有効回復"),
    "mvp_heal_bounds":("HPS utiles : {low}–{high}","Effective HPS: {low}–{high}","Effektive HPS: {low}–{high}","有効HPS: {low}–{high}"),
    "mvp_heal_bound_note":("Score provisoire : borne haute des soins.","Provisional: uses upper healing bound.","Vorläufig: obere Heilgrenze.","暫定: 回復上限を使用"),
    "mvp_missing_note":("Critères manquants exclus du score.","Unavailable criteria excluded from score.","Fehlende Kriterien nicht gewertet.","不明項目は除外"),
    "mvp_aggro_both":("Aggro groupe {group} | perso {own}","Team aggro {group} | own {own}","Team-Aggro {group} | eigen {own}","PT敵視 {group} | 個人 {own}"),
    "mvp_partial_label":("~ Score partiel","~ Partial score","~ Teilwertung","~ 暫定評価"),
    "mvp_aggro":("Aggro auto (tanks) : {value}","Auto aggro (tanks): {value}","Auto-Aggro (Tanks): {value}","AA 敵視 (タンク): {value}"),
    "mvp_mitigation":("Mitigation : {value}","Mitigation: {value}","Mitigation: {value}","軽減: {value}"),
    "mvp_shield":("Boucliers absorbés : {value}","Absorbed shields: {value}","Absorbierte Schilde: {value}","バリア吸収: {value}"),
    "sales_chart":("Courbe","Chart","Kurve","グラフ"),
    "sales_details":("Détails","Details","Details","詳細"),
    "sales_header":("Ventes unitaires · {world} · {q}","Unit sales · {world} · {q}","Stückpreis · {world} · {q}","単価 · {world} · {q}"),
    "sales_count":("{n} ventes / 7 j","{n} sales / 7 d","{n} Verkäufe / 7 T","{n}件 / 7日"),
    "sales_none":("Aucune vente récente pour cette qualité.","No recent sales for this quality.","Keine aktuellen Verkäufe dieser Qualität.","この品質の最近の取引なし。"),
    "sales_point":("{when} · {price} Gils/u · Qté {qty}","{when} · {price} Gils/u · Qty {qty}","{when} · {price} Gils/Stk. · Menge {qty}","{when} · 単価 {price} Gils/u · 数量 {qty}"),
    "sales_loading":("Chargement des ventes…","Loading sales…","Verkäufe werden geladen…","取引を読み込み中…"),
    "sales_unavailable":("Historique indisponible","Sales history unavailable","Verlauf nicht verfügbar","取引履歴なし"),
    "sales_stale":("Données anciennes","Stale data","Veraltete Daten","古いデータ"),
    "combat_location":("Lieu : {zone}","Location: {zone}","Ort: {zone}","場所：{zone}"),
    "team_dps":("DPS groupe","Party DPS","Gruppen-DPS","PT DPS"),
    "team_hps":("HPS groupe","Party HPS","Gruppen-HPS","PT HPS"),
    "team_ko":("K.O. groupe","Party KOs","Gruppen-K.O.","PT KO"),
})
I18N.update(FARM_TOOLS_I18N)
I18N.update(BREADCRUMB_I18N)
I18N.update(DASH_I18N)
I18N.update(PLANNER_I18N)
I18N.update(LEVEL_I18N)
I18N.update({
    "return_keyboard":("Retour au jeu (clavier)","Return to game (keyboard)","Zurück zum Spiel (Tastatur)","ゲームに戻る（キーボード）"),
    "return_controller":("Retour au jeu (manette)","Return to game (controller)","Zurück zum Spiel (Controller)","ゲームに戻る（コントローラー）"),
    "return_controller_desc":("Stick gauche (XInput)","Left stick (XInput)","Linker Stick (XInput)","左スティック（XInput）"),
})
LANGUAGES={lang:meta[1] for lang,meta in LOCALE_META.items()}
def tr(lang,token,**values):
    if lang in LOCALE_CATALOGS and token in ("tab_farm","mode_FARM"):token="farm_trade"
    if lang in LOCALE_CATALOGS and token in LOCALE_CATALOGS[lang]:
        label=LOCALE_CATALOGS[lang][token].format(**values)
        return re.sub(r"\bG\s*/\s*", "Gils/",label) if token in ("farm_buy","farm_compare_note") else label
    return I18N[token][LANG_INDEX.get(lang,LANG_INDEX["en"])].format(**values)
def game_lang(lang):return lang if lang in ("en","fr","de","ja") else "en"
@functools.lru_cache(maxsize=4)
def game_catalog(lang):
    try:return json.loads(gzip.decompress((Path(__file__).parent/"engine"/("game_names_"+lang+".json.gz")).read_bytes()).decode("utf-8"))
    except (OSError,ValueError):return {}
def game_lookup(lang,kind,ident):
    return game_catalog(game_lang(lang)).get(kind,{}).get(str(ident)) or game_catalog("en").get(kind,{}).get(str(ident))
@functools.lru_cache(maxsize=6)
def game_reverse(kind,lang):
    rev=collections.defaultdict(list)
    for ident,label in game_catalog(lang).get(kind,{}).items():rev[label].append(ident)
    return dict(rev)
def translated_game_name(lang,kind,ident=None,old=None):
    if ident not in (None,"","unknown"):
        value=game_lookup(lang,kind,ident)
        if value:return value
    if old:
        # Legacy summaries used French names; match only unambiguous exact names.
        for source in ("fr","en"):
            keys=game_reverse(kind,source).get(old,[])
            names={game_lookup(lang,kind,key) for key in keys}
            if len(names)==1 and None not in names:return next(iter(names))
    key={"zones":"zone_number","actions":"action_number","npc":"monster_number"}[kind]
    if ident not in (None,"","unknown"):return tr(lang,key,id=ident)
    if kind=="zones" and old in (None,"","Zone inconnue","Unknown zone"):return tr(lang,"zone_unknown")
    if old:
        match=re.fullmatch(r"(?:Zone|Monstre|Monster|Action) #(\d+)",old)
        if match:return tr(lang,key,id=match[1])
    return old or tr(lang,"unavailable")

def load_keybinds(candidate):
    """Discard legacy quit bindings while preserving supported shortcuts."""
    loaded=dict(DEFAULT_KEYS)
    if isinstance(candidate,dict):
        for action,default in DEFAULT_KEYS.items():
            value=candidate.get(action,default)
            if isinstance(value,(list,tuple)) and len(value)==2 and type(value[0]) is int and value[0] in KEY_NAMES and type(value[1]) is int and 0<=value[1]<=7:
                loaded[action]=tuple(value)
    return loaded if len(set(loaded.values()))==len(DEFAULT_KEYS) else dict(DEFAULT_KEYS)

def key_name(binding,lang="fr"):
    k,m=binding
    ctrl="Strg" if lang=="de" else "Ctrl"
    shift="Maj" if lang=="fr" else "Umschalt" if lang=="de" else "Shift"
    name=LOCAL_KEYS.get(lang,LOCAL_KEYS["en"] if lang!="fr" else {}).get(k,KEY_NAMES.get(k,str(k)))
    if lang!="fr":
        name=LOCAL_KEYS.get(lang,LOCAL_KEYS["en"]).get(k,{0x10:"Shift",0x11:"Ctrl",0x12:"Alt",0x1B:"Esc",0x14:"Caps Lock"}.get(k,name))
    if 0x60<=k<=0x69 or k in (0x6A,0x6B,0x6D,0x6E,0x6F):
        if lang!="fr":name="Num "+KEY_NAMES[k].split(" ")[-1]
    return "+".join(([ctrl] if m&1 else [])+([shift] if m&2 else [])+(["Alt"] if m&4 else [])+[name])

def set_luciole_app_id():
    """Give the GUI its own Windows taskbar identity, separate from pythonw."""
    if os.name!="nt":return
    try:
        f=ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        f.argtypes=[ctypes.c_wchar_p];f.restype=ctypes.c_long
        f("Ozzlo.Luciole")
    except (AttributeError,OSError):pass

def load_window_icons(user,icon_path):
    """Load both taskbar/window icon sizes from Luciole's original ICO."""
    user.LoadImageW.argtypes=[ctypes.c_void_p,ctypes.c_wchar_p,ctypes.c_uint,ctypes.c_int,ctypes.c_int,ctypes.c_uint]
    user.LoadImageW.restype=ctypes.c_void_p
    icons={}
    for kind,cx,cy in ((0,49,50),(1,11,12)):
        handle=user.LoadImageW(None,str(icon_path),1,user.GetSystemMetrics(cx),user.GetSystemMetrics(cy),0x10)
        if handle:icons[kind]=handle
    return icons

def apply_window_icons(user,hwnd,icons):
    user.SendMessageW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_size_t,ctypes.c_ssize_t]
    user.SendMessageW.restype=ctypes.c_ssize_t
    for kind,handle in icons.items():user.SendMessageW(hwnd,0x0080,kind,handle)

def desktop_bounds(rect, work=True):
    """Bounds of the monitor with the largest intersection, or nearest monitor."""
    from ctypes import wintypes
    class MonitorInfo(ctypes.Structure):
        _fields_=[("cbSize",wintypes.DWORD),("rcMonitor",wintypes.RECT),
                  ("rcWork",wintypes.RECT),("dwFlags",wintypes.DWORD)]
    user=ctypes.windll.user32
    user.MonitorFromRect.argtypes=[ctypes.POINTER(wintypes.RECT),wintypes.DWORD]
    user.MonitorFromRect.restype=ctypes.c_void_p
    user.GetMonitorInfoW.argtypes=[ctypes.c_void_p,ctypes.POINTER(MonitorInfo)]
    user.GetMonitorInfoW.restype=wintypes.BOOL
    handle=user.MonitorFromRect(ctypes.byref(wintypes.RECT(*rect)),2)
    info=MonitorInfo();info.cbSize=ctypes.sizeof(info)
    if handle and user.GetMonitorInfoW(handle,ctypes.byref(info)):
        area=info.rcWork if work else info.rcMonitor
        return area.left,area.top,area.right,area.bottom
    return 0,0,user.GetSystemMetrics(0),user.GetSystemMetrics(1)

def clamp_desktop(x,y,w,h,bounds):
    l,t,r,b=bounds
    return max(l,min(max(l,r-w),x)),max(t,min(max(t,b-h),y))

class Overlay(FarmToolsUI, PlannerDashboard, CoachDashboard, HistoryDashboard, LevelingUI, BreadcrumbUI, ProfessionsDashboard):
    W=400
    # Luciole's visual system: restrained warm dark surfaces, gold only for
    # selection and emphasis, role colors only for data.
    BG="#101113"; CARD="#24262a"; PANEL="#181a1d"; ROW="#181a1d"; MUTED="#969ba5"; TEXT="#f3f0ea"
    GOLD="#d9bc85"; LINE="#292c30"; WARM="#d9bc85"; OWN_BG="#302a22"; OWN_BORDER="#d9bc85"
    SELECTED="#302a22"; TRACK="#292c30"; SUCCESS="#75d9ab"; DANGER="#ee8991"
    SETTINGS=Path(os.environ.get("LOCALAPPDATA",os.environ["APPDATA"]))/"DottyRaidMeterDirect.settings.json"
    from engine import launcher_preferences as LAUNCHER_PREFS
    def __init__(self,reader,preview=False,smoke=False):
        self.reader=reader;self.preview=preview;self.smoke=smoke;self.mode=0;self.enabled=True;self.closing=False
        self.minimized=False;self.maximized=False;self.normal_layout=None;self.window_boxes=[];self.wait_sprite_origin=None
        self.detached=True;self.desktop_pos=None;self.topmost_requested=False;self.last_topmost=None;self.startup_pending=not preview and not smoke
        self.edit=True;self.drag=None;self.scroll_drag=None;self.scrollbars=[];self.rank_regions=[];self.rank_scroll={};self.rank_session=None;self.mvp_scroll=0;self.offset=None;self.game_bounds=None;self.game_hwnd=None
        self.W=400;self.H=600
        self.return_keyboard,self.return_controller=focus_options({});self.window_return=None
        self.bindings=dict(DEFAULT_KEYS);self.settings_open=False;self.capture=None;self.capture_prev=None;self.settings_notice=""
        self.opacity=0.94;self.opacity_drag=False;self.opacity_track=(12,0,100)
        self.language="en";self.show_avatar=True;self.avatar_gender="m";self.farm_anim_start=0;self.settings_tab="general";self.cache_clear_until=0;self.cache_notice=""
        self.role_tab_order=normalize_role_tabs(None);self.role_drag=None
        self.role_tab_boxes=[];self.global_sort_boxes=[];self.global_sort="dps";self.global_desc=True
        self.icons=IconCache(enabled=not preview and not smoke);self.icon_images=collections.OrderedDict()
        self.display=dict(DISPLAY_DEFAULTS);self.detail_key=None;self.detail_session=None;self.detail_scroll=0;self.row_boxes=[];self.detail_back=None
        self.seen_victory=getattr(reader,"latest_victory",None)
        self.history_open=False;self.history_id=None;self.history_actor=None;self.history_offset=0;self.history_timeline=False;self.history_performance=False;self.raid_report_open=False;self.history_mvp_open=False;self.raid_report_anonymized=True;self.raid_report_notice="";self.raid_report_dialog=False;self.timeline_filter="all";self.history_col=0
        self.history_sort="dps";self.history_desc=True;self.history_boxes=[];self.coach_open=False;self.coach_return=False;self.coach_job=None;self.coach_choose=False;self.coach_identity=None
        self.release=ReleaseCheck()
        self.luciole_release=ReleaseCheck(LUCIOLE_INSTALLED,LUCIOLE_RELEASE_API)
        self.farm=GATHER.GatheringLedger(enabled=not preview and not smoke)
        self.market=GATHER.Market(enabled=not preview and not smoke)
        self.farm_world="";self.farm_boxes=[];self.farm_name_boxes=[];self.farm_hover_pos=None;self.farm_scroll=0;self.farm_compare=None;self.farm_reset_until=0;self.farm_chart_visible=True;self.farm_chart_world=None;self.farm_ingredient_back=None;self.sale_points=[]
        self.recipe_open=False;self.recipe_catalog=None;self.resource_catalog=None;self.recipe_category="craft";self.recipe_favorites=set();self.recipe_favorites_only=False;self.recipe_high_only=False;self.recipe_auto_groups=set();self.recipe_job=None;self.recipe_id=None;self.recipe_query="";self.recipe_quality="NQ";self.recipe_expanded=set();self.recipe_group_query=None;self.recipe_editing=False;self.recipe_entry=None;self.recipe_var=None;self.recipe_entry_sync=False;self.recipe_search_timer=None
        self.init_farm_tools();self.init_leveling()
        self.farm_previous_mode=0;self.farm_job=0;self.farm_last_avatar=0;self.farm_live_seen=0;self.main_tab_boxes=[];self.tab_manual=False
        if not preview and not smoke:self.release.refresh();self.luciole_release.refresh()
        if not preview and not smoke:
            try:
                cfg=json.loads((self.SETTINGS if self.SETTINGS.is_file() else self.SETTINGS.with_name("DottyRaidMeter.settings.json")).read_text(encoding="utf-8"))
                self.W=max(300,min(1400,int(cfg["width"])))
                self.H=max(250,min(1200,int(cfg["height"])))
                off=cfg.get("offset")
                if isinstance(off,list) and len(off)==2:self.offset=tuple(map(int,off))
                pos=cfg.get("desktop_pos")
                if isinstance(pos,list) and len(pos)==2:self.desktop_pos=tuple(map(int,pos))
                self.return_keyboard,self.return_controller=focus_options(cfg)
                self.opacity=max(0.25,min(1.0,float(cfg.get("opacity",0.94))))
                lang=cfg.get("language","en")
                if lang in LANGUAGES:self.language=lang
                self.show_avatar=cfg.get("show_avatar",True) is not False
                self.avatar_gender=cfg.get("avatar_gender","m") if cfg.get("avatar_gender") in ("m","f") else "m"
                candidate=cfg.get("coach_identity")
                if isinstance(candidate,list) and len(candidate)==2 and isinstance(candidate[0],str) and player(candidate[0]) and isinstance(candidate[1],str):self.coach_identity=tuple(candidate)
                profiles=cfg.get("craft_profiles",{})
                if isinstance(profiles,dict):
                    self.craft_profiles={k:{f:v.get(f) for f in ("level","craftsmanship","control","cp","manipulation")}
                        for k,v in profiles.items() if k in map(str,range(8,16)) and isinstance(v,dict)}
                favorites=cfg.get("catalog_favorites",[])
                if isinstance(favorites,list):self.recipe_favorites={v for v in favorites[:10000] if type(v) is int and v>0}
                self.farm_world=str(cfg.get("farm_world",""))[:45]
                self.role_tab_order=normalize_role_tabs(cfg.get("role_tab_order"))
                custom=cfg.get("display",{})
                if isinstance(custom,dict):self.display.update({k:v for k,v in custom.items() if k in DISPLAY_DEFAULTS and isinstance(v,bool)})
                self.bindings=load_keybinds(cfg.get("keybinds",{}))
            except (OSError,ValueError,TypeError,KeyError):pass
            self.language,self.farm_world=self.LAUNCHER_PREFS.read_preferences(
                self.LAUNCHER_PREFS.preferences_path(self.SETTINGS),self.language,self.farm_world,LANGUAGES)
        set_luciole_app_id()
        self.root=tk.Tk();self.root.protocol("WM_DELETE_WINDOW",lambda:self.quit_app("window"));self.root.bind("<Alt-F4>",self.close_shortcut);self.root.report_callback_exception=lambda t,v,tb:diagnostics.error("tk_callback",t,tb);self.root.title("Luciole (FFXIV Meter)");self.root.configure(bg=self.BG)
        self.window_icons={};self.icon_target=None
        try:self.root.iconbitmap(str(Path(__file__).with_name("collector")/"Luciole-blue.ico"))
        except (OSError,tk.TclError):pass
        try:self.brand_icon=tk.PhotoImage(file=str(Path(__file__).with_name("collector")/"Luciole-blue-24.png"))
        except (OSError,tk.TclError):self.brand_icon=None
        self.root.resizable(False,False)
        self.root.attributes("-topmost", False)
        if not preview:
            self.root.overrideredirect(True);self.root.geometry(f"{self.W}x{self.H}+20000+20000")
            self.root.attributes("-alpha",self.opacity)
        self.canvas=tk.Canvas(self.root,width=self.W,height=self.H,highlightthickness=0,bg=self.BG)
        self.canvas.pack(fill="both",expand=True)
        self.moogle_mode=MoogleMode()
        self.moogle_mascot=MoogleMascot();self.moogle_timer=None
        self.root.bind("<KeyPress>",self.moogle_key,add="+")
        self.root.bind("<KeyRelease>",self.moogle_key_release,add="+")
        self.root.bind("<FocusIn>",self.ensure_overlay_keyboard_focus,add="+")
        self.root.bind("<KeyPress>",self.return_key,add="+")
        self.root.bind("<KeyRelease>",self.return_key_release,add="+")
        self.root.bind("<FocusOut>",self.return_focus_out,add="+")
        self.root.bind("<FocusOut>",lambda _e:self.moogle_mode.reset_keys(),add="+")
        self.hotkeys={action:False for action in DEFAULT_KEYS}
        self.visible=not preview;self.nextread=0;self.nextdraw=0;self.avatar_frame=None;self.hwnd=0;self.last_geom=None;self.waiting_token=None
        self.canvas.bind("<ButtonPress-1>",self.mouse_down)
        self.canvas.bind("<B1-Motion>",self.mouse_move)
        self.canvas.bind("<ButtonRelease-1>",self.mouse_up)
        self.canvas.bind("<Motion>",self.hover)
        self.canvas.bind("<Leave>",self.farm_hover_leave)
        self.canvas.bind("<Button-3>",self.wait_menu)
        self.canvas.bind("<MouseWheel>",self.wheel)
        if preview:self.root.bind("<KeyPress>",self.preview_key,add="+")
        self.root.update_idletasks()
        if not preview:
            self.u=ctypes.windll.user32
            self.u.GetForegroundWindow.restype=ctypes.c_void_p
            self.u.GetParent.argtypes=[ctypes.c_void_p];self.u.GetParent.restype=ctypes.c_void_p
            self.u.GetWindowTextW.argtypes=[ctypes.c_void_p,ctypes.c_wchar_p,ctypes.c_int]
            self.u.GetWindowRect.argtypes=[ctypes.c_void_p,ctypes.c_void_p]
            self.u.GetWindowLongW.argtypes=[ctypes.c_void_p,ctypes.c_int];self.u.GetWindowLongW.restype=ctypes.c_long
            self.u.SetWindowLongW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_long]
            self.u.SetWindowPos.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_uint]
            self.u.ShowWindow.argtypes=[ctypes.c_void_p,ctypes.c_int]
            self.u.SetForegroundWindow.argtypes=[ctypes.c_void_p];self.u.SetForegroundWindow.restype=ctypes.c_int
            self.u.IsIconic.argtypes=[ctypes.c_void_p];self.u.IsIconic.restype=ctypes.c_int
            if not smoke:self.window_return=WindowReturn(self.u,ctypes.windll.kernel32)
            self.hwnd=self.u.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            try:self.window_icons=load_window_icons(self.u,Path(__file__).with_name("collector")/"Luciole-blue.ico")
            except (OSError,AttributeError):pass
            self.nofocus();self.u.ShowWindow(self.hwnd,0);self.visible=False
        self.draw()
        self.root.after(200,self.tick)
        if smoke:self.root.after(800,self.root.destroy)
    def save_launcher_preferences(self,change):
        if self.preview or self.smoke:return
        self.LAUNCHER_PREFS.save_preferences(self.LAUNCHER_PREFS.preferences_path(self.SETTINGS),
            self.language,self.farm_world,LANGUAGES,change=change)
    def save(self):
        if self.preview or self.smoke:return
        nw,nh,no=self.normal_layout if self.maximized and self.normal_layout else (self.W,self.H,self.offset)
        try:self.SETTINGS.write_text(json.dumps({"width":nw,"height":nh,"offset":no,"detached":self.detached,"desktop_pos":self.desktop_pos,"keybinds":self.bindings,"focus_settings_version":FOCUS_SETTINGS_VERSION,"return_keyboard":getattr(self,"return_keyboard",True),"return_controller":getattr(self,"return_controller",True),"opacity":self.opacity,"language":self.language,"show_avatar":self.show_avatar,"avatar_gender":self.avatar_gender,"display":self.display,"farm_world":self.farm_world,"coach_identity":self.coach_identity,"catalog_favorites":sorted(self.recipe_favorites),"craft_profiles":getattr(self,"craft_profiles",{}),"role_tab_order":self.role_tab_order}),encoding="utf-8")
        except OSError:pass
    def nofocus(self):
        # Only the overlay's Windows styles are changed, not the game.
        self.hwnd=self.u.GetParent(self.root.winfo_id()) or self.root.winfo_id()
        ex=self.u.GetWindowLongW(self.hwnd,-20)
        ex|=0x00080000 # layered
        if self.detached:
            # A normal independent window can be focused and moved.
            ex=(ex & ~(0x08000000|0x00000080|0x00000020))|0x00040000
        else:
            ex=(ex & ~0x00040000)|0x08000000|0x00000080
            if getattr(self,"recipe_editing",False) or getattr(self,"tool_editing",False):ex&=~0x08000000
            if self.edit:ex&=~0x00000020
            else:ex|=0x00000020
        self.u.SetWindowLongW(self.hwnd,-20,ex)
        style=self.u.GetWindowLongW(self.hwnd,-16)
        # WS_SYSMENU and WS_MINIMIZEBOX keep this borderless app eligible for
        # native taskbar minimize/restore; no caption is added.
        if (style & 0x000A0000)!=0x000A0000:self.u.SetWindowLongW(self.hwnd,-16,style|0x000A0000)
        # Tk's iconbitmap can be lost when the overrideredirect wrapper
        # becomes a taskbar window. Set the native handles on that wrapper.
        target=(self.hwnd,self.detached)
        if self.icon_target!=target and self.window_icons:
            try:apply_window_icons(self.u,self.hwnd,self.window_icons);self.icon_target=target
            except (OSError,AttributeError):pass
    def t(self,token,**values):return tr(self.language,token,**values)
    def key_label(self,binding):return key_name(binding,self.language)
    def monitor_area(self,work=True):
        x,y=self.desktop_pos or (50,50)
        w,h=self.normal_layout[:2] if self.maximized and self.normal_layout else (self.W,self.H)
        if self.preview:return 0,0,self.root.winfo_screenwidth(),self.root.winfo_screenheight()
        return desktop_bounds((x,y,x+w,y+h),work)
    def toggle_minimize(self):
        self.drag=None;self.scroll_drag=None;self.opacity_drag=False;self.capture=None;self.capture_prev=None
        if self.preview:
            self.minimized=not self.minimized
            if self.minimized:self.root.withdraw()
            else:self.root.deiconify();self.draw()
        elif self.u.IsIconic(self.hwnd):
            # Also supports the configured shortcut while FFXIV is foreground.
            self.u.ShowWindow(self.hwnd,9) # SW_RESTORE
            self.sync_native_minimize()
        else:
            self.save()
            self.u.ShowWindow(self.hwnd,6) # SW_MINIMIZE
            self.minimized=bool(self.u.IsIconic(self.hwnd))
    def sync_native_minimize(self):
        """Windows owns the minimized state, including taskbar clicks."""
        if self.preview:return
        iconic=bool(self.u.IsIconic(self.hwnd))
        if iconic:
            self.minimized=True;return
        if self.minimized:
            self.minimized=False;self.last_geom=None;self.last_topmost=None
            self.draw();self.ensure_overlay_keyboard_focus()
    def toggle_maximize(self):
        if self.minimized:self.minimized=False
        self.drag=None;self.scroll_drag=None;self.opacity_drag=False
        if self.maximized:
            if self.normal_layout:self.W,self.H,self.offset=self.normal_layout
            self.maximized=False;self.normal_layout=None
        else:
            if self.preview:self.offset=(self.root.winfo_x(),self.root.winfo_y())
            self.normal_layout=(self.W,self.H,self.offset)
            self.maximized=True
            if self.detached:
                l,t,r,b=self.monitor_area(True);self.W=max(300,r-l);self.H=max(250,b-t)
            elif self.game_bounds:
                l,t,r,b=self.game_bounds;self.W=max(300,r-l);self.H=max(250,b-t)
                self.offset=(0,0)
            else:
                self.W=max(300,self.root.winfo_screenwidth());self.H=max(250,self.root.winfo_screenheight())
                self.offset=(0,0)
        self.draw()
        if self.preview:
            w,h=self.display_size();ox,oy=self.offset or (0,0);self.root.geometry(f"{w}x{h}{ox:+d}{oy:+d}")
        else:self.position()
        self.save()
    def close_shortcut(self,_event=None):
        self.quit_app("alt_f4")
        return "break"
    def quit_app(self,reason="cross"):
        if getattr(self,"closing",False):return
        self.closing=True;diagnostics.event("close_"+reason)
        for action in (self.farm_poll,self.farm.save,self.save):
            try:action()
            except Exception as exc:diagnostics.error("close_save",type(exc),exc.__traceback__)
        self.root.destroy()
    def window_action(self,action):
        if action=="minimize":self.toggle_minimize()
        elif action=="maximize":self.toggle_maximize()
        elif action=="close":self.quit_app()
        elif action=="history":
            self.history_open=not self.history_open;self.settings_open=False;self.history_id=None;self.history_actor=None;self.history_timeline=False;self.history_performance=False;self.raid_report_open=False;self.history_mvp_open=False;self.history_offset=0;self.coach_open=False;self.coach_return=False;self.coach_choose=False;self.draw()
        elif action=="settings":
            self.history_open=False;self.toggle_settings()
    def draw_window_buttons(self,w,waiting=False):
        c=self.canvas;self.window_boxes=[]
        actions=("close","maximize","minimize","settings","history") if self.history_open else ("close","maximize","minimize")
        for i,action in enumerate(actions):
            x2=w-6-i*28;x1=x2-24;y1=7;y2=35;cx=(x1+x2)/2;cy=(y1+y2)/2
            active=(action=="settings" and self.settings_open) or (action=="history" and self.history_open)
            self.surface(x1,y1,x2,y2,self.SELECTED if active else self.PANEL,radius=5)
            color=self.WARM if active else self.MUTED
            if action=="close":
                draw_close_glyph(c,cx,cy,color)
            elif action=="minimize":c.create_line(cx-5,cy+4,cx+5,cy+4,fill=color,width=2)
            elif action=="maximize":
                if self.maximized:
                    c.create_rectangle(cx-3,cy-6,cx+6,cy+3,outline=color,width=1)
                    c.create_rectangle(cx-6,cy-3,cx+3,cy+6,fill=self.CARD,outline=color,width=1)
                else:c.create_rectangle(cx-5,cy-5,cx+5,cy+5,outline=color,width=1)
            elif action=="settings":
                newer=self.release.state=="newer" or self.luciole_release.state=="newer"
                self.text(cx,cy,"!" if newer else "\u2699","#e8c77d" if newer else color,12,True,"center")
            else:
                for dy in (-4,0,4):c.create_line(cx-5,cy+dy,cx+5,cy+dy,fill=color,width=1)
            self.window_boxes.append((action,x1,y1,x2,y2))
        if self.settings_open:
            x2=min(b[1] for b in self.window_boxes)-5;x1=x2-76
            self.draw_back_button(x1,7,x2,35);self.window_boxes.append(("settings",x1,7,x2,35))
        return min(b[1] for b in self.window_boxes)
    def toggle_settings(self):
        self.settings_open=not self.settings_open;self.capture=None;self.capture_prev=None;self.settings_notice=""
        self.cache_clear_until=0;self.cache_notice=""
        self.draw()
    def assign(self,action,k,mods):
        binding=(k,mods)
        if action not in DEFAULT_KEYS or k not in KEY_NAMES or not 0<=mods<=7:return False
        for other,value in self.bindings.items():
            if other!=action and value==binding:
                self.settings_notice=self.t("conflict",action=self.t(other))
                self.draw();return False
        self.bindings[action]=binding
        self.capture=None;self.capture_prev=None
        self.settings_notice=self.t("saved",key=self.key_label(binding))
        self.hotkeys={a:True for a in self.bindings} # wait for the captured key to be released
        self.save();self.draw()
        return True
    def cache_files(self):
        # Only disposable files explicitly belonging to Luciole. Do not include
        # logs, combat history, FARM session, settings, or static game catalogues.
        if self.preview or self.smoke:return []
        root=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))
        paths=[root/n for n in ("Luciole.local.identity.json","Luciole.own-names.json","Luciole.combat-names.json")]
        paths.extend(self.icons.files())
        project=Path(__file__).parent
        for folder,patterns in ((project/"__pycache__",("Luciole.*.pyc",)),(project/"engine"/"__pycache__",("decoder.*.pyc","gathering.*.pyc"))):
            if folder.is_dir() and not folder.is_symlink():
                for pattern in patterns:paths.extend(folder.glob(pattern))
        return [p for p in paths if p.is_file() and not p.is_symlink()]
    def cache_size(self):
        disk=0
        for p in self.cache_files():
            try:disk+=p.stat().st_size
            except OSError:pass
        seen=set()
        def size(value):
            if id(value) in seen:return 0
            seen.add(id(value));n=sys.getsizeof(value)
            if isinstance(value,dict):n+=sum(size(k)+size(v) for k,v in value.items())
            elif isinstance(value,(tuple,list,set)):n+=sum(size(v) for v in value)
            elif hasattr(value,"__dict__"):n+=size(vars(value))
            return n
        ram=sum(size(v) for v in (self.market.cache,self.market.demand_cache,self.market.screen_cache,self.market.names,self.market.name_attempts,self.market.worlds,self.market.centers,self.icons.data) if v)
        return disk,ram
    def byte_label(self,n):
        units=("o","Kio","Mio","Gio") if self.language=="fr" else ("B","KiB","MiB","GiB")
        v=float(n);i=0
        while v>=1024 and i<3:v/=1024;i+=1
        return f"{v:.1f} {units[i]}" if i else f"{n} {units[0]}"
    def clear_cache(self):
        # The second explicit click authorizes clearing only these caches.
        if time.monotonic()>=self.cache_clear_until:
            self.cache_clear_until=time.monotonic()+7;self.cache_notice="";self.draw();return
        failed=0
        for p in self.cache_files():
            try:p.unlink()
            except FileNotFoundError:pass
            except OSError:failed+=1
        old=self.market;old.enabled=False
        while True:
            try:old.tasks.get_nowait()
            except queue.Empty:break
        self.market=GATHER.Market(enabled=not self.preview and not self.smoke)
        self.icons.enabled=False;self.icons=IconCache(enabled=not self.preview and not self.smoke);self.icon_images.clear()
        self.cache_clear_until=0;self.cache_notice=self.t("cache_error",n=failed) if failed else self.t("cache_done")
        self.draw()
    def draw_cache_settings(self):
        c=self.canvas;w=self.W
        disk,ram=self.cache_size()
        for y,key,n in ((83,"cache_disk",disk),(111,"cache_memory",ram)):
            self.text(12,y,self.fit(self.t(key),w-115,9,True),self.MUTED,9,True)
            self.text(w-12,y,self.byte_label(n),"#e8d8ba",10,True,"e")
        pending=time.monotonic()<self.cache_clear_until
        c.create_rectangle(12,134,w-12,166,fill="#572d3b" if pending else self.CARD,outline="#c7aa72")
        self.text(w/2,150,self.fit(self.t("cache_confirm" if pending else "cache_clear"),w-34,10,True),self.TEXT,10,True,"center")
        self.text(12,185,self.fit(self.t("cache_safe"),w-24,8),self.MUTED,8)
        if self.cache_notice:self.text(12,204,self.fit(self.cache_notice,w-24,9), "#73ddae",9,True)
    def flag_icon(self,lang):
        if not hasattr(self,"flag_icons"):self.flag_icons={}
        if lang not in self.flag_icons:
            try:self.flag_icons[lang]=tk.PhotoImage(master=self.root,file=str(LOCALE_DIR/"flags"/(LOCALE_META[lang][0]+".png")))
            except (OSError,KeyError,tk.TclError):self.flag_icons[lang]=None
        return self.flag_icons[lang]
    def choose_language(self):
        if getattr(self,"language_window",None) and self.language_window.winfo_exists():
            self.language_window.lift();return
        win=tk.Toplevel(self.root);self.language_window=win;win.title("Luciole - "+self.t("language_choose"))
        win.configure(bg=self.BG);win.attributes("-topmost",True);win.geometry("560x440");win.minsize(340,280)
        header=tk.Frame(win,bg=self.BG);header.pack(fill="x",padx=16,pady=(14,8))
        tk.Label(header,text=self.t("language_choose"),bg=self.BG,fg=self.GOLD,font=("Segoe UI",18,"bold"),anchor="w").pack(fill="x")
        tk.Label(header,text=self.t("flag_hint"),bg=self.BG,fg=self.MUTED,wraplength=510,anchor="w").pack(fill="x",pady=(4,0))
        search=tk.StringVar(master=win)
        search_row=tk.Frame(win,bg=self.PANEL);search_row.pack(fill="x",padx=16,pady=(0,8))
        tk.Label(search_row,text=self.t("recipe_search"),bg=self.PANEL,fg=self.MUTED,font=("Segoe UI",10)).pack(side="left",padx=10,pady=7)
        field=tk.Entry(search_row,textvariable=search,bg=self.CARD,fg=self.TEXT,insertbackground=self.GOLD,relief="flat",font=("Segoe UI",11))
        field.pack(side="left",fill="x",expand=True,padx=(0,8),pady=6,ipady=4)
        frame=tk.Frame(win,bg=self.BG);frame.pack(fill="both",expand=True,padx=16,pady=4)
        cn=tk.Canvas(frame,bg=self.BG,highlightthickness=0)
        bar=tk.Scrollbar(frame,orient="vertical",command=cn.yview);bar.pack(side="right",fill="y");cn.configure(yscrollcommand=bar.set);cn.pack(side="left",fill="both",expand=True)
        grid=tk.Frame(cn,bg=self.BG);item=cn.create_window((0,0),window=grid,anchor="nw")
        hover=tk.StringVar(value=LANGUAGES.get(self.language,"English"))
        tk.Label(win,textvariable=hover,bg=self.BG,fg="#e8d8ba",font=("Segoe UI",11,"bold")).pack(pady=5)
        tk.Label(win,text=self.t("game_data_note"),bg=self.BG,fg=self.MUTED,wraplength=510).pack(padx=10,pady=(0,8))
        def pick(lang):
            self.moogle_click();self.language=lang;self.settings_notice="";self.cache_notice="";self.save_launcher_preferences("language");self.save();win.destroy();self.draw()
        buttons=[]
        for lang,label in LANGUAGES.items():
            img=self.flag_icon(lang)
            btn=tk.Button(grid,image=img or "",text=lang.upper(),compound="top",width=58 if img else 7,height=43 if img else 2,bg="#35302a" if lang==self.language else self.CARD,fg=self.TEXT,activebackground="#c7aa72",activeforeground=self.TEXT,relief="solid" if lang==self.language else "flat",borderwidth=2,cursor="hand2",command=lambda lang=lang:pick(lang))
            btn.bind("<Enter>",lambda e,label=label:hover.set(label));btn.bind("<FocusIn>",lambda e,label=label:hover.set(label))
            btn.bind("<MouseWheel>",lambda e:cn.yview_scroll(-int(e.delta/120),"units"))
            buttons.append((lang,label,btn))
        def layout(e=None):
            cols=max(3,cn.winfo_width()//68);query=search.get().casefold().strip();i=0
            for lang,label,btn in buttons:
                if query and query not in lang.casefold() and query not in label.casefold():
                    btn.grid_remove();continue
                btn.grid(row=i//cols,column=i%cols,padx=3,pady=3,sticky="nsew");i+=1
            grid.update_idletasks();cn.configure(scrollregion=cn.bbox("all") or (0,0,1,1))
        def filter_languages(*_a):layout();cn.yview_moveto(0)
        search.trace_add("write",filter_languages)
        cn.bind("<Configure>",layout);cn.bind("<MouseWheel>",lambda e:cn.yview_scroll(-int(e.delta/120),"units"))
        win.bind("<Escape>",lambda e:win.destroy());win.after_idle(layout)
    def setting_control(self,x,y,x2,y2,label,action,value=None,active=False,size=12,danger=False):
        self.surface(x,y,x2,y2,"#572d3b" if danger else self.SELECTED if active else self.CARD,outline=self.GOLD if active else self.LINE if danger else "",radius=7)
        self.dash_text((x+x2)/2,(y+y2)/2,label,size,self.GOLD if active else self.TEXT,True,"center",x2-x-10)
        self.settings_boxes.append((action,value,x,y,x2,y2))

    def settings_toggle(self,x,y,on):
        c=self.canvas;ww=42;hh=22
        self.surface(x,y,x+ww,y+hh,"#254538" if on else self.CARD,radius=11)
        cx=x+ww-11 if on else x+11
        c.create_oval(cx-8,y+3,cx+8,y+19,fill="#9bdeb7" if on else self.MUTED,outline="")

    def draw_settings(self):
        c=self.canvas;w=self.W;h=self.H;t=self.t
        wide=getattr(self,"shell_content_offset",0)>=200;small=not getattr(self,"shell_content_offset",0)
        left=10 if small else 12;right=w-left;span=right-left
        tight=not small and h<600
        self.setting_tabs=[];self.settings_boxes=[];self.display_boxes=[]
        self.opacity_track=(left,0,right)
        if small:
            tabs_y=42;tab_h=27;cols=3
        else:
            self.dash_text(left,58 if tight else 68,t("settings_title"),34 if wide else 26,self.TEXT,True,width=span-100)
            self.setting_control(right-80,42 if tight else 52,right,74 if tight else 84,t("back"),"close_settings")
            self.dash_text(left,83 if tight else 98,t("settings_subtitle"),12,self.MUTED,width=span)
            tabs_y=99 if tight else 121;tab_h=29 if tight else 34;cols=5
        tabs=("general","shortcuts","stats_tab","updates","cache_tab");gap=5 if small else 8
        bw=(span-(cols-1)*gap)/cols
        for i,k in enumerate(tabs):
            x=left+(i%cols)*(bw+gap);y=tabs_y+(i//cols)*(tab_h+5)
            selected=self.settings_tab==k
            label=t("settings_update_abbr" if small and k=="updates" else "settings_stats_abbr" if small and k=="stats_tab" else k)
            self.surface(x,y,x+bw,y+tab_h,self.SELECTED if selected else self.CARD,radius=6)
            self.dash_text(x+bw/2,y+tab_h/2,label,11 if small else 12,self.GOLD if selected else self.MUTED,selected,"center",bw-8)
            self.setting_tabs.append((k,x,x+bw))
            self.settings_boxes.append(("tab",k,x,y,x+bw,y+tab_h))
        top=tabs_y+((len(tabs)+cols-1)//cols)*(tab_h+5)+10
        def paragraph(x,y,width,label,size=11,bold=False,color=None):
            c.create_text(x,y,text=label,font=self.dash_font(size,bold),fill=color or self.MUTED,width=max(30,width),anchor="nw")
        def section(label,desc=None):
            nonlocal top
            self.dash_text(left,top+9,label,16 if small else 20,self.TEXT,True,width=span)
            top+=24
            if desc:
                paragraph(left,top,span,desc,11)
                top+=29 if small else 24
        def row(label,desc=None,rh=64):
            nonlocal top
            y=top;self.surface(left,y,right,y+rh,self.PANEL,outline=self.LINE,radius=9)
            self.dash_text(left+13,y+18,label,13 if small else 15,self.TEXT,True,width=span-80)
            if desc:self.dash_text(left+13,y+rh-16,desc,10 if small else 12,self.MUTED,width=span-28)
            top+=rh+(6 if tight else 9)
            return y,rh
        if self.settings_tab=="general":
            section(t("settings_appearance"))
            y,rh=row(t("opacity"),None,68 if tight else 72 if small else 90)
            self.dash_text(right-13,y+18,f"{self.opacity*100:.0f} %",14 if small else 18,self.GOLD,True,"e")
            self.dash_text(left+13,y+36,t("settings_opacity_desc"),10 if small else 12,self.MUTED,width=span-26)
            x1=left+17;x2=right-17;ty=y+rh-13
            self.opacity_track=(x1,ty,x2)
            c.create_line(x1,ty,x2,ty,fill=self.LINE,width=5,capstyle="round")
            knob=x1+(x2-x1)*(self.opacity-.25)/.75
            c.create_line(x1,ty,knob,ty,fill=self.GOLD,width=5,capstyle="round")
            c.create_oval(knob-6,ty-6,knob+6,ty+6,fill=self.TEXT,outline=self.GOLD,width=2)
            self.settings_boxes.append(("opacity",None,x1-8,ty-11,x2+8,ty+11))
            y,rh=row(t("avatar"),t("settings_avatar_desc"),58 if tight else 62 if small else 76)
            self.settings_toggle(right-58,y+7,self.show_avatar)
            self.settings_boxes.append(("avatar",None,left,y,right,y+rh))
            y,rh=row(t("settings_avatar_style"),None,60 if tight else 65 if small else 75)
            for i,(gender,k,symbol) in enumerate((("m","settings_male","♂"),("f","settings_female","♀"))):
                cw=(span-32)/2;xx=left+13+i*(cw+6)
                self.setting_control(xx,y+34,xx+cw,y+rh-7,symbol+"  "+t(k),"gender",gender,self.avatar_gender==gender,11 if small else 12)
            y,rh=row(t("language"),None,64 if tight else 74 if small else 88)
            icon=self.flag_icon(self.language)
            if icon:c.create_image(left+27,y+rh-21,image=icon)
            else:self.dash_text(left+27,y+rh-21,self.language.upper(),11,self.GOLD,True,"center")
            self.dash_text(left+50,y+rh-21,LANGUAGES.get(self.language,"English"),13,self.GOLD,True,width=span-120)
            self.setting_control(right-83,y+rh-36,right-12,y+rh-7,t("settings_change"),"language",size=11 if small else 12)
            self.settings_boxes.append(("language",None,left,y,right,y+rh))
        elif self.settings_tab=="shortcuts":
            section(t("shortcuts"),t("settings_shortcut_desc"))
            for k in ACTION_NAMES:
                active=self.capture==k;y=top;rh=38 if tight else 46 if small else 58
                self.surface(left,y,right,y+rh,self.SELECTED if active else self.PANEL,outline=self.GOLD if active else self.LINE,radius=8)
                self.dash_text(left+12,y+rh/2,t(k),12 if small else 14,self.TEXT,True,width=span*.57-12)
                key_label=t("press") if active else self.key_label(self.bindings[k])
                bw=min(170,span*.38)
                self.setting_control(right-bw-8,y+8,right-8,y+rh-8,key_label,"shortcut",k,active,11 if small else 13)
                self.settings_boxes.append(("shortcut",k,left,y,right,y+rh));top+=rh+(6 if tight else 8)
            note=self.settings_notice or t("hint_capture" if self.capture else "hint_keys")
            paragraph(left,top,span,note,11);top+=36 if small else 22 if tight else 26
            self.setting_control(left,top,left+min(span,240),top+32,t("reset"),"reset_shortcuts",size=11);top+=40
            for key,desc in (("return_keyboard","ZQSD / WASD"),("return_controller",t("return_controller_desc"))):
                y,rh=row(t(key),desc,55 if tight else 62 if small else 70)
                self.settings_toggle(right-58,y+7,getattr(self,key))
                self.settings_boxes.append(("return_focus",key,left,y,right,y+rh))
        elif self.settings_tab=="stats_tab":
            section(t("stats_tab"),t("settings_stats_desc"))
            pairs=(("settings_combat_options",tuple(DISPLAY_DEFAULTS)[:4]),("settings_detail_options",tuple(DISPLAY_DEFAULTS)[4:]))
            for heading,keys in pairs:
                self.dash_text(left,top+9,t(heading),13 if small else 16,self.GOLD,True,width=span);top+=20 if tight else 25
                ncols=1 if small else 2;cw=(span-(ncols-1)*8)/ncols;rh=36 if tight else 39 if small else 52
                for i,key in enumerate(keys):
                    x=left+(i%ncols)*(cw+8);y=top+(i//ncols)*(rh+7)
                    self.surface(x,y,x+cw,y+rh,self.PANEL,outline=self.LINE,radius=7)
                    self.dash_text(x+12,y+rh/2,t(key),12 if small else 13,self.TEXT,True,width=cw-68)
                    self.settings_toggle(x+cw-52,y+(rh-22)/2,self.display[key])
                    self.display_boxes.append((key,x,y,x+cw,y+rh))
                    self.settings_boxes.append(("display",key,x,y,x+cw,y+rh))
                top+=((len(keys)+ncols-1)//ncols)*(rh+7)+(6 if tight else 10)
        elif self.settings_tab=="updates":
            section(t("updates"),t("settings_update_desc"))
            rh=82 if small else 92 if tight else 100;ncols=2 if wide or tight else 1;cw=(span-(ncols-1)*12)/ncols
            for i,(title,check) in enumerate((("LUCIOLE",self.luciole_release),("DEUCALION",self.release))):
                x=left+(i%ncols)*(cw+12);y=top+(i//ncols)*(rh+9)
                self.surface(x,y,x+cw,y+rh,self.PANEL,outline=self.LINE,radius=9)
                self.dash_text(x+13,y+16,title,13 if small else 16,self.GOLD,True)
                self.dash_text(x+13,y+36,t("version_installed",v=check.installed),11 if small else 13,self.TEXT,width=cw/2-16)
                self.dash_text(x+cw-13,y+36,t("version_latest",v=check.latest or "—"),11 if small else 13,self.TEXT,anchor="e",width=cw/2-10)
                state=check.state;token="luciole_update_"+state if title=="LUCIOLE" and state in ("current","newer") else "update_"+state
                paragraph(x+13,y+49,cw-26,t(token),11,color=self.SUCCESS if state=="current" else self.GOLD)
            top+=((2+ncols-1)//ncols)*(rh+9)+3
            self.setting_control(left,top,left+min(260,span),top+34,t("update_refresh"),"refresh_updates",active=True,size=12);top+=42
        elif self.settings_tab=="cache_tab":
            section(t("cache_tab"),t("settings_cache_desc"))
            disk,ram=self.cache_size();cw=(span-8)/2;rh=66 if small or tight else 90
            for i,(label,n) in enumerate(((t("cache_disk"),disk),(t("cache_memory"),ram))):
                x=left+i*(cw+8)
                self.surface(x,top,x+cw,top+rh,self.PANEL,outline=self.LINE,radius=8)
                self.dash_text(x+12,top+15,label,10 if small else 12,self.MUTED,width=cw-24)
                self.dash_text(x+12,top+rh*.59,self.byte_label(n),20 if small else 26,self.GOLD,True,width=cw-24)
            top+=rh+12
            self.surface(left,top,right,top+76,self.PANEL,outline=self.LINE,radius=9)
            self.dash_text(left+12,top+15,t("settings_data_notice"),13,self.TEXT,True,width=span-24)
            paragraph(left+12,top+29,span-24,t("cache_safe"),11)
            top+=85
            pending=time.monotonic()<self.cache_clear_until
            self.setting_control(left,top,left+min(span,260),top+34,t("cache_confirm" if pending else "cache_clear"),"clear_cache",active=not pending,danger=pending,size=12)
            top+=42
            if self.cache_notice:paragraph(left,top,span,self.cache_notice,11,color=self.SUCCESS);top+=25
        self.dash_text(left,top+9,t("autosave"),11,self.MUTED,width=span)

    def settings_action(self,action,value=None,x=None):
        if action=="tab":
            self.settings_tab=value;self.capture=None;self.capture_prev=None;self.settings_notice="";self.cache_clear_until=0;self.cache_notice="";self.page_scroll=0
        elif action=="close_settings":self.toggle_settings();return
        elif action=="opacity":
            self.opacity_drag=True;self.set_opacity(x);return
        elif action=="avatar":self.show_avatar=not self.show_avatar;self.avatar_frame=None;self.save()
        elif action=="gender":self.avatar_gender=value;self.avatar_frame=None;self.save()
        elif action=="language":self.choose_language();return
        elif action=="clear_cache":self.clear_cache();return
        elif action=="refresh_updates":self.release.refresh();self.luciole_release.refresh()
        elif action=="display":
            self.display[value]=not self.display[value]
            if not self.display["show_details"]:self.detail_key=None;self.detail_session=None
            if not self.display["show_mvp"] and self.mode==5:self.mode=0
            self.save()
        elif action=="shortcut":self.capture=value;self.capture_prev=None;self.settings_notice=""
        elif action=="reset_shortcuts":
            self.return_keyboard,self.return_controller=focus_options({})
            if self.window_return:self.window_return.reset()
            self.bindings=dict(DEFAULT_KEYS);self.capture=None;self.settings_notice=self.t("reset_done");self.save()
        elif action=="return_focus" and value in ("return_keyboard","return_controller"):
            setattr(self,value,not getattr(self,value))
            if self.window_return:self.window_return.reset()
            self.save()
        self.draw()

    def ensure_overlay_keyboard_focus(self,_event=None):
        # Never activate the overlay or take focus from an editor/dialog.
        if any(getattr(self,name,False) for name in ("preview","closing","minimized","recipe_editing","tool_editing","capture","raid_report_dialog")):return
        if not hasattr(self,"u") or self.u.GetForegroundWindow()!=self.hwnd:return
        try:
            if self.root.grab_current() is None and self.root.focus_get() in (None,self.root):self.canvas.focus_set()
        except tk.TclError:pass
    def moogle_key_release(self,e):
        self.moogle_mode.release(getattr(e,"keycode",None))
    def moogle_key(self,e):
        if self.recipe_editing or getattr(self,"tool_editing",False) or getattr(self,"raid_report_dialog",False) or self.capture or e.state & (4|8|0x20000):
            self.moogle_mode.reset_keys();return
        if e.widget not in (self.root,self.canvas):
            self.moogle_mode.reset_keys();return
        if self.moogle_mode.feed_press(e.keysym,getattr(e,"keycode",None)):
            if hasattr(self,"moogle_mascot"):
                if self.moogle_mode.enabled:
                    if self.moogle_timer is None:self.moogle_tick()
                else:
                    if self.moogle_timer is not None:self.root.after_cancel(self.moogle_timer);self.moogle_timer=None
                    self.moogle_mascot.stop(self.canvas)
            # The final A belongs to the local Konami code, not movement.
            return "break"
    def return_allowed(self,widget):
        return (not getattr(self,"closing",False) and not getattr(self,"minimized",False) and not getattr(self,"raid_report_dialog",False)
                and focus_allowed(widget,self.root,self.canvas,
                    editing=self.recipe_editing or getattr(self,"tool_editing",False),
                    capture=bool(self.capture),
                    dragging=any(getattr(self,k,None) for k in ("drag","scroll_drag","opacity_drag","role_drag")))
                and self.root.grab_current() is None)
    def return_key(self,e):
        action=getattr(self,"window_return",None)
        if action and self.return_keyboard and self.return_allowed(e.widget):
            if action.keyboard(e.keysym,e.state,self.bindings.values(),True,self.hwnd,self.game_hwnd):
                return "break"
    def return_key_release(self,e):
        action=getattr(self,"window_return",None)
        if action:action.release(e.keysym)
    def return_focus_out(self,_e):
        action=getattr(self,"window_return",None)
        if action:action.reset()
    def poll_return_focus(self):
        action=getattr(self,"window_return",None)
        if not action:return
        active=(self.return_controller and self.u.GetForegroundWindow()==self.hwnd
                and self.return_allowed(self.root.focus_get()))
        action.controller(active,self.hwnd,self.game_hwnd)
    def draw_moogle(self):
        mascot=getattr(self,"moogle_mascot",None)
        if mascot and self.moogle_mode.enabled and not self.minimized:
            mascot.render(self.canvas,self.W,self.H,time.monotonic(),self.moogle_mode.last_click_at)
    def moogle_tick(self):
        self.moogle_timer=None
        if self.moogle_mode.enabled:
            self.draw_moogle()
            if not self.moogle_mascot.failed:self.moogle_timer=self.root.after(32,self.moogle_tick)
    def moogle_click(self):
        mode=getattr(self,"moogle_mode",None)
        if mode is not None:mode.click()
        if mode is not None and mode.enabled and hasattr(self,"moogle_mascot"):
            # Start the visual pulse after the button's own redraw has completed.
            self.root.after_idle(self.moogle_squish)
    def moogle_squish(self):
        if self.moogle_mode.enabled:
            self.moogle_mode.last_click_at=time.monotonic()
            self.draw_moogle()
    def moogle_command(self,action):
        def run():
            self.moogle_click()
            return action()
        return run
    def preview_key(self,e):
        if self.recipe_editing or getattr(self,"tool_editing",False):return
        if not self.settings_open:return
        if e.keysym=="Escape":self.capture=None;self.settings_notice=self.t("cancelled");self.draw();return
        if not self.capture:return
        mapping={"Prior":0x21,"Next":0x22,"End":0x23,"Home":0x24,"Insert":0x2D,"Delete":0x2E,"Return":0x0D,"space":0x20,"Left":0x25,"Up":0x26,"Right":0x27,"Down":0x28,"Tab":0x09,"BackSpace":0x08}
        k=mapping.get(e.keysym)
        if not k and len(e.keysym)==1 and e.keysym.upper().isalnum():k=ord(e.keysym.upper())
        if not k and e.keysym.startswith("F") and e.keysym[1:].isdigit():k=0x70+int(e.keysym[1:])-1
        if k in KEY_NAMES:self.assign(self.capture,k,(1 if e.state&4 else 0)|(2 if e.state&1 else 0)|(4 if e.state&0x20000 else 0))
    def set_opacity(self,x):
        left,_,right=self.opacity_track
        fraction=max(0.0,min(1.0,(x-left)/max(1,right-left)))
        self.opacity=round(0.25+0.75*fraction,2)
        self.root.attributes("-alpha",self.opacity)
        self.draw()
    def farm_hover_leave(self,_e=None):
        self.farm_hover_pos=None;self.canvas.delete("farm_tooltip")
    def hover(self,e):
        self.farm_hover_pos=(e.x,e.y)
        self.draw_farm_tooltip()
        if not self.edit:return
        if self.minimized:cur="hand2"
        elif any(x1<=e.x<=x2 and y1<=e.y<=y2 for _,x1,y1,x2,y2 in self.window_boxes):cur="hand2"
        elif any(x1<=e.x<=x2 and y1<=e.y<=y2 for _,x1,y1,x2,y2 in getattr(self,"credit_boxes",[])):cur="hand2"
        elif self.bar_at(e.x,e.y):cur="hand2"
        elif any(x1<=e.x<=x2 and y1<=e.y<=y2 for _,x1,y1,x2,y2 in self.main_tab_boxes+self.role_tab_boxes+self.global_sort_boxes+getattr(self,"shell_nav_boxes",[])+getattr(self,"breadcrumb_boxes",[])):cur="hand2"
        elif any(x1<=e.x<=x2 and y1<=e.y<=y2 for _,x1,y1,x2,y2 in self.row_boxes):cur="hand2"
        elif any(x1<=e.x<=x2 and y1<=e.y<=y2 for _,_,x1,y1,x2,y2 in self.farm_boxes):cur="hand2"
        elif self.settings_open and e.y>=50:cur="hand2"
        elif not self.maximized and e.x>=self.W-28 and e.y>=self.H-28:cur="size_nw_se"
        elif not self.maximized and e.y<42:cur="fleur"
        else:cur=""
        try:self.canvas.configure(cursor=cur)
        except tk.TclError:pass
    def mouse_down(self,e):
        if not self.edit:return
        if self.recipe_editing:self.finish_recipe_search()
        if getattr(self,"tool_editing",False):self.finish_tool_edit()
        self.canvas.focus_set()
        if self.minimized:self.moogle_click();self.toggle_minimize();return
        for action,x1,y1,x2,y2 in self.window_boxes:
            if x1<=e.x<=x2 and y1<=e.y<=y2:self.moogle_click();self.window_action(action);return
        if not self.settings_open:
            for url,x1,y1,x2,y2 in getattr(self,"credit_boxes",[]):
                if x1<=e.x<=x2 and y1<=e.y<=y2:
                    self.moogle_click();webbrowser.open(url);return
        for target,x1,y1,x2,y2 in getattr(self,"shell_nav_boxes",[]):
            if x1<=e.x<=x2 and y1<=e.y<=y2:
                self.moogle_click();self.select_tab("farm")
                self.open_farm_destination(target);self.draw();return
        for action,x1,y1,x2,y2 in getattr(self,"breadcrumb_boxes",[]):
            if x1<=e.x<=x2 and y1<=e.y<=y2:self.moogle_click();self.breadcrumb_action(action);return
        bar=self.bar_at(e.x,e.y)
        if bar:
            key,x1,y1,x2,y2,thumb_y,thumb_h,maximum=bar
            grab=e.y-thumb_y if thumb_y<=e.y<=thumb_y+thumb_h else thumb_h/2
            self.scroll_drag=(key,grab)
            self.move_scroll(e.y);return
        for target,x1,y1,x2,y2 in self.main_tab_boxes:
            if x1<=e.x<=x2 and y1<=e.y<=y2:
                self.moogle_click()
                if target=="farm" and self.mode==6 and (self.recipe_open or self.farm_compare):self.reset_farm_navigation()
                self.select_tab(target);return
        for target,x1,y1,x2,y2 in self.role_tab_boxes:
            if x1<=e.x<=x2 and y1<=e.y<=y2:
                self.role_drag={"mode":target,"x":e.x,"y":e.y,"active":False,"index":None};return
        for target,x1,y1,x2,y2 in self.global_sort_boxes:
            if x1<=e.x<=x2 and y1<=e.y<=y2:
                self.moogle_click();self.global_desc=not self.global_desc if self.global_sort==target else target!="name"
                self.global_sort=target;self.set_scroll_value("rank:GLOBAL",0);self.draw();return
        if self.settings_open:
            sx=e.x-getattr(self,"shell_content_offset",0);sw=getattr(self,"shell_view_width",self.W)
            if not 0<=sx<=sw:return
            for action,value,x1,y1,x2,y2 in getattr(self,"settings_boxes",[]):
                if x1<=sx<=x2 and y1<=e.y<=y2:
                    if action!="opacity":self.moogle_click()
                    self.settings_action(action,value,sx);return
            if e.y>=36:return
        if self.history_open:
            for action,value,x1,y1,x2,y2 in self.history_boxes:
                if x1<=e.x<=x2 and y1<=e.y<=y2:
                    self.moogle_click()
                    if action=="coach":self.coach_open=True;self.coach_return=False;self.coach_choose=False;self.history_offset=0
                    elif action=="coach_choose":self.coach_choose=True;self.history_offset=0
                    elif action=="coach_identity":
                        self.coach_identity=value;self.coach_choose=False;self.coach_job=None;self.history_offset=0;self.save()
                    elif action=="coach_job":self.coach_job=value;self.history_offset=0
                    elif action=="coach_battle":
                        self.history_id,self.history_actor=value;self.history_review=False;self.coach_open=False;self.coach_return=True;self.coach_report=True;self.history_offset=0
                    elif action=="coach_stats":self.coach_report=False;self.history_offset=0
                    elif action=="battle":self.history_id=value;self.history_actor=None;self.history_offset=0;self.coach_return=False;self.history_timeline=False;self.history_performance=False;self.raid_report_open=False;self.history_mvp_open=False
                    elif action=="history_mvp":self.history_mvp_open=True;self.history_mvp_category="MVP";self.history_offset=0
                    elif action=="history_mvp_category":self.history_mvp_category=value;self.history_offset=0
                    elif action=="raid_report":self.raid_report_open=True;self.raid_report_anonymized=True;self.raid_report_notice="";self.history_offset=0
                    elif action in ("raid_report_anon","raid_report_names"):self.raid_report_anonymized=action=="raid_report_anon";self.raid_report_notice="";self.history_offset=0
                    elif action=="raid_report_export":self.export_raid_report()
                    elif action=="performance":self.history_performance=True;self.performance_metric="dps";self.history_offset=0;self.performance_notice=False
                    elif action=="performance_sync":self.performance_notice=not self.reader.history.set_sync_mode(self.history_id,value);self.history_offset=0
                    elif action=="performance_metric":self.performance_metric=value;self.history_offset=0
                    elif action=="timeline":self.history_timeline=True;self.timeline_filter="all";self.history_offset=0
                    elif action=="timeline_filter":self.timeline_filter=value;self.history_offset=0
                    elif action=="actor":self.history_actor=value;self.history_review=False;self.history_offset=0
                    elif action=="actor_review":self.history_review=bool(value);self.history_offset=0
                    elif action=="back":
                        if getattr(self,"history_mvp_open",False):self.history_mvp_open=False
                        elif getattr(self,"raid_report_open",False):self.raid_report_open=False;self.history_mvp_open=False;self.raid_report_notice=""
                        elif getattr(self,"history_performance",False):self.history_performance=False
                        elif getattr(self,"history_timeline",False):self.history_timeline=False
                        elif self.coach_return:
                            self.coach_return=False;self.coach_open=True;self.history_id=None;self.history_actor=None
                        elif self.coach_choose:self.coach_choose=False
                        elif self.coach_open:self.coach_open=False
                        elif self.history_actor is not None:self.history_actor=None
                        elif self.history_id is not None:self.history_id=None
                        else:self.history_open=False
                        self.history_offset=0
                    elif action=="sort":
                        self.history_desc=not self.history_desc if self.history_sort==value else value!="name"
                        self.history_sort=value;self.history_offset=0
                    elif action=="col":self.history_col=max(0,min(9,self.history_col+value))
                    self.draw();return
            if e.y>=42 and not(e.x>=self.W-30 and e.y>=self.H-30):return
        if not self.settings_open and not self.history_open and self.mode in (6,7):
            for action,value,x1,y1,x2,y2 in self.farm_boxes:
                if x1<=e.x<=x2 and y1<=e.y<=y2:
                    self.moogle_click();(self.lv_action(action,value) if self.mode==7 else self.farm_action(action,value));return
        if not self.settings_open and self.detail_key is not None and self.detail_back:
            x1,y1,x2,y2=self.detail_back
            if x1<=e.x<=x2 and y1<=e.y<=y2:
                self.moogle_click();self.detail_key=None;self.detail_session=None;self.draw();return
        if not self.settings_open and self.detail_key is None and self.display["show_details"]:
            for key,x1,y1,x2,y2 in self.row_boxes:
                if x1<=e.x<=x2 and y1<=e.y<=y2:
                    self.moogle_click();self.detail_key=key;self.detail_session=self.reader.selected;self.detail_scroll=0;self.draw();return
        if self.maximized:return
        if e.x>=self.W-30 and e.y>=self.H-30:
            kind="resize"
        elif e.y<42:
            kind="move"
        else:return
        off=self.desktop_pos or (self.last_geom[:2] if self.last_geom else (50,50)) if self.detached else (self.offset or (0,0))
        if self.preview:off=(self.root.winfo_x(),self.root.winfo_y())
        self.drag=(kind,e.x_root,e.y_root,self.W,self.H,off)
    def visible_role_tabs(self,order=None):
        return [mode for mode in (self.role_tab_order if order is None else order) if mode!=5 or self.display["show_mvp"]]
    def role_drop_index(self,x,y):
        if not self.role_tab_boxes:return None
        first,last=self.role_tab_boxes[0],self.role_tab_boxes[-1]
        if not (first[1]<=x<=last[3] and first[2]-5<=y<=first[4]+5):return None
        return min(range(len(self.role_tab_boxes)),key=lambda i:abs(x-(self.role_tab_boxes[i][1]+self.role_tab_boxes[i][3])/2))
    def move_role_drag(self,e):
        drag=self.role_drag
        if not self.edit:return
        if not drag["active"] and max(abs(e.x-drag["x"]),abs(e.y-drag["y"]))<5:return
        drag["active"]=True
        index=self.role_drop_index(e.x,e.y)
        if index!=drag["index"] or not drag.get("shown"):
            drag["index"]=index;drag["shown"]=True
            self.canvas.configure(cursor="fleur")
            self.draw()
    def finish_role_drag(self,e):
        drag=self.role_drag;self.role_drag=None
        if not self.edit or self.mode==6 or self.history_open or self.settings_open or self.minimized or not self.role_tab_boxes:
            self.canvas.configure(cursor="");self.draw();return
        index=self.role_drop_index(e.x,e.y)
        moved=drag["active"] or max(abs(e.x-drag["x"]),abs(e.y-drag["y"]))>=5
        if moved:
            order=reordered_role_tabs(self.role_tab_order,drag["mode"],index,self.display["show_mvp"])
            if order!=self.role_tab_order:self.role_tab_order=order;self.save()
        elif index is not None and self.visible_role_tabs()[index]==drag["mode"]:
            self.moogle_click();self.mode=drag["mode"];self.farm_previous_mode=self.mode;self.detail_key=None;self.detail_session=None
        self.canvas.configure(cursor="hand2" if index is not None else "")
        self.draw()
    def mouse_move(self,e):
        if self.role_drag:self.move_role_drag(e);return
        if self.scroll_drag:self.move_scroll(e.y);return
        if self.opacity_drag:self.set_opacity(e.x-getattr(self,"shell_content_offset",0));return
        if not self.edit or not self.drag or self.maximized or self.minimized:return
        kind,sx,sy,w,h,off=self.drag
        dx=e.x_root-sx;dy=e.y_root-sy
        if kind=="move":
            if self.detached:self.desktop_pos=(off[0]+dx,off[1]+dy)
            else:self.offset=(off[0]+dx,off[1]+dy)
            if self.preview:
                x,y=self.desktop_pos if self.detached else self.offset
                dw,dh=self.display_size();self.root.geometry(f"{dw}x{dh}{x:+d}{y:+d}")
        else:
            maxw=1400;maxh=1200
            if self.detached or self.game_bounds:
                l,t,r,b=self.monitor_area() if self.detached else self.game_bounds
                maxw=min(maxw,r-l);maxh=min(maxh,b-t)
            self.W=max(300,min(maxw,w+dx));self.H=max(250,min(maxh,h+dy))
            self.canvas.configure(width=self.W,height=self.H)
            self.draw()
            if self.preview:self.root.geometry(f"{self.W}x{self.H}")
        if not self.preview:self.position()
    def mouse_up(self,e):
        if self.role_drag:self.finish_role_drag(e);return
        if self.scroll_drag:self.scroll_drag=None;return
        if self.opacity_drag:
            self.opacity_drag=False;self.save();return
        if self.drag:
            self.drag=None
            if self.detached and not self.preview:self.position()
            self.save()
    def select_tab(self,target):
        self.tab_manual=True;self.history_open=False;self.settings_open=False
        self.detail_key=None;self.detail_session=None
        if target=="leveling":
            if self.mode<6:self.farm_previous_mode=self.mode
            self.mode=7
        elif target=="farm":
            if self.mode<6:self.farm_previous_mode=self.mode
            self.mode=6;self.market.catalog()
        elif self.mode in (6,7):
            modes=range(6 if self.display["show_mvp"] else 5)
            self.mode=self.farm_previous_mode if self.farm_previous_mode in modes else 0
        self.draw()
    def cycle(self,step=1):
        self.history_open=False;self.detail_key=None;self.detail_session=None
        if self.mode in (6,7):
            self.select_tab("combat");return
        modes=self.visible_role_tabs()
        self.mode=modes[(modes.index(self.mode if self.mode in modes else modes[0])+step)%len(modes)]
        self.farm_previous_mode=self.mode;self.draw()
    def scroll_value(self,key):
        return self.rank_scroll.get(key[5:],0) if key.startswith("rank:") else getattr(self,key,0)
    def set_scroll_value(self,key,value):
        if key.startswith("rank:"):self.rank_scroll[key[5:]]=max(0,int(value))
        else:setattr(self,key,max(0,int(value)))
    def draw_scrollbar(self,key,x,top,bottom,count,visible,maximum=None):
        maximum=max(0,count-visible) if maximum is None else max(0,maximum)
        if maximum<=0 or count<=0 or bottom-top<12:return
        height=bottom-top;thumb_h=min(height-2,max(12,height*max(1,visible)/count))
        offset=min(maximum,self.scroll_value(key));self.set_scroll_value(key,offset)
        thumb_y=top+(height-thumb_h)*offset/maximum;c=self.canvas
        self.surface(x,top,x+6,bottom,self.TRACK,radius=3)
        self.surface(x+1,thumb_y,x+5,thumb_y+thumb_h,self.GOLD,radius=2)
        self.scrollbars.append((key,x,top,x+6,bottom,thumb_y,thumb_h,maximum))
    def bar_at(self,x,y):
        if getattr(self,"page_max",0) and not 36<=y<=self.H-37:return None
        return next((b for b in reversed(self.scrollbars) if b[1]-2<=x<=b[3]+2 and b[2]<=y<=b[4]),None)
    def move_scroll(self,y):
        if not self.scroll_drag:return
        key,grab=self.scroll_drag
        bar=next((b for b in self.scrollbars if b[0]==key),None)
        if not bar:return
        _,x1,top,x2,bottom,thumb_y,thumb_h,maximum=bar
        ratio=max(0,min(1,(y-grab-top)/max(1,bottom-top-thumb_h)))
        self.set_scroll_value(key,round(ratio*maximum));self.draw()
    def wheel(self,e):
        if self.minimized:return
        if getattr(self,"page_max",0) and not (self.history_open and e.state&1):
            # Descend through the page first, then paginate its rows. In the
            # reverse direction exhaust the rows before returning to the top.
            down=e.delta<0
            offset=self.page_scroll
            inner=[b for b in self.scrollbars if b[0]!="page_scroll"]
            inner_scrolled=any(self.scroll_value(b[0])>0 for b in inner)
            if (down and offset<self.page_max) or (not down and offset>0 and not inner_scrolled) or e.x<10:
                self.page_scroll=max(0,min(self.page_max,offset+(64 if down else -64)))
                self.draw();return
        if self.history_open:
            if e.state&1:self.history_col=max(0,min(9,self.history_col-(1 if e.delta>0 else -1)))
            else:self.history_offset=max(0,self.history_offset-(1 if e.delta>0 else -1)*3)
            self.draw();return
        if not self.settings_open and self.mode==7:
            self.lv_scroll=max(0,self.lv_scroll-(1 if e.delta>0 else -1));self.draw();return
        if not self.settings_open and self.mode==6:
            self.farm_scroll=max(0,self.farm_scroll-(1 if e.delta>0 else -1)*(3 if self.farm_compare or self.recipe_open and self.recipe_id is None else 1))
            self.draw();return
        if not self.settings_open and self.detail_key is not None:
            self.detail_scroll=max(0,self.detail_scroll-(1 if e.delta>0 else -1)*3)
            self.draw();return
        if not self.settings_open and not self.waiting_token:
            if self.mode==5:
                self.mvp_scroll=max(0,self.mvp_scroll-(1 if e.delta>0 else -1));self.draw();return
            region=next((v for v in self.rank_regions if v[1]<=e.x<=v[3] and v[2]<=e.y<=v[4]),None)
            if region is None and len(self.rank_regions)==1:region=self.rank_regions[0]
            if region:
                key=region[0];self.set_scroll_value(key,self.scroll_value(key)-(1 if e.delta>0 else -1)*3);self.draw()

    def text(self,x,y,label,color=None,size=11,bold=False,anchor="w",family="Segoe UI"):
        return self.canvas.create_text(x,y,text=label,fill=color or self.TEXT,anchor=anchor,font=self.font(size,bold,family))
    def desktop_type_boost(self):
        w,h=getattr(self,"W",400),getattr(self,"H",600)
        if w<640 or h<620:return 0
        return 2 if w>=900 and h>=700 else 1
    def font(self,size=9,bold=False,family="Segoe UI"):
        from tkinter import font
        size+=self.desktop_type_boost()
        if not hasattr(self,"_font_cache"):self._font_cache={}
        k=(family,size,bold)
        if k not in self._font_cache:self._font_cache[k]=font.Font(root=self.root,family=family,size=size,weight="bold" if bold else "normal")
        return self._font_cache[k]
    def fit(self,label,width,size=9,bold=False,family="Segoe UI"):
        # Tk font measurements cross the Tcl boundary; most labels repeat on
        # successive draws. A bounded per-window LRU prevents unbounded labels.
        label=str(label);width=int(width)
        if width<=0:return ""
        if not hasattr(self,"_fit_cache"):self._fit_cache=collections.OrderedDict()
        key=(label,width,size,bold,family,self.desktop_type_boost())
        cache=self._fit_cache
        if key in cache:
            cache.move_to_end(key);return cache[key]
        f=self.font(size,bold,family)
        if f.measure(label)<=width:result=label
        else:
            ellipsis="."
            if f.measure(ellipsis)>width:result=""
            else:
                low,high=0,len(label)
                while low<high:
                    mid=(low+high+1)//2
                    if f.measure(label[:mid]+ellipsis)<=width:low=mid
                    else:high=mid-1
                result=label[:low]+ellipsis
        cache[key]=result
        if len(cache)>2048:cache.popitem(last=False)
        return result
    def surface(self,x1,y1,x2,y2,fill=None,outline="",radius=6,**kw):
        """One shared soft-corner surface; native canvas, no dependencies."""
        if x2<=x1 or y2<=y1:return None
        r=min(radius,(x2-x1)/2,(y2-y1)/2)
        fill=self.CARD if fill is None else fill
        if r<2:return self.canvas.create_rectangle(x1,y1,x2,y2,fill=fill,outline=outline,**kw)
        pts=(x1+r,y1,x1+r,y1,x2-r,y1,x2-r,y1,x2,y1,x2,y1+r,x2,y1+r,
             x2,y2-r,x2,y2-r,x2,y2,x2-r,y2,x2-r,y2,x1+r,y2,x1+r,y2,
             x1,y2,x1,y2-r,x1,y2-r,x1,y1+r,x1,y1+r,x1,y1)
        return self.canvas.create_polygon(pts,smooth=True,splinesteps=12,fill=fill,outline=outline,**kw)
    def rule(self,y,x1=12,x2=None,diamond=False):
        x2=self.W-12 if x2 is None else x2;mid=(x1+x2)/2
        self.canvas.create_line(x1,y,x2,y,fill=self.LINE)
        if diamond:self.canvas.create_polygon(mid,y-3,mid+4,y,mid,y+3,mid-4,y,fill=self.BG,outline=self.GOLD)
    def draw_loader(self,x,y,radius=5):
        """Small non-blocking animated indicator; no additional network requests."""
        c=self.canvas;tag="async_loader"
        c.create_oval(x-radius,y-radius,x+radius,y+radius,outline=self.TRACK,width=2)
        c.create_arc(x-radius,y-radius,x+radius,y+radius,start=int(time.monotonic()*300)%360,extent=100,style="arc",outline=self.GOLD,width=2,tags=(tag,))
    def animate_loaders(self,now):
        if self.canvas.find_withtag("async_loader"):
            self.canvas.itemconfigure("async_loader",start=int(now*300)%360)
    def draw_back_button(self,x1,y1,x2,y2):
        """One visually distinct return affordance throughout the interface."""
        self.surface(x1,y1,x2,y2,self.OWN_BG,outline=self.OWN_BORDER,radius=5)
        cy=(y1+y2)/2
        label=self.t("back").lstrip("‹<←« ")
        size=10 if x2-x1>=88 else 9
        caption=self.fit(label,max(8,x2-x1-29),size,True)
        total=self.font(size,True).measure(caption)+19
        x=max(x1+9,(x1+x2-total)/2)
        self.canvas.create_line(x+10,cy,x,cy,fill=self.GOLD,width=2,capstyle="round")
        self.canvas.create_line(x+5,cy-5,x,cy,x+5,cy+5,fill=self.GOLD,width=2,joinstyle="round",capstyle="round")
        self.text(x+17,cy,caption,self.WARM,size,True)
    def row_pad(self):
        # Keep small overlay window unchanged; reward desktop space with
        # breathing room, not stretched text or excessive empty columns.
        if self.W<640 or self.H<620:return 0
        return 15 if self.maximized or (self.W>=1000 and self.H>=800) else 8
    def row_step(self,base):
        return base+2*self.row_pad()
    def metric_card(self,x,y,w,h,label,value,color=None):
        self.surface(x,y,x+w,y+h,self.CARD,radius=5)
        self.text(x+7,y+8,self.fit(label,w-14,7,True),self.MUTED,7,True)
        size=9 if h<30 else 10 if h<34 else 11
        if isinstance(value,str) and "Gils" in value:
            while size>7 and self.font(size,True).measure(value)>w-14:size-=1
        self.text(x+7,y+h-9,self.fit(value,w-14,size,True),color or self.TEXT,size,True)
    def image_icon(self,kind,value,x,y,size=22):
        key=(kind,value,size)
        if key in self.icon_images:
            self.icon_images.move_to_end(key);img=self.icon_images[key]
        else:
            raw=self.icons.get(kind,value)
            if not raw:return False
            try:
                img=tk.PhotoImage(master=self.root,data=base64.b64encode(raw).decode("ascii"))
                scale=max(1,math.ceil(max(img.width(),img.height())/size))
                if scale>1:img=img.subsample(scale,scale)
            except tk.TclError:return False
            self.icon_images[key]=img
            while len(self.icon_images)>256:self.icon_images.popitem(last=False)
        self.canvas.create_image(x,y,image=img);return True
    def job_badge(self,job,x,y,color,size=25):
        c=self.canvas;self.surface(x,y,x+size,y+size,self.CARD,outline=color,radius=5)
        if not self.image_icon("job",job,x+size/2,y+size/2,size-4):
            self.text(x+size/2,y+size/2,job,color,7,True,"center")
    def inline_avatar(self):return self.show_avatar and (self.H>=350 or getattr(self,"mode",6)<6)
    def combat_avatar_ready(self):
        # Never choose a character sprite from inferred or previous-session data.
        r=self.reader;a=r.avatar
        return bool(r.status=="live" and r.identity_confirmed and r.job_confirmed and a.local and a.job in JOBS)
    def combat_avatar_frame(self,now,wall):
        if not self.combat_avatar_ready():return ("combat_wait",int(now*5)%4)
        a=self.reader.avatar
        mode="ko" if a.dead else a.anim if wall<a.anim_until else "idle"
        return (a.job,self.avatar_gender,a.hp,a.maxhp,a.shield,mode,int(wall*2) if mode in ("idle","ko") else int((wall-a.anim_start)*15),tuple((k,int((wall-t)*15)) for k,t in a.active_effects(wall).items()))
    def draw_combat_avatar(self,wall,compact,now=None):
        offset=getattr(self,"combat_avatar_offset",88)
        self.combat_avatar_compact=compact
        if self.combat_avatar_ready():
            draw_avatar(self.canvas,self.reader.avatar,wall,compact,offset_y=offset,gender=self.avatar_gender)
        else:
            # Keep partial combat data readable with the original waiting figure
            # in the avatar slot. Use the avatar tag for layout and scroll moves.
            phase=int((time.monotonic() if now is None else now)*5)%4
            draw_waiting_sprite(self.canvas,phase,8 if compact else 16,offset,tag="avatar")
    def draw_role_tabs(self):
        self.role_tab_boxes=[];w=self.W;c=self.canvas
        drag=self.role_drag;moving=drag and drag["active"]
        order=reordered_role_tabs(self.role_tab_order,drag["mode"],drag["index"],self.display["show_mvp"]) if moving else self.role_tab_order
        modes=self.visible_role_tabs(order)
        names={0:self.t("mode_TOP"),1:self.t("mode_DPS"),2:self.t("mode_TANK"),3:self.t("mode_HEAL"),4:self.t("mode_COMP"),5:self.t("mode_MVP")}
        small=not getattr(self,"shell_content_offset",0)
        x=8 if small else 12;top=74 if small else 66;height=26 if small else 42
        self.combat_tabs_bottom=top+height
        self.surface(x,top,w-x,top+height,"#191c20",radius=7)
        cell=(w-2*x-4)/len(modes)
        for i,mode in enumerate(modes):
            x1=x+2+i*cell;x2=x1+cell-2;active=self.mode==mode
            dragged=moving and mode==drag["mode"]
            if active or dragged:self.surface(x1,top+2,x2,top+height-2,"#393124",outline=self.OWN_BORDER if dragged else "",radius=5)
            self.text((x1+x2)/2,top+height/2,self.fit(names[mode],cell-5,8 if small else 10,active or dragged),self.WARM if active or dragged else self.MUTED,8 if small else 10,active or dragged,"center")
            self.role_tab_boxes.append((mode,x1,top,x2,top+height))

    def rank_background(self,x1,y1,x2,y2,background,local=False):
        # The local row stays unambiguously marked without a heavy gold frame.
        if local:self.canvas.create_rectangle(x1,y1,x2,y2,fill=self.OWN_BG,outline="")
        elif getattr(self,"mode",0)<6 and not getattr(self,"history_open",False):self.surface(x1,y1,x2,y2,background,radius=6)
        else:self.canvas.create_rectangle(x1,y1,x2,y2,fill=background,outline="")
        if local:
            self.canvas.create_line(x1+2,y1+3,x1+2,y2-3,fill=self.OWN_BORDER,width=3,capstyle="round")
    def global_columns(self,width):
        if width>=850:layout=(("name",.30),("dps",.14),("hps",.14),("dtps",.13),("damage",.12),("heal",.10),("deaths",.07))
        elif width>=620:layout=(("name",.38),("dps",.16),("hps",.16),("dtps",.17),("deaths",.13))
        else:layout=(("name",.46),("dps",.21),("hps",.21),("deaths",.12))
        columns=[];x=12
        for metric,fraction in layout:
            cw=(width-24)*fraction;columns.append((metric,x,cw));x+=cw
        return columns
    def draw_global(self,ranks,top,compact):
        c=self.canvas;w=self.W;h=self.H-self.footer_extra();rows=[v for r in ("DPS","TANK","HEAL") for v in ranks[r]]
        key="rank:GLOBAL";cols=self.global_columns(w)
        labels={"name":self.t("history_actor"),"dps":"DPS","hps":"HPS","dtps":"DTPS","damage":self.t("stat_damage"),"heal":self.t("stat_heal"),"deaths":"K.O."}
        if self.global_sort not in {k for k,_,_ in cols}:self.global_sort="dps";self.global_desc=True
        self.surface(12,top,w-12,top+24,"#30343a",radius=5)
        for name,x,cw in cols:
            label=labels[name]+(" ▾" if self.global_desc else " ▴") if name==self.global_sort else labels[name]
            self.text(x+8 if name=="name" else x+cw-(5 if name=="deaths" else 8),top+12,self.fit(label,cw-(6 if name=="deaths" else 16),8,True),self.WARM if name==self.global_sort else self.MUTED,8,True,"w" if name=="name" else "e")
            self.global_sort_boxes.append((name,x,top,x+cw,top+24))
        rows.sort(key=lambda v:(str(v["name"]).casefold() if self.global_sort=="name" else v[self.global_sort]),reverse=self.global_desc)
        top+=27;step=self.row_step(36 if compact else 40)
        bottom=h-29
        # The compact header already gives the same team totals. Keep the
        # table total on wider/detailed views or when the avatar header is off.
        header_totals=getattr(self,"show_avatar",False) and h>=350 and w<620
        summary=bottom if header_totals else bottom-24
        cap=max(1,(summary-top)//step)
        if top+step>summary:summary=bottom;cap=max(0,(summary-top)//step)
        offset=min(self.scroll_value(key),max(0,len(rows)-cap));self.set_scroll_value(key,offset)
        mx={k:max([1]+[v[k] for v in rows]) for k in ("dps","hps","dtps")}
        for i,v in enumerate(rows[offset:offset+cap]):
            y=top+i*step;color=COLORS[v["role"]]
            self.rank_background(12,y,w-12,y+step-2,"#20242a" if i%2 else self.PANEL,v.get("is_local",False))
            icon=22 if compact else 32 if self.desktop_type_boost() else 24
            self.job_badge(v["job"],19,y+(step-icon)/2,color,icon)
            name_x=57 if self.desktop_type_boost() else 48;name_w=cols[0][2]-(name_x-12)-8
            self.text(name_x,y+11+self.row_pad(),self.fit(self.actor_label(v["name"]),max(8,name_w),9,True),self.OWN_BORDER if v.get("is_local") else self.TEXT,9,True)
            self.text(name_x,y+25+self.row_pad(),v["job"],self.MUTED,8)
            for k,x,cw in cols[1:]:
                val=self.brief_stat(v[k]) if k!="deaths" else str(v[k])
                col=self.DANGER if k=="deaths" and v[k] else self.TEXT
                self.text(x+cw-8,y+12+self.row_pad(),self.fit(val,cw-12,9,True),col,9,True,"e")
                if k in mx:
                    left=x+8;right=x+cw-8
                    c.create_line(left,y+26+self.row_pad(),right,y+26+self.row_pad(),fill=self.TRACK,width=3,capstyle="round")
                    if v[k]>0:c.create_line(left,y+26+self.row_pad(),left+(right-left)*v[k]/mx[k],y+26+self.row_pad(),fill=color if k=="dps" else COLORS["HEAL"] if k=="hps" else COLORS["TANK"],width=3,capstyle="round")
            if self.display["show_details"]:self.row_boxes.append((v["key"],12,y,w-12,y+step))
        self.draw_scrollbar(key,w-9,top,summary,len(rows),cap);self.rank_regions.append((key,12,top,w-5,summary))
        if summary<bottom and rows:
            self.surface(12,summary+1,w-12,bottom-2,self.CARD,radius=5)
            self.text(20,summary+12,self.t("farm_total"),self.WARM,8,True)
            for metric,x,cw in cols[1:]:self.text(x+cw-8,summary+12,self.fit(self.brief_stat(sum(v[metric] for v in rows)),cw-12,8,True),self.WARM,8,True,"e")
    @staticmethod
    def short(text,n):
        return text if len(text)<=n else text[:max(1,n-1)]+"…"
    @staticmethod
    def limits(roles,ranks,height,row_h,header_h):
        cap=max(0,(height-len(roles)*(header_h+4))//row_h)
        caps={r:0 for r in roles}
        # Distribute one place per group before adding more. Larger DPS groups
        # naturally get more rows by a weighted rotation.
        order=[r for r in ("DPS","TANK","HEAL","DPS","HEAL","DPS","COMP") if r in roles]
        for r in roles:
            if cap and ranks[r]:caps[r]+=1;cap-=1
        while cap>0 and any(caps[r]<len(ranks[r]) for r in roles):
            for r in order:
                if not cap:break
                if caps[r]<len(ranks[r]):
                    caps[r]+=1;cap-=1
        return caps
    def chocobo_icon(self,x,y,size):
        # Original 16x16 pixel glyph, drawn as native canvas rectangles.
        art=(
            "....DD..........",
            "...DYYD.........",
            "..DYYYYDDD......",
            "..DYYKYYDOD.....",
            "..DYYYYYYOOD....",
            "...DYYYYDOD.....",
            "....DYYD........",
            "DD..DYD.........",
            "DYDDYYYDDD......",
            ".DYYYYYYYYD.....",
            "..DYYGGYYYYD....",
            "...DYYYYYYD.....",
            "....DDDDDD......",
            ".....O..O.......",
            ".....O..O.......",
            "....OO.OO.......",
        )
        palette={"D":"#6c4827","Y":"#f3d16b","G":"#d6a542","K":"#1d202a","O":"#ef9b4d"}
        scale=size/16
        for yy,row in enumerate(art):
            for xx,pixel in enumerate(row):
                if pixel in palette:
                    self.canvas.create_rectangle(round(x+xx*scale),round(y+yy*scale),round(x+(xx+1)*scale),round(y+(yy+1)*scale),fill=palette[pixel],outline="",tags=("chocobo_icon",))

    @staticmethod
    def brief_stat(n):
        if n is None:return "N/D"
        if abs(n)>=1000000:return f"{n/1000000:.2f}M"
        if abs(n)>=10000:return f"{n/1000:.1f}k"
        return f"{n:.0f}"
    def actor_label(self,name,npc_id=None):
        if name=="Vous (nom en attente)":return self.t("self_pending")
        if npc_id:return translated_game_name(self.language,"npc",npc_id,name)
        match=re.fullmatch(r"Monstre #(\d+)",name or "")
        if match:return self.t("monster_number",id=match[1])
        return name
    def zone_label(self,zone_id,old):
        return translated_game_name(self.language,"zones",zone_id,old)
    def skill_label(self,skill,old=None):
        if isinstance(skill,int):return translated_game_name(self.language,"actions",skill,old)
        if skill in ("@dot","@hot"):return self.t(skill[1:])
        return translated_game_name(self.language,"actions",None,skill)
    def role_metric_lines(self,r,v):
        b=self.brief_stat
        pct=lambda n:"-" if n is None else f"{n:.0f}%"
        ko=f"KO {v['deaths']}"
        if r=="DPS":
            return (f"{self.t('stat_damage')} {b(v['damage'])} | {ko}",
                    f"{self.t('stat_crit')} {pct(v.get('crit_pct'))} | {self.t('stat_direct')} {pct(v.get('direct_pct'))}")
        if r=="HEAL":
            oh=self.overheal_label(v)
            return (f"{self.t('stat_heal')} {b(v['heal'])} | {ko}",
                    f"{b(v['dps'])} DPS | {oh}")
        if r=="TANK":
            return (f"{self.t('stat_taken')} {b(v['taken'])} | {b(v.get('dtps'))} DTPS",
                    f"{b(v['dps'])} DPS | {ko}")
        return (f"{self.t('stat_taken')} {b(v['taken'])} | {ko}",self.actor_label(v.get("owner","")))
    def overheal_label(self,v):
        if v.get("overheal") is not None:return f"Overheal {v['overheal']:.0f}%"
        if v.get("overheal_sample") is not None:
            return f"OH {self.t('stat_oh_partial')} : {v['overheal_sample']:.0f}% ({v['heal_coverage']:.0f}% {self.t('stat_oh_sample')})"
        return self.t("stat_oh_unknown")
    def role_primary(self,r,v,heal_key="hps"):
        if r=="DPS":return f"{self.brief_stat(v['dps'])} DPS"
        if r=="HEAL":return f"{self.brief_stat(v.get(heal_key) or 0)} {'eHPS' if heal_key=='ehps' else 'HPS'}"
        if r=="TANK":return f"{v['single']} {self.t('stat_targets')}"
        return f"{self.brief_stat(v['dps'])} / {self.brief_stat(v['hps'])}"
    def section(self,r,rows,limit,x,y,w,row_h,header_h,compact,offset=None,draw_bar=True):
        c=self.canvas;color=COLORS[r];start_y=y;key="rank:"+r
        if offset is None:
            offset=min(self.scroll_value(key),max(0,len(rows)-limit));self.set_scroll_value(key,offset)
        self.surface(x,y,x+w,y+header_h,self.CARD,radius=5)
        icon_offset=20 if r=="COMP" else 0
        if r=="COMP":self.chocobo_icon(x+5,y+(header_h-16)/2,16)
        caption=self.fit(self.t(r),w-50-icon_offset,9 if compact else 10,True)
        self.text(x+7+icon_offset,y+header_h/2,caption,color,9 if compact else 10,True)
        self.text(x+w-7,y+header_h/2,f"{offset+1}-{min(len(rows),offset+limit)}/{len(rows)}" if limit else f"0/{len(rows)}",self.MUTED,8,False,"e")
        y+=header_h+2;row_top=y
        heal_key=heal_metric(rows) if r=="HEAL" else "hps"
        metric=lambda v:v["dps"] if r in ("DPS","COMP") else v["single"] if r=="TANK" else (v.get(heal_key) or 0)
        mx=max([1]+[metric(v) for v in rows])
        for i,v in enumerate(rows[offset:offset+limit],offset+1):
            value=metric(v);self.rank_background(x,y+1,x+w,y+row_h-3,"#20242a",v.get("is_local",False))
            c.create_line(x+8,y+row_h-6,x+w-8,y+row_h-6,fill=self.TRACK,width=3,capstyle="round")
            if value>0:c.create_line(x+8,y+row_h-6,x+8+(w-16)*value/mx,y+row_h-6,fill=color,width=3,capstyle="round")
            cy=y+10+self.row_pad()
            self.text(x+5,cy,f"{i:02}",self.MUTED,8,True)
            if r!="COMP":self.job_badge(v["job"],x+24,y+1+self.row_pad(),COLORS[v["role"]],24 if self.desktop_type_boost() else 18)
            else:self.text(x+24,cy,v["job"],color,8,True)
            label_x=x+77 if r=="COMP" else x+(55 if self.desktop_type_boost() else 47)
            from tkinter import font
            primary=self.role_primary(r,v,heal_key)
            size=9 if compact else 10
            pw=font.Font(root=self.root,family="Segoe UI",size=size,weight="bold").measure(primary)
            self.text(label_x,cy,self.fit(self.actor_label(v["name"]),max(18,w-(label_x-x)-pw-16),size,True),self.OWN_BORDER if v.get("is_local") else self.TEXT,size=size,bold=True)
            self.text(x+w-7,cy,primary,color,size,True,"e")
            for j,line in enumerate(self.role_metric_lines(r,v)):
                if self.desktop_type_boost() and w>=550:
                    self.text(x+10+j*w/2,y+self.row_pad()+36,self.fit(line,w/2-24,9),self.MUTED,9)
                else:self.text(x+8,y+self.row_pad()+(24 if row_h<=50 else 28)+j*(12 if row_h<=50 else 14),self.fit(line,w-16,8),self.MUTED,8)
            if r!="COMP" and "key" in v and self.display["show_details"]:
                self.row_boxes.append((v["key"],x,y,x+w,y+row_h))
            y+=row_h
        if draw_bar and len(rows)>limit and limit:
            self.draw_scrollbar(key,x+w+3,row_top,y,len(rows),limit)
            self.rank_regions.append((key,x,start_y,x+w+10,y))
        return y+3
    def rank_group(self,group,ranks,x,top,width,avail,row_h,header_h,compact):
        limits=self.limits(group,ranks,avail,row_h,header_h)
        if all(limits.values()):
            y=top
            for role in group:y=self.section(role,ranks[role],limits[role],x,y,width,row_h,header_h,compact)
            return
        flat=[(role,i) for role in group for i in range(len(ranks[role]))]
        if not flat:return
        key="rank:ALL:"+"/".join(group)
        offset=min(self.scroll_value(key),len(flat)-1);self.set_scroll_value(key,offset)
        y=top;pos=offset
        while pos<len(flat):
            role,start=flat[pos];remaining=top+avail-y
            n=min(len(ranks[role])-start,max(0,(remaining-header_h-5)//row_h))
            if n<=0:break
            y=self.section(role,ranks[role],n,x,y,width,row_h,header_h,compact,offset=start,draw_bar=False)
            pos+=n
        shown=pos-offset
        if shown:
            self.draw_scrollbar(key,x+width+3,top,top+avail,len(flat),shown,maximum=len(flat)-1)
            self.rank_regions.append((key,x,top,x+width+10,top+avail))
    def farm_poll(self):
        new_harvest=False
        while self.reader.gather_queue:
            t,event,job,item,qty=self.reader.gather_queue.popleft()
            new_harvest=self.farm.direct(t,event,job,item,qty) or new_harvest
        try:self.farm.poll()
        except (OSError,ValueError):pass
        self.market.poll()
        if hasattr(self,"opp_scanner"):self.poll_farm_tools()
        for row in self.farm.rows.values():
            if row.name.startswith("Item #"):
                name=self.market.item_name(row.item,"fr")
                if name:row.name=name;self.farm.dirty=True
        self.farm.save()
        self.update_job_tab(new_harvest)
        if self.mode==6:self.market.catalog()

    def update_job_tab(self,new_harvest=False):
        avatar_job=self.reader.avatar.job
        if avatar_job in JOBS and avatar_job!=self.farm_last_avatar:
            self.farm_last_avatar=avatar_job;self.farm_live_seen=time.time()
        logged_ts,logged_job=self.farm.last_job
        # Native log may report COMBAT_JOB (-1), meaning a combat job without
        # the exact class ID. Treat it as combat, not unknown.
        job=logged_job if logged_ts>=self.farm.cutoff and logged_ts>=self.farm_live_seen else avatar_job
        def group(j):
            return "farm" if j in GATHER.JOB_CODES else "combat" if j==GATHER.COMBAT_JOB or j in JOBS else None
        before=group(self.farm_job);after=group(job)
        if job!=self.farm_job:
            self.farm_job=job;self.nextdraw=0
        # Maintain the last known category through temporary unknown job events.
        previous=getattr(self,"last_job_category",None) or before
        if after:self.last_job_category=after
        changed=bool(after and after!=previous)
        if changed:
            if previous:self.tab_manual=False
            if not self.tab_manual and self.mode!=7:
                self.detail_key=None;self.detail_session=None
                if after=="farm" and self.mode!=6:
                    self.farm_previous_mode=self.mode;self.mode=6
                elif after=="combat" and previous=="farm" and self.mode==6:
                    modes=range(6 if self.display["show_mvp"] else 5)
                    self.mode=self.farm_previous_mode if self.farm_previous_mode in modes else 0
                self.nextdraw=0
        if new_harvest:self.farm_anim_start=time.time()
        # Delayed log receipts must not undo an observed switch back to combat.
        if new_harvest and after!="combat" and self.mode not in (6,7) and not self.tab_manual:
            self.farm_previous_mode=self.mode;self.detail_key=None;self.detail_session=None;self.mode=6;self.nextdraw=0
    def choose_farm_world(self):
        from tkinter import ttk
        if getattr(self,"farm_world_window",None) and self.farm_world_window.winfo_exists():
            self.farm_world_window.lift();return
        self.market.catalog()
        win=tk.Toplevel(self.root);self.farm_world_window=win;win.title("Luciole - "+self.t("farm_world"))
        win.geometry("360x210");win.attributes("-topmost",True);win.configure(bg=self.BG)
        tk.Label(win,text=self.t("farm_datacenter"),bg=self.BG,fg=self.TEXT).pack(pady=(12,4))
        dc=ttk.Combobox(win,state="readonly",width=31);dc.pack(pady=4)
        tk.Label(win,text=self.t("farm_world"),bg=self.BG,fg=self.TEXT).pack(pady=(8,4))
        choice=ttk.Combobox(win,width=31);choice.set(self.farm_world);choice.pack(pady=4)
        initialized=[False]
        def names_of(center):
            ids=self.market.centers.get(center,[])
            return sorted(n for n,v in self.market.worlds.items() if v in ids)
        def dc_change(_e=None):
            names=names_of(dc.get());choice.configure(values=names,state="readonly")
            if choice.get() not in names:choice.set(names[0] if names else "")
        def refresh():
            if not win.winfo_exists():return
            if self.market.centers and not initialized[0]:
                centers=sorted(self.market.centers);dc.configure(values=centers)
                wid=self.market.worlds.get(self.farm_world)
                center=next((x for x in centers if wid in self.market.centers[x]),centers[0])
                dc.set(center);dc_change();initialized[0]=True
            elif not self.market.centers and self.market.catalog_error:
                choice.configure(state="normal");dc.configure(values=[])
            win.after(1000,refresh)
        def confirm():
            value=choice.get().strip()
            if self.market.worlds:
                names={n.casefold():n for n in names_of(dc.get())}
                if value.casefold() not in names:return
                value=names[value.casefold()]
            elif not value or not self.LAUNCHER_PREFS.valid_world(value):return
            if value!=self.farm_world and getattr(self,"opp_scanner",None):self.stop_opportunities()
            self.farm_world=value;self.farm_chart_world=None;self.farm_scroll=0;self.save_launcher_preferences("farm_world");self.save();win.destroy();self.draw()
        dc.bind("<<ComboboxSelected>>",dc_change)
        ttk.Button(win,text=self.t("confirm"),command=self.moogle_command(confirm)).pack(pady=9)
        choice.bind("<Return>",lambda _e:confirm());refresh();choice.focus_set()
    def start_recipe_search(self,_event=None):
        if getattr(self,"recipe_placeholder",False):
            self.recipe_placeholder=False;self.recipe_entry_sync=True;self.recipe_var.set("");self.recipe_entry_sync=False
            self.recipe_entry.configure(fg=self.TEXT)
        if not self.recipe_editing:
            self.recipe_editing=True
            if not self.preview:
                self.nofocus()
                if not self.detached:
                    self.u.SetForegroundWindow.argtypes=[ctypes.c_void_p]
                    self.u.SetForegroundWindow(self.hwnd)
        self.recipe_entry.focus_force()
    def finish_recipe_search(self,_event=None):
        if self.recipe_editing:
            self.recipe_editing=False
            if self.recipe_entry is not None and self.root.focus_get()==self.recipe_entry:self.canvas.focus_set()
            if not self.preview:self.nofocus()
        return "break" if _event is not None and getattr(_event,"keysym","")=="Escape" else None
    def recipe_search_changed(self,*_args):
        if self.recipe_entry_sync:return
        if self.recipe_search_timer is not None:self.root.after_cancel(self.recipe_search_timer)
        self.recipe_search_timer=self.root.after(70,self.apply_recipe_search)
    def apply_recipe_search(self):
        self.recipe_search_timer=None
        value=self.recipe_var.get()[:100]
        if value!=self.recipe_query:
            self.recipe_query=value;self.farm_scroll=0;self.draw()
    def render_recipe_search(self,geometry=None,placeholder=None):
        if self.recipe_entry is None:
            self.recipe_var=tk.StringVar(master=self.root)
            self.recipe_entry=tk.Entry(self.root,textvariable=self.recipe_var,bg=self.CARD,fg=self.TEXT,insertbackground=self.WARM,selectbackground="#57504a",relief="flat",font=("Segoe UI",9))
            self.recipe_var.trace_add("write",self.recipe_search_changed)
            self.recipe_entry.bind("<Button-1>",self.start_recipe_search)
            self.recipe_entry.bind("<FocusOut>",self.finish_recipe_search)
            self.recipe_entry.bind("<Escape>",self.finish_recipe_search)
        if self.recipe_search_timer is None:
            self.recipe_placeholder=bool(placeholder and not self.recipe_query and not self.recipe_editing)
            desired=placeholder if self.recipe_placeholder else self.recipe_query
            if self.recipe_var.get()!=desired:
                self.recipe_entry_sync=True;self.recipe_var.set(desired);self.recipe_entry_sync=False
        if geometry:
            x,y,w,h=geometry
            self.recipe_entry.configure(bg="#20242a",fg=self.MUTED if getattr(self,"recipe_placeholder",False) else self.TEXT,font=self.dash_font(12 if h>22 else 11))
            self.recipe_entry.place(x=int(x),y=int(y),width=max(28,int(w)),height=int(h))
        else:
            self.recipe_entry.configure(bg=self.CARD,fg=self.TEXT,font=("Segoe UI",9))
            self.recipe_entry.place(x=90,y=97,width=max(40,self.W-132),height=20)
    def hide_recipe_search(self):
        if self.recipe_search_timer is not None:
            self.root.after_cancel(self.recipe_search_timer);self.recipe_search_timer=None
        if self.recipe_entry is not None:self.recipe_entry.place_forget()
        self.finish_recipe_search()
    def farm_action(self,action,value):
        if action.startswith("tool_") and self.handle_farm_tool_action(action,value):return
        if action=="dash_filter":self.dash_choose_job();return
        if action in ("farm_nav","farm_home","recipes"):
            self.open_farm_destination("catalog" if action=="recipes" else "home" if action=="farm_home" else value)
        elif action=="recipe_category":
            self.recipe_category=value;self.recipe_job=None;self.recipe_id=None;self.recipe_query="";self.recipe_expanded.clear();self.recipe_group_query=None;self.farm_scroll=0
            self.catalog_placeholder=False;self.tool_set("catalog_search","")
            if value=="gather" and self.resource_catalog is None:self.resource_catalog=ResourceCatalog()
        elif action=="recipe_all":
            self.recipe_high_only=False;self.recipe_favorites_only=False;self.recipe_group_query=None;self.farm_scroll=0
        elif action=="recipe_favorite":
            if value in self.recipe_favorites:self.recipe_favorites.remove(value)
            else:self.recipe_favorites.add(value)
            self.save()
        elif action=="recipe_favorites_only":self.recipe_favorites_only=not self.recipe_favorites_only;self.recipe_group_query=None;self.farm_scroll=0
        elif action=="recipe_high_only":self.recipe_high_only=not self.recipe_high_only;self.recipe_group_query=None;self.farm_scroll=0
        elif action=="recipe_job":self.recipe_job=value;self.recipe_id=None;self.recipe_query="";self.recipe_expanded.clear();self.recipe_group_query=None;self.farm_scroll=0
        elif action=="recipe_detail":
            self.recipe_id=value;self.recipe_quality="NQ";self.farm_scroll=0
            self.farm_chart_visible=True;self.farm_chart_world=None
            if self.farm_recipe_purpose:self.open_recipe_tool(self.farm_recipe_purpose)
        elif action=="recipe_clear":
            self.recipe_query="";self.farm_scroll=0;self.recipe_expanded.clear();self.recipe_group_query=None
            if self.recipe_search_timer is not None:self.root.after_cancel(self.recipe_search_timer);self.recipe_search_timer=None
        elif action=="recipe_group":
            if value in self.recipe_expanded:self.recipe_expanded.remove(value)
            else:self.recipe_expanded.add(value)
        elif action=="recipe_quality":self.recipe_quality="HQ" if self.recipe_quality=="NQ" else "NQ"
        elif action=="recipe_back":
            if getattr(self,"farm_tool_from_op",False) and self.recipe_id is not None:
                self.farm_tool_from_op=False;self.farm_tool="opportunities";self.recipe_id=None
            elif self.recipe_id is not None:self.recipe_id=None
            elif self.recipe_job is not None:self.recipe_job=None;self.recipe_query="";self.recipe_expanded.clear();self.recipe_group_query=None
            else:self.reset_farm_navigation()
            self.farm_scroll=0
        elif action=="world":self.choose_farm_world()
        elif action=="reset":
            if time.monotonic()<self.farm_reset_until:
                self.farm.reset();self.farm_scroll=0;self.farm_compare=None;self.farm_reset_until=0
            else:self.farm_reset_until=time.monotonic()+5
        elif action=="compare":
            self.farm_compare=value;self.farm_scroll=0;self.farm_chart_visible=True;self.farm_chart_world=None;self.farm_ingredient_back=None;self.market.catalog()
        elif action=="ingredient_chart":
            self.farm_ingredient_back=(self.recipe_open,self.farm_scroll,self.farm_chart_visible)
            self.recipe_open=False;self.farm_compare=value;self.farm_scroll=0;self.farm_chart_visible=True;self.farm_chart_world=None;self.market.catalog()
        elif action=="market_jump":
            self.page_scroll=max(0,min(self.page_max,value))
        elif action=="chart_toggle":
            self.farm_chart_visible=not self.farm_chart_visible;self.farm_scroll=0
        elif action=="chart_world":
            self.farm_chart_world=value;self.farm_chart_visible=True
            if self.farm_compare and dashboard_variant(self.W,self.H)=="compact":
                self.page_scroll=max(0,min(getattr(self,"page_max",0),getattr(self,"market_chart_top",43)-43))
        elif action=="chart_quality" and self.farm_compare:
            item,quality,name=self.farm_compare
            if quality in ("HQ","NQ"):self.farm_compare=(item,"HQ" if quality=="NQ" else "NQ",name)
        elif action=="back":
            self.farm_compare=None;self.farm_scroll=0;self.farm_chart_world=None
            if self.farm_ingredient_back:
                self.recipe_open,self.farm_scroll,self.farm_chart_visible=self.farm_ingredient_back;self.farm_ingredient_back=None
        self.draw()
    @staticmethod
    def farm_num(n):
        return f"{n:,.0f}".replace(","," ")
    def farm_home_offset(self):
        return 36 if self.W>=520 else 67
    def farm_avatar_visible(self):
        return (self.show_avatar and not self.farm_compare and not self.recipe_open and not self.waiting_token
                and (not self.combat_avatar_ready() or self.reader.avatar.job in GATHER.JOB_CODES))
    def farm_avatar_frame(self,now,wall):
        if not self.farm_avatar_visible():return ("farm_hidden",)
        if not self.combat_avatar_ready():return ("farm_wait",int(now*5)%4)
        return ("farm",self.reader.avatar.job,self.avatar_gender,farm_pose(wall-self.farm_anim_start,wall))
    def draw_farm_avatar(self,now,monotonic=None):
        c=self.canvas;c.delete("farm_avatar")
        if not self.farm_avatar_visible():return
        dashboard=getattr(self,"dashboard_active",False)
        if dashboard:
            origin=getattr(self,"dash_avatar_origin",None)
            if not origin:return
        else:
            offset=self.farm_home_offset();origin=(28,114+offset)
        if not self.combat_avatar_ready():
            # A persisted ledger's last job is not proof of the current character.
            phase=int((time.monotonic() if monotonic is None else monotonic)*5)%4
            draw_waiting_sprite(c,phase,origin[0]-16,origin[1]-18,scale=1,tag="farm_avatar")
            return
        job=JOBS[self.reader.avatar.job]
        elapsed=now-self.farm_anim_start
        pose=farm_pose(elapsed,now)
        art=avatar_sprite(c,job,self.avatar_gender,32,pose)
        if dashboard:
            if art:c.create_image(*origin,image=art,tags=("farm_avatar",))
            return
        if art:
            c.create_image(28,114+offset,image=art,tags=("farm_avatar",))
            if 0<=elapsed<.9:
                c.create_line(37,100+offset,37,106+offset,fill=self.GOLD,width=2,tags=("farm_avatar",))
                c.create_line(34,103+offset,40,103+offset,fill=self.GOLD,width=2,tags=("farm_avatar",))
        else:
            pixels=pixel_sprite(job);dy=int(now*2)%2
            for (x,y),color in pixels.items():
                c.create_rectangle(12+x,98+y-dy+offset,13+x,99+y-dy+offset,fill=color,outline="",tags=("farm_avatar",))
    def draw_farm_tooltip(self):
        c=self.canvas;c.delete("farm_tooltip")
        if not self.farm_hover_pos:return
        x,y=self.farm_hover_pos
        boxes=list(getattr(self,"shell_nav_labels",[]))
        farm_active=not self.waiting_token and not self.settings_open and not self.history_open and self.mode==6
        if farm_active:boxes+=self.farm_name_boxes
        points=getattr(self,"sale_points",[]) if farm_active else []
        if points:
            nearest=min(points,key=lambda point:(x-point[0])**2+(y-point[1])**2)
            px,py,stamp,price,qty=nearest
            if (x-px)**2+(y-py)**2<=64:
                label=self.t("sales_point",when=dt.datetime.fromtimestamp(stamp).strftime("%d/%m %H:%M"),price=self.farm_num(price),qty=self.farm_num(qty))
                boxes=[(label,px-8,py-8,px+8,py+8)]
        for label,x1,y1,x2,y2 in boxes:
            if x1<=x<=x2 and y1<=y<=y2:
                from tkinter import font
                f=font.Font(root=self.root,family="Segoe UI",size=9)
                width=min(self.W-24,max(80,f.measure(label)+18))
                tx=max(6,min(x1,self.W-width-6))
                lines=max(1,(f.measure(label)+max(1,width-16)-1)//max(1,width-16)+1)
                height=lines*15+10
                ty=y2+5 if y2+5+height<self.H-5 else max(5,y1-height-5)
                c.create_rectangle(tx,ty,tx+width,ty+height,fill="#35302a",outline="#c7aa72",tags=("farm_tooltip",))
                c.create_text(tx+8,ty+height/2,text=label,width=width-16,anchor="w",fill=self.TEXT,font=("Segoe UI",9),tags=("farm_tooltip",))
                c.tag_raise("farm_tooltip");return
    def farm_item_label(self,item,old=""):
        name=self.market.item_name(item,game_lang(self.language))
        if name:return name
        if self.language=="fr" and old and not old.startswith("Item #"):return old
        return self.t("item_number",id=item)
    def market_label(self,world,item,quality):
        status=self.market.status(world,item,quality)
        return self.t("market_untradeable") if status=="non-marchand" else self.t("market_world_missing") if status=="monde?" else status
    def demand_label(self,d,item=None):
        if d is None:
            if not self.farm_world or not self.market.enabled or (self.farm_world,item) in self.market.demand_cache:return self.t("unavailable")
            return self.t("recipe_demand_wait")
        label=self.t("recipe_demand_24",units=self.farm_num(d.units24),sales=d.sales24)+" | "+self.t("recipe_demand_14",days=d.strong_days,median=self.farm_num(d.median_units))
        if d.partial or d.stale:label+=" | "+self.t("recipe_demand_partial")
        return label
    def draw_sales_chart(self,item,quality,top,bottom,world=None,quote=None,untradeable=False):
        if bottom-top<60:return
        c=self.canvas;w=self.W;world=world if world is not None else self.farm_world
        self.surface(12,top,w-12,bottom,self.PANEL,radius=7)
        title=self.t("sales_header",world=world or "—",q=quality)
        self.text(20,top+11,self.fit(title,w-40,8,True),self.WARM,8,True)
        if untradeable or quality=="COL":
            self.text(w/2,(top+bottom)/2,self.fit(self.t("market_untradeable"),w-36,9),self.MUTED,9,False,"center");return
        if not world:
            self.text(w/2,(top+bottom)/2,self.fit(self.t("farm_pick_world"),w-36,9),self.MUTED,9,False,"center");return
        if quote is None:quote=self.market.request(world,item,quality)
        if quote is None:
            loading=self.market.status(world,item,quality)=="..."
            self.text(w/2,(top+bottom)/2+(10 if loading else 0),self.fit(self.t("sales_loading" if loading else "sales_unavailable"),w-36,9),self.MUTED,9,False,"center")
            if loading:self.draw_loader(w/2,(top+bottom)/2-7,7)
            return
        samples=getattr(quote,"sales",())
        if not samples:
            self.text(w/2,(top+bottom)/2,self.fit(self.t("sales_none"),w-36,9),self.MUTED,9,False,"center");return
        count=self.t("sales_count",n=len(samples))
        upload=getattr(quote,"upload_time",0)
        if upload and time.time()-upload/1000>2*86400:count+=" · "+self.t("sales_stale")
        # Give the header its own line when the window is narrow.
        self.text(w-20,top+25,self.fit(count,w-40,7),self.MUTED,7,False,"e")
        x1,x2=55,w-22;y1,y2=top+35,bottom-19
        points,domain=GATHER.sale_plot(samples,x1,y1,x2,y2)
        if not points:return
        lo,hi=domain
        for frac in (0,.5,1):
            yy=y2-(y2-y1)*frac;val=lo+(hi-lo)*frac
            c.create_line(x1,yy,x2,yy,fill=self.LINE)
            self.text(x1-5,yy,self.fit(self.brief_stat(val),36,7),self.MUTED,7,False,"e")
        color=self.GOLD if quality=="HQ" else "#8bbcf3"
        if len(points)>1:c.create_line(*[coord for point in points for coord in point[:2]],fill=color,width=2,joinstyle="round",capstyle="round")
        for px,py,stamp,price,qty in points:
            c.create_oval(px-2,py-2,px+2,py+2,fill=color,outline="")
        if not hasattr(self,"sale_points"):self.sale_points=[]
        self.sale_points.extend(points)
        oldest=dt.datetime.fromtimestamp(samples[0][0]);latest=dt.datetime.fromtimestamp(samples[-1][0])
        datefmt="%H:%M" if oldest.date()==latest.date() else "%d/%m %H:%M"
        self.text(x1,bottom-9,oldest.strftime(datefmt),self.MUTED,7)
        self.text(x2,bottom-9,latest.strftime(datefmt),self.MUTED,7,False,"e")

    def draw_catalogue_list(self,compact):
        """One native catalog list for both gathering and crafting; unchanged data model."""
        c=self.canvas;w=self.W;h=self.H-self.footer_extra();t=self.t
        wide=getattr(self,"shell_content_offset",0)>=200;small=not getattr(self,"shell_content_offset",0)
        left=10 if small else 12;right=w-10 if small else w-12;span=right-left
        gather=self.recipe_category=="gather";picker=bool(self.farm_recipe_purpose)
        catalog=self.resource_catalog if gather else self.recipe_catalog
        if not catalog or not catalog.recipes:
            self.dash_text(left,100,t("recipe_unavailable"),12,self.MUTED,width=span)
            self.dash_button(right-80,55,right,84,t("back"),"recipe_back");return
        job_label=t("recipe_job_"+str(self.recipe_job))
        rows=catalog.find(self.recipe_job,game_lang(self.language),self.recipe_query)
        if self.recipe_favorites_only:rows=[r for r in rows if r.id in self.recipe_favorites]
        progress=None
        if self.recipe_high_only:
            high,checked,total,failed=self.market.scan_demand(self.farm_world,[r.result for r in rows if r.result not in catalog.untradeable])
            rows=[r for r in rows if r.result in high];progress=(checked,total,failed,len(rows))
        filter_key=(self.recipe_query,self.recipe_favorites_only,self.recipe_high_only,self.farm_world,self.recipe_job)
        groups={start for start,_ in level_groups(rows)}
        if self.recipe_group_query!=filter_key:
            self.recipe_expanded=groups.copy() if self.recipe_query.strip() or self.recipe_favorites_only or self.recipe_high_only else set()
            self.recipe_auto_groups=groups.copy();self.recipe_group_query=filter_key
        elif self.recipe_high_only:
            self.recipe_expanded.update(groups-self.recipe_auto_groups);self.recipe_auto_groups.update(groups)
        count_token="recipe_resource_count" if gather else "recipe_count"
        shown=accordion_rows(rows,self.recipe_expanded)
        wid=self.market.worlds.get(self.farm_world)
        dc=next((k for k,ids in self.market.centers.items() if wid is not None and wid in ids),"")
        world=self.farm_world+(" · "+dc if dc else "") if self.farm_world else t("farm_pick_world")
        trail=self.farm_trail();x=left;y=44 if small else 48
        for index,(label,action) in enumerate(trail):
            if index==len(trail)-1:action=None
            bw=min(self.dash_font(11 if small else 12,True).measure(label)+8,max(40,span-12))
            if x+bw>right and x>left:x=left;y+=19
            self.dash_text(x+3,y,label,11 if small else 12,self.GOLD if action else self.MUTED,True,width=bw-6)
            if action:self.breadcrumb_boxes.append((action,x,y-9,x+bw,y+9))
            x+=bw+9
            if action:self.dash_text(x-4,y,"›",11,self.MUTED,anchor="center")
        title_y=y+25
        self.dash_text(left,title_y,job_label,18 if small else 30,self.TEXT,True,width=span-(78 if small else 200))
        if small:
            self.dash_button(right-64,title_y-11,right,title_y+13,t("back"),"recipe_back",size=11)
            self.dash_text(left,title_y+18,world,10,self.MUTED,width=span)
            self.farm_boxes.append(("world",None,left,title_y+10,right,title_y+25))
            search_y=title_y+29;sh=25
        else:
            self.dash_button(right-162,title_y-16,right-84,title_y+16,self.tool_t("home"),"farm_home",active=True)
            self.dash_button(right-78,title_y-16,right,title_y+16,t("back"),"recipe_back")
            self.dash_text(right-184,title_y,world,12,self.MUTED,anchor="e",width=span*.36)
            self.farm_boxes.append(("world",None,right-184-span*.36,title_y-15,right-175,title_y+15))
            search_y=title_y+42;sh=36
            self.dash_text(left,title_y+28,t(count_token,n=len(rows)),13,self.GOLD,True,width=span*.6)
        self.surface(left,search_y,right,search_y+sh,"#20242a",radius=6)
        self.dash_text(left+13,search_y+sh/2,"⌕",15,self.MUTED,anchor="center")
        self.render_recipe_search((left+27,search_y+3,span-62,sh-6),t("catalog_search_resource" if gather else "catalog_search_recipe"))
        self.dash_button(right-29,search_y+3,right-3,search_y+sh-3,"×","recipe_clear",size=14)
        filter_y=search_y+sh+6;fh=23 if small else 28
        labels=(t(count_token,n=len(rows)) if small else t("catalog_all_resources" if gather else "catalog_all_recipes"),t("recipe_demand_filter"),"☆ "+t("recipe_favorites"))
        actions=("recipe_all","recipe_high_only","recipe_favorites_only")
        states=(not self.recipe_high_only and not self.recipe_favorites_only,self.recipe_high_only,self.recipe_favorites_only)
        x=left
        for i,(label,action,selected) in enumerate(zip(labels,actions,states)):
            bw=span/3-4 if small else max(92,self.dash_font(12,True).measure(label)+20)
            self.dash_button(x,filter_y,x+bw,filter_y+fh,label,action,active=selected,size=10 if small else 12)
            x+=bw+5
        top=filter_y+fh+9
        if progress is not None:
            checked,total,failed,found=progress
            info=t("recipe_demand_progress",done=checked,total=total,n=found) if self.farm_world else t("farm_pick_world")
            analyzing=bool(self.farm_world and checked+failed<total and (self.market.demand_pending or self.market.screen_pending))
            if analyzing:self.draw_loader(left+7,top+7,5)
            self.dash_text(left+(20 if analyzing else 0),top+7,info,10,self.GOLD,width=span-(20 if analyzing else 0))
            self.farm_name_boxes.append((info+" | "+t("recipe_demand_failed",n=failed),left,top,right,top+15));top+=21
        # The list remains a real virtualized accordion; only visible rows fetch prices/demand.
        row_h=43 if not small else 34;group_h=43 if not small else 25;gap=5 if not small else 4
        heights=[(group_h if kind=="group" else row_h)+gap for kind,_,_ in shown]
        room=max(0,h-30-top);maximum=len(shown)
        while maximum>0 and room>=heights[maximum-1]:
            maximum-=1;room-=heights[maximum]
        maximum=max(0,min(maximum,len(shown)-1))
        self.farm_scroll=min(max(0,self.farm_scroll),maximum);yy=top;cap=0
        for kind,ident,data in shown[self.farm_scroll:]:
            step=(group_h if kind=="group" else row_h)+gap
            if yy+step>h-30:break
            cap+=1
            if kind=="group":
                opened=ident in self.recipe_expanded
                self.surface(left,yy,right,yy+group_h,"#393124" if opened else "#20242a",radius=6)
                level=t("recipe_level",n=f"{ident}–{ident+9}") if ident else t("unavailable")
                ax=left+13;ay=yy+group_h/2
                coords=(ax-4,ay-2,ax,ay+2,ax+4,ay-2) if opened else (ax-2,ay-4,ax+2,ay,ax-2,ay+4)
                c.create_line(*coords,fill=self.GOLD,width=2,capstyle="round",joinstyle="round")
                self.dash_text(left+25,ay,level,13 if not small else 11,self.GOLD,True,width=span*.55-13)
                self.dash_text(right-12,yy+group_h/2,t(count_token,n=data),11 if not small else 10,self.MUTED,anchor="e",width=span*.43)
                self.farm_boxes.append(("recipe_group",ident,left,yy,right,yy+group_h));yy+=step;continue
            r=data;self.surface(left,yy,right,yy+row_h,"#191c20",radius=5)
            icon=22 if not small else 18;ix=left+10 if not small else left+6
            self.image_icon("item",r.result,ix+icon/2,yy+row_h/2,icon)
            label=catalog.name(r.result,game_lang(self.language));fav=r.id in self.recipe_favorites
            demand=None if picker or r.result in catalog.untradeable else self.market.demand(self.farm_world,r.result)
            q=None if picker or r.result in catalog.untradeable else self.market.request(self.farm_world,r.result,"NQ")
            price="" if picker else self.farm_num(q.mean)+" Gils/u" if q and q.mean is not None else t("market_untradeable") if r.result in catalog.untradeable else self.market_label(self.farm_world,r.result,"NQ")
            if not gather and r.hq and q and q.mean is not None:price="NQ "+price
            level=t("recipe_level",n=r.level)
            star=right-15;badge_w=64 if not small else 54;badge_right=star-12
            label_x=ix+icon+8
            if not small:
                # Reserve the exact same level and price columns even with no demand badge.
                price_w=132 if wide else 116;level_w=75 if wide else 62
                price_x=badge_right-badge_w-10-price_w;level_x=price_x-level_w
                self.dash_text(label_x,yy+row_h/2,label,13,self.TEXT,True,width=max(24,level_x-label_x-10))
                self.dash_text(level_x,yy+row_h/2,level,11,self.MUTED,width=level_w-6)
                self.dash_text(price_x,yy+row_h/2,price,11,self.MUTED,width=price_w-6)
            else:
                self.dash_text(label_x,yy+10,label,11,self.TEXT,True,width=max(24,badge_right-badge_w-label_x-3))
                self.dash_text(label_x,yy+24,level,9,self.MUTED,width=48)
                self.dash_text(label_x+50,yy+24,price,9,self.MUTED,width=max(30,star-label_x-64))
            if demand and demand.high:
                self.dash_text(badge_right,yy+(10 if small else row_h/2),t("recipe_demand_high"),9 if small else 10,"#79d9b0",True,"e",badge_w)
            elif not picker and demand is None and (self.farm_world,r.result) in self.market.demand_pending:
                self.draw_loader(badge_right-5,yy+(10 if small else row_h/2),4)
            self.dash_text(star,yy+row_h/2,"★" if fav else "☆",16 if not small else 14,self.GOLD,False,"center")
            self.farm_boxes.append(("recipe_favorite",r.id,right-30,yy,right,yy+row_h))
            self.farm_boxes.append(("recipe_detail",r.id,left,yy,right-31,yy+row_h))
            self.farm_name_boxes.append((label+" | "+level+" | "+price+(" | "+self.demand_label(demand) if demand else ""),left,yy,right,yy+row_h));yy+=step
        if not rows:
            msg=t("recipe_no_results")
            if progress is not None and not self.farm_world:msg=t("farm_pick_world")
            elif progress is not None and progress[0]+progress[2]<progress[1]:msg=t("recipe_demand_wait")
            self.dash_text(left,top+13,msg,12,self.MUTED,width=span)
        self.draw_scrollbar("farm_scroll",w-8,top,h-29,len(shown),cap,maximum=maximum)

    def draw_catalogue_detail(self,compact):
        """The resource and recipe detail cards retain all original pricing and actions."""
        w=self.W;h=self.H-self.footer_extra();t=self.t
        wide=getattr(self,"shell_content_offset",0)>=200;small=not getattr(self,"shell_content_offset",0)
        left=10 if small else 12;right=w-left;span=right-left
        gather=self.recipe_category=="gather";catalog=self.resource_catalog if gather else self.recipe_catalog
        r=catalog.recipes.get(self.recipe_id) if catalog else None
        if r is None:
            self.dash_button(right-80,55,right,84,t("back"),"recipe_back");self.dash_text(left,100,t("recipe_unavailable"),12,self.MUTED,width=span);return
        item=r.result;quality="NQ" if gather else self.recipe_quality;lang=game_lang(self.language)
        name=catalog.name(item,lang);title=name if gather else name+f" ×{r.quantity}"
        wid=self.market.worlds.get(self.farm_world)
        dc=next((k for k,ids in self.market.centers.items() if wid is not None and wid in ids),"")
        world=self.farm_world+(" · "+dc if dc else "") if self.farm_world else t("farm_pick_world")
        trail=self.farm_trail();x=left;y=44 if small else 48
        for index,(label,action) in enumerate(trail[:-1]):
            bw=min(self.dash_font(11 if small else 12,True).measure(label)+8,max(40,span-76))
            if x+bw>right-(72 if small else 90) and x>left:x=left;y+=18
            self.dash_text(x+3,y,label,11 if small else 12,self.GOLD,True,width=bw-6)
            if action:self.breadcrumb_boxes.append((action,x,y-9,x+bw,y+9))
            x+=bw+9
            if index<len(trail)-2:self.dash_text(x-4,y,"›",11,self.MUTED,anchor="center")
        self.dash_button(right-(66 if small else 78),y-12,right,y+12 if small else y+20,t("back"),"recipe_back",size=11 if small else 12)
        title_y=y+31 if small else y+38
        icon=24 if small else 48;ix=left
        self.surface(ix,title_y-icon/2,ix+icon,title_y+icon/2,self.SELECTED,radius=7)
        self.image_icon("item",item,ix+icon/2,title_y,icon-4)
        tx=ix+icon+8;star=right-14 if small else right-99
        actions_width=34 if gather else 78
        if not small:actions_width+=80
        self.dash_text(tx,title_y,title,14 if small else 26 if gather else 24,self.TEXT,True,width=max(28,right-tx-actions_width))
        self.farm_name_boxes.append((title,tx,title_y-13,right-actions_width,title_y+13))
        self.dash_text(tx,title_y+(16 if small else 23),t("recipe_level",n=r.level)+" · "+world,10 if small else 12,self.MUTED,width=span-icon-actions_width-9)
        self.farm_boxes.append(("world",None,tx,title_y+(7 if small else 14),right-actions_width,title_y+(24 if small else 31)))
        self.dash_text(star,title_y,"★" if r.id in self.recipe_favorites else "☆",19 if not small else 16,self.GOLD,False,"center")
        self.farm_boxes.append(("recipe_favorite",r.id,star-12,title_y-13,star+12,title_y+13))
        if not gather:
            qx=star-46
            if r.hq:self.dash_button(qx,title_y-12,qx+32,title_y+12,quality,"recipe_quality",active=quality=="HQ",size=11)
            else:self.dash_text(qx+16,title_y,quality,11,self.MUTED,True,"center")
        if not small:self.dash_button(right-78,title_y-16,right,title_y+16,self.tool_t("home"),"farm_home",active=True)
        y=title_y+(31 if small else 42)
        untradeable=item in catalog.untradeable
        prices={};quotes={};labels={}
        def get(ident,q):
            key=ident,q
            if key not in prices:
                quote=None if ident in catalog.untradeable else self.market.request(self.farm_world,ident,q)
                quotes[key]=quote;prices[key]=quote.mean if quote else None
                labels[key]=self.farm_num(prices[key])+" Gils/u" if prices[key] is not None else t("market_untradeable") if ident in catalog.untradeable else self.market_label(self.farm_world,ident,q)
            return labels[key]
        unit=get(item,quality);quote=quotes[item,quality]
        demand=None if untradeable else self.market.demand(self.farm_world,item)
        na=t("unavailable")
        fmt=lambda v:self.farm_num(v)+" Gils" if v is not None else na
        if gather:
            cards=[(t("detail_unit"),unit,self.GOLD if prices[item,quality] is not None else self.MUTED),
                   (t("detail_units_short") if small else t("detail_activity"),(f"{self.farm_num(demand.units24)} / {self.farm_num(demand.sales24)}" if small else t("detail_activity_value",units=self.farm_num(demand.units24),sales=self.farm_num(demand.sales24))) if demand else na,self.GOLD if demand else self.MUTED),
                   (t("detail_strong"),(f"{demand.strong_days} / 14" if small else t("detail_strong_value",n=demand.strong_days)) if demand else na,self.SUCCESS if demand and demand.high else self.GOLD if demand else self.MUTED)]
            if not small:cards.append((t("detail_median"),t("detail_median_value",n=self.farm_num(demand.median_units)) if demand else na,self.GOLD if demand else self.MUTED))
        else:
            ah=25 if small else 34;bw=(span-6)/2 if small else 140
            self.dash_button(left,y,left+bw,y+ah,t("tool_planner"),"tool_open_recipe","planner",size=11 if small else 12)
            cx=left+bw+6;cw=span-bw-6 if small else 150
            self.dash_button(cx,y,cx+cw,y+ah,t("tool_craftcoach"),"tool_open_recipe","craftcoach",size=11 if small else 12)
            y+=ah+9
            for ident,qty in r.ingredients:get(ident,"NQ")
            cost,revenue,margin=recipe_value(r,prices,quality)
            cards=[(t("recipe_revenue"),fmt(revenue),self.GOLD if revenue is not None else self.MUTED),
                   (t("detail_cost_short") if small else t("recipe_cost"),fmt(cost),self.GOLD if cost is not None else self.MUTED),
                   (t("recipe_margin"),fmt(margin),self.MUTED if margin is None else self.SUCCESS if margin>=0 else self.DANGER)]
        gap=5 if small else 10;cw=(span-(len(cards)-1)*gap)/len(cards);ch=43 if small else 104 if gather else 76
        for i,(label,value,color) in enumerate(cards):self.dash_detail_card(left+i*(cw+gap),y,cw,ch,label,value,color,small)
        y+=ch+7
        if not gather:
            if not small:
                self.dash_text(left,y+6,t("recipe_note"),10,self.MUTED,width=span);y+=17
                info=self.demand_label(demand,item) if not untradeable else t("market_untradeable")
                if demand and demand.high:info=t("recipe_demand_high")+" · "+info
                self.dash_text(left,y+6,info,11,self.SUCCESS if demand and demand.high else self.MUTED,width=span)
                self.farm_name_boxes.append((info+" | "+t("recipe_demand_rule"),left,y-3,right,y+15));y+=21
            else:
                info=quality+" · "+unit
                if demand and demand.high:info+=" · "+t("recipe_demand_high")
                self.dash_text(left,y+7,info,10,self.SUCCESS if demand and demand.high else self.MUTED,width=span)
                self.farm_name_boxes.append((info+" | "+self.demand_label(demand,item)+" | "+t("recipe_note"),left,y-2,right,y+15));y+=18
        visible=getattr(self,"farm_chart_visible",True)
        samples=getattr(quote,"sales",()) if quote else ()
        if gather:
            chart_h=(132 if small else 360 if wide else 285) if visible else 34
            chart_h=min(chart_h,max(65,h-y-102)) if not small and visible else chart_h
        else:
            if visible:
                chart_h=(105 if samples else 48) if small else (166 if wide else 108) if samples else (152 if wide else 84)
                # Retain at least one full ingredient row at the smallest desktop size.
                chart_h=min(chart_h,max(58,h-y-100)) if not small else chart_h
            else:chart_h=27 if small else 34
        self.dash_detail_chart(item,quality,quote,untradeable,y,chart_h,small)
        y+=chart_h+10
        if gather:
            info=self.demand_label(demand,item) if not untradeable else t("market_untradeable")
            rule=t("recipe_demand_rule")
            box_h=64 if small else 68
            self.surface(left,y,right,y+box_h,"#20242a",radius=8)
            self.dash_text(left+10,y+13,t("detail_demand_rule"),12,self.SUCCESS if demand and demand.high else self.GOLD,True,width=span-20)
            c=self.canvas;c.create_text(left+10,y+29,text=rule,width=span-20,anchor="nw",fill=self.MUTED,font=self.dash_font(10 if small else 11))
            self.farm_name_boxes.append((info+" | "+rule,left,y,right,y+box_h))
            if small and demand:self.dash_text(left,y+box_h+12,t("detail_median")+" : "+t("detail_median_value",n=self.farm_num(demand.median_units)),11,self.MUTED,width=span)
            if demand and (demand.partial or demand.stale):self.dash_text(left,y+box_h+(25 if small else 12),t("recipe_demand_partial"),10,self.MUTED,width=span)
            return
        self.dash_text(left,y+9,t("recipe_materials")+f" · {len(r.ingredients)}",13 if small else 16,self.TEXT,True,width=span-100)
        self.dash_text(right-9,y+9,t("detail_qty")+"  /  Gils/u",10 if small else 12,self.MUTED,anchor="e",width=100);y+=22
        rh=25 if small else 42 if wide else 30;step=rh+4;bottom=h-30
        cap=max(0,int((bottom-y)//step));self.farm_scroll=min(self.farm_scroll,max(0,len(r.ingredients)-max(1,cap)))
        for i,(ident,qty) in enumerate(r.ingredients[self.farm_scroll:self.farm_scroll+cap]):
            yy=y+i*step
            self.surface(left,yy,right,yy+rh,"#191c20",radius=5)
            iz=18 if small else 22;ix=left+8
            self.image_icon("item",ident,ix+iz/2,yy+rh/2,iz)
            label=catalog.name(ident,lang);price=get(ident,"NQ")
            price_w=82 if small else 130;quantity_x=right-price_w-36
            self.dash_text(ix+iz+7,yy+rh/2,label,11 if small else 13,self.TEXT,True,width=max(25,quantity_x-ix-iz-17))
            self.dash_text(quantity_x,yy+rh/2,f"×{qty}",10 if small else 12,self.MUTED,anchor="center")
            self.dash_text(right-10,yy+rh/2,price,10 if small else 12,self.GOLD,anchor="e",width=price_w)
            self.farm_name_boxes.append((label+" · "+f"×{qty}"+" · "+price,left,yy,right,yy+rh))
            self.farm_boxes.append(("ingredient_chart",(ident,"NQ",label),left,yy,right,yy+rh))
        self.draw_scrollbar("farm_scroll",w-8,y,h-29,len(r.ingredients),cap)

    def draw_recipes(self,button):
        c=self.canvas;w=self.W;h=self.H-self.footer_extra();catalog=self.resource_catalog if self.recipe_category=="gather" else self.recipe_catalog;lang=game_lang(self.language)
        button(w*.58,70,w-12,self.t("back"),"recipe_back")
        if not catalog or not catalog.recipes:
            self.text(12,107,self.fit(self.t("recipe_unavailable"),w-24,9),self.MUTED,9);return
        if self.recipe_job is None:
            width=(w-32)/2
            # Navigation tabs: shared baseline and active gold underline, not
            # the bordered action-button style used by the world/job controls.
            c.create_line(12,118,w-12,118,fill=self.LINE)
            if self.farm_recipe_purpose:
                title=self.tool_t(self.farm_recipe_purpose)+" | "+self.tool_t("choose_recipe")
                self.text(12,107,self.fit(title,w-24,10,True),self.WARM,10,True)
            else:
                for target,token,x1,x2 in (("craft","recipe_catalog",12,w/2),("gather","recipe_resources",w/2,w-12)):
                    active=self.recipe_category==target
                    if active:
                        self.surface(x1+2,95,x2-2,118,self.SELECTED,radius=5)
                        c.create_line(x1+4,118,x2-4,118,fill=self.GOLD,width=2)
                    self.text((x1+x2)/2,106,self.fit(self.t(token).upper(),x2-x1-10,10,active),self.WARM if active else self.MUTED,10,active,"center")
                    self.farm_boxes.append(("recipe_category",target,x1,94,x2,118))
            for i,job in enumerate(range(16,19) if self.recipe_category=="gather" else range(8,16)):
                x=12+i%2*(width+8);y=125+i//2*24
                label=GATHER.JOB_CODES[job]+" | "+self.t("recipe_job_"+str(job))
                button(x,y,x+width,label,"recipe_job",job)
            return
        job_label=self.t("recipe_job_"+str(self.recipe_job))
        if self.recipe_id is None:
            self.draw_catalogue_list(False);return
        self.draw_catalogue_detail(False)

    def draw_farm(self,compact):
        c=self.canvas;w=self.W;h=self.H-self.footer_extra();self.farm_boxes=[];self.farm_name_boxes=[]
        def button(x1,y,x2,label,action,value=None):
            extra=(6 if action=="farm_nav" else 12 if action=="tool_open_recipe" else 4 if y>=200 else 0) if self.desktop_type_boost() else 0
            bh=22+extra;cy=y+bh/2
            if action in ("recipe_back","tool_back","back"):
                self.draw_back_button(x1,y,x2,y+bh);self.farm_boxes.append((action,value,x1,y,x2,y+bh));return
            selected=(action=="recipe_high_only" and self.recipe_high_only) or (action=="recipe_favorites_only" and self.recipe_favorites_only)
            prominent=action in ("recipes","farm_nav","farm_home") or selected
            self.surface(x1,y,x2,y+bh,self.SELECTED if prominent else self.CARD,outline=self.LINE if action=="world" else "",radius=5)
            if action=="recipe_job" and value in GATHER.JOB_CODES and x2-x1>90:
                self.job_badge(GATHER.JOB_CODES[value],x1+4,y+2,self.GOLD,18)
                caption=label.split(" | ",1)[-1]
                self.text(x1+28,cy,self.fit(caption,x2-x1-35,8,True),self.TEXT,8,True)
            else:self.text((x1+x2)/2,cy,self.fit(label,x2-x1-8,9 if self.desktop_type_boost() else 8,True),self.WARM if prominent else self.TEXT,9 if self.desktop_type_boost() else 8,True,"center")
            self.farm_boxes.append((action,value,x1,y,x2,y+bh))
        wid=self.market.worlds.get(self.farm_world)
        dc=next((n for n,ids in self.market.centers.items() if wid is not None and wid in ids),"")
        world=self.farm_world+(" · "+dc if dc else "") if self.farm_world else self.t("farm_pick_world")
        nested=self.farm_compare or self.recipe_open
        button(12,70,w*.40 if nested else w*.55,self.t("farm_world")+" : "+world,"world")
        if nested:button(w*.42,70,w*.56,self.tool_t("home"),"farm_home")
        if self.recipe_open:
            if getattr(self,"farm_tool",None):self.draw_farm_tool(button,compact);return
            self.draw_recipes(button);return
        if self.farm_compare:
            button(w*.58,70,w-12,self.t("back"),"back")
            item,quality,old_name=self.farm_compare
            name=("COL ? " if quality=="COL" else quality+" " if quality!="NQ" else "")+self.farm_item_label(item,re.sub(r"^(?:HQ|NQ|COL\s*\?)\s+","",old_name))
            visible=self.fit(name,w-24,10,True)
            self.text(12,105,visible,self.WARM,10,True)
            if visible!=name:self.farm_name_boxes.append((name,12,94,w-12,115))
            chart=getattr(self,"farm_chart_visible",True)
            if quality in ("NQ","HQ"):button(w-150,119,w-104,quality,"chart_quality")
            button(w-100,119,w-12,self.t("sales_details" if chart else "sales_chart") if h<355 else self.t("sales_chart")+(" −" if chart else " +"),"chart_toggle")
            self.text(12,130,self.fit(self.t("farm_compare_note"),w-166,8),self.MUTED,8)
            base=self.market.request(self.farm_world,item,quality)
            chart_world=getattr(self,"farm_chart_world",None) or self.farm_world
            top=148
            if chart:
                chart_bottom=min(280,h-34) if h<355 else min(280,h-84)
                self.draw_sales_chart(item,quality,144,chart_bottom,world=chart_world,quote=base if chart_world==self.farm_world else None)
                if h<355:return
                top=chart_bottom+10
            self.market.catalog()
            worlds=self.market.other_worlds(self.farm_world)
            quotes=[(n,self.market.request(n,item,quality)) for n in worlds]
            quotes.sort(key=lambda t:(t[1].ask if t[1] and t[1].ask is not None else float("inf"),t[0]))
            widths=(.32,.23,.23,.22);labels=(self.t("farm_world"),self.t("farm_buy"),self.t("farm_sell"),self.t("farm_margin"))
            self.surface(12,top,w-12,top+21,self.CARD,radius=5)
            x=12;columns=[]
            for j,(frac,label) in enumerate(zip(widths,labels)):
                cw=(w-24)*frac;columns.append((x,cw));self.text(x+4 if j==0 else x+cw-5,top+10,self.fit(label,cw-8,8,True),self.MUTED,8,True,"w" if j==0 else "e");x+=cw
            row_top=top+24;step=self.row_step(27)
            cap=max(0,(h-31-row_top)//step);self.farm_scroll=min(self.farm_scroll,max(0,len(quotes)-max(1,cap)))
            for i,(n,q) in enumerate(quotes[self.farm_scroll:self.farm_scroll+cap]):
                y=row_top+i*step;self.rank_background(12,y,w-12,y+step-2,self.ROW,n==self.farm_world)
                fmt=lambda val:self.farm_num(val) if val is not None else "-"
                diff=base.mean-q.ask if base and base.mean is not None and q and q.ask is not None else None
                vals=(("● " if n==chart_world else "")+n,fmt(q.ask) if q else self.market_label(n,item,quality),(fmt(q.mean)+" ("+str(q.sample)+")") if q and q.mean is not None else "-",fmt(diff))
                for j,((x,cw),v) in enumerate(zip(columns,vals)):
                    self.text(x+4 if j==0 else x+cw-5,y+step/2,self.fit(v,cw-8,8,j==0),self.WARM if n==self.farm_world or (j==0 and n==chart_world) else self.SUCCESS if j==3 and diff is not None and diff>0 else self.TEXT,8,j==0,"w" if j==0 else "e")
                self.farm_boxes.append(("chart_world",n,12,y,w-12,y+step-2))
            if not worlds:self.text(12,row_top+8,self.t("farm_pick_world"),self.MUTED,9)
            self.draw_scrollbar("farm_scroll",w-9,row_top,h-31,len(quotes),cap)
            return
        button(w*.58,70,w-12,self.t("farm_confirm_reset") if time.monotonic()<self.farm_reset_until else self.t("farm_reset"),"reset")
        columns=4 if w>=520 else 2
        cell=(w-24-(columns-1)*6)/columns
        for i,(destination,label) in enumerate((("catalog",self.t("recipe_library")),("opportunities",self.tool_t("opportunities")),("planner",self.tool_t("planner")),("craftcoach",self.tool_t("craftcoach")))):
            x=12+(i%columns)*(cell+6);y=97+(i//columns)*31
            button(x,y,x+cell,label,"farm_nav",destination)
        offset=self.farm_home_offset()
        if self.waiting_token:
            self.draw_wait(top=96+offset);return
        job=JOBS.get(self.farm_job,"?") if self.farm_job in GATHER.JOB_CODES else "-"
        if job!="-" and not self.reader.job_confirmed:job+="?"
        rows=self.farm.resource_rows()
        priced=[]
        for row in rows:
            quote=self.market.request(self.farm_world,row.item,row.quality)
            priced.append((row,quote))
        total=sum(row.quantity*q.mean for row,q in priced if q and q.mean is not None)
        unpriced=sum(1 for row,q in priced if not q or q.mean is None)
        label_x=52 if self.farm_avatar_visible() else 12
        self.surface(12,97+offset,w-12,143+offset,self.PANEL,radius=7)
        suffix=f" (+{unpriced} ?)" if unpriced else ""
        unit_label=self.farm_num(sum(row.quantity for row in rows))+" "+self.t("farm_units")
        split=label_x+(w-label_x-20)*.42
        self.text(label_x,107+offset,self.fit(self.t("farm_job",job=job),split-label_x-6,8,True),self.MUTED,8,True)
        self.text(label_x,125+offset,self.fit(unit_label,split-label_x-6,10,True),self.TEXT,10,True)
        self.text(split+4,107+offset,self.fit(self.t("farm_value"),w-split-20,8,True),self.MUTED,8,True)
        amount=self.farm_num(total)+" Gils"+suffix
        amount_size=12
        while amount_size>7 and self.font(amount_size,True).measure(amount)>w-split-20:amount_size-=1
        self.text(split+4,125+offset,self.fit(amount,w-split-20,amount_size,True),self.GOLD,amount_size,True)
        self.farm_name_boxes.append((amount,split+4,97+offset,w-12,143+offset))
        when=dt.datetime.fromtimestamp(self.farm.last_write).strftime("%H:%M:%S") if self.farm.last_write else "-"
        if self.farm.last_direct:
            direct=dt.datetime.fromtimestamp(self.farm.last_direct/1000).strftime("%H:%M:%S")
            label=self.t("farm_direct",when=direct)
        else:label=self.t("farm_native_deferred")
        dense=h<320
        if not dense:self.text(12,151+offset,self.fit(label,w-24,8),self.MUTED,8)
        self.draw_farm_avatar(time.time())
        row_top=(167 if dense else 184)+offset
        cols=(.46,.16,.10,.13,.15) if w<500 else (.43,.19,.11,.12,.15);names=(self.t("farm_resource"),self.t("farm_trade"),self.t("farm_qty"),"Gils/u",self.t("farm_total"))
        self.surface(12,row_top-23,w-12,row_top-1,self.CARD,radius=5)
        columns=[];x=12
        for frac,label in zip(cols,names):
            cw=(w-24)*frac;columns.append((x,cw));self.text(x+3,row_top-11,self.fit(label,cw-6,8,True),self.MUTED,8,True);x+=cw
        priced.sort(key=lambda a:(-((a[1].mean or 0)*a[0].quantity if a[1] else 0),a[0].name,a[0].job))
        from tkinter import font
        job_font=self.font(8)
        def wrap_jobs(item):
            codes=GATHER.possible_jobs(item)
            if not codes:return ["?"]
            lines=[];line=""
            for code in codes:
                trial=line+"/"+code if line else code
                if line and job_font.measure(trial)>columns[1][1]-6:
                    lines.append(line);line=code
                else:line=trial
            if line:lines.append(line)
            return lines
        def row_height(row):return self.row_step(max(30,7+13*len(wrap_jobs(row.item))))
        # Determine last scroll position by actual rendered row heights.
        limit=max(24,h-row_top-41);used=0;last=0
        for i in range(len(priced)-1,-1,-1):
            rh=row_height(priced[i][0])
            if used and used+rh>limit:break
            used+=rh;last=i
        self.farm_scroll=min(self.farm_scroll,last)
        y=row_top;shown=0
        for row,q in priced[self.farm_scroll:]:
            job_lines=wrap_jobs(row.item);rh=row_height(row)
            if y>row_top and y+rh>h-41:break
            self.surface(12,y,w-12,y+rh-2,self.ROW,radius=4)
            name=self.farm_item_label(row.item,row.name)
            badge="COL ?" if row.quality=="COL" else row.quality if row.quality=="HQ" or any(j<16 for j in GATHER.ITEM_JOBS.get(row.item,())) else ""
            full_name=(badge+" " if badge else "")+name
            unit=f"{q.mean:.1f}" if q and q.mean is not None else self.market_label(self.farm_world,row.item,row.quality)
            val=self.farm_num(row.quantity*q.mean) if q and q.mean is not None else "-"
            vals=(name,"",self.farm_num(row.quantity),unit,val)
            for j,((x,cw),v) in enumerate(zip(columns,vals)):
                if j==1:
                    for k,line in enumerate(job_lines):self.text(x+3,y+rh/2+(k-(len(job_lines)-1)/2)*13,line,self.TEXT,8)
                elif j==0:
                    icon_w=23 if self.image_icon("item",row.item,x+13,y+rh/2,20) else 0
                    badge_w=(33 if badge=="COL ?" else 23) if badge else 0
                    text_left=x+3+icon_w;visible=self.fit(v,max(7,cw-icon_w-badge_w-10),8,True)
                    self.text(text_left,y+rh/2,visible,self.TEXT,8,True)
                    if badge:
                        bx=x+cw-badge_w-3;color="#e8c77d" if row.quality=="HQ" else "#9ee8d9" if row.quality=="COL" else "#a5a9b5"
                        self.surface(bx,y+rh/2-7,bx+badge_w,y+rh/2+7,self.SELECTED if row.quality=="HQ" else self.TRACK,radius=4)
                        self.text(bx+badge_w/2,y+rh/2,badge,color,7,True,"center")
                    if visible!=v:self.farm_name_boxes.append((full_name,x,y,x+cw,y+rh-2))
                else:self.text(x+cw-4,y+rh/2,self.fit(v,cw-6,8,False),"#e8c77d" if j==4 else self.TEXT,8,j==4,"e")
            self.farm_boxes.append(("compare",(row.item,row.quality,full_name),12,y,w-12,y+rh-2))
            y+=rh;shown+=1
        self.draw_scrollbar("farm_scroll",w-9,row_top,h-41,len(priced),shown,maximum=last)
        if not priced:
            self.text(12,row_top+12,self.fit(self.t("farm_wait"),w-24,9),self.MUTED,9)
            started=dt.datetime.fromtimestamp(self.farm.cutoff).strftime("%H:%M")
            self.text(12,row_top+29,self.fit(self.t("farm_since",when=started),w-24,8),self.MUTED,8)
        self.text(12,h-35,self.fit(self.t("farm_click"),w-24,8),self.MUTED,8)
    def combat_initialization_needed(self):
        if self.mode>=6 or self.reader.status!="live":return False
        # The warning is informational, never a gate on combat effects.
        r=self.reader
        if not (r.identity_confirmed and r.job_confirmed and r.avatar.name and r.model.zone is not None):return True
        ss=r.current
        if ss and ss.hostile:
            for actor in ss.party:
                name=ss.names.get(actor,"")
                if not name or name==actor or name=="Vous (nom en attente)" or not ss.jobs.get(actor):return True
        return False

    def waiting_reason(self):
        if self.settings_open or self.history_open or self.mode==7:return None
        # The existing Farm ledger and public price lookup remain usable even
        # if the game feed has not connected yet.
        if self.mode==6 and (self.recipe_open or self.farm_compare or self.farm.rows):return None
        status=self.reader.status
        if status!="live":
            if status=="version":return "direct_version"
            if status=="collector_failed":return "collector_failed"
            return "wait_deucalion"
        if self.mode==6:
            if self.farm_compare or self.farm.rows:return None
            if self.farm_job in range(8,16):return "wait_craft"
            if self.farm_job in (16,17,18):return "wait_harvest"
            return "wait_farm"
        session=(getattr(self.reader,"latest_victory",None) or self.reader.selected) if self.mode==5 else self.reader.selected
        reason={1:"wait_damage",2:"wait_tank",3:"wait_heal",4:"wait_companion"}.get(self.mode,"wait_battle")
        if not session or not session.hostile:return reason
        if self.mode==4 and not session.pet_events:return reason
        if self.mode in (1,2,3) and not all_players(session.ranked()):return reason
        return None

    def display_size(self):
        return self.W,self.H

    def draw_wait_panel(self,left,top,right,bottom,token,small=False,warning=False):
        """Center one animated empty state inside the actual content region."""
        width=min(right-left,390);height=94 if small else 132
        height=min(height,max(90,bottom-top-8))
        center=(left+right)/2;left=center-width/2;right=center+width/2
        cy=(top+bottom)/2;base=cy-height/2
        self.surface(left,base,right,base+height,"#191c20",outline="#30343a",radius=10)
        self.wait_sprite_origin=None
        if self.show_avatar:
            slot=64 if small else 72;pad=8 if small else 20
            sx=left+pad;sy=cy-36
            self.wait_sprite_origin=(sx+(slot-64)/2,sy)
            draw_waiting_sprite(self.canvas,int(time.monotonic()*5)%4,*self.wait_sprite_origin)
            x=sx+slot+(8 if small else 20);anchor="w";tw=max(36,right-x-pad)
        else:x=center;anchor="center";tw=width-24
        self.canvas.create_text(x,cy-12 if warning else cy,text=self.t(token),width=tw,fill=self.TEXT,anchor=anchor,justify="left" if self.show_avatar else "center",font=self.dash_font(12 if small else 18,True),tags=("waiting_label",))
        if warning:self.canvas.create_text(x,cy+(17 if small else 16),text=self.t("zone_init_wait"),width=tw,fill="#e6c98f",anchor=anchor,justify="left" if self.show_avatar else "center",font=self.dash_font(10 if small else 13),tags=("waiting_label",))
        self.avatar_frame=None

    def draw_wait(self,top=66):
        w=self.W;small=not getattr(self,"shell_content_offset",0)
        physical=getattr(self,"_physical_h",self.H)
        h=min(self.H,physical) if self.mode<6 else self.H
        bottom=max(top+94,h-self.footer_extra()-30)
        duty=getattr(self.reader,"current",None) if hasattr(self,"reader") else None
        if duty is not None and duty.duty_clock is not None and self.reader.status=="live" and self.mode<6:
            self.dash_text(12,top+8,duty_duration_label(duty.duty_clock.snapshot(time.time()),self.language),10,self.GOLD,True,width=w-24);top+=19
        self.draw_wait_panel(12,top,w-12,bottom,self.waiting_token,small,self.combat_initialization_needed())

    def wait_menu(self,e):
        if self.minimized or not self.waiting_token:return
        menu=tk.Menu(self.root,tearoff=False,bg=self.CARD,fg=self.TEXT,activebackground="#35302a",activeforeground="#e8d8ba")
        def history():
            self.history_open=True;self.settings_open=False;self.history_id=None;self.history_actor=None;self.history_timeline=False;self.history_performance=False;self.raid_report_open=False;self.history_mvp_open=False;self.history_offset=0;self.coach_open=False;self.coach_return=False;self.coach_choose=False;self.draw()
        menu.add_command(label=self.t("tab_combat"),command=self.moogle_command(lambda:self.select_tab("combat")))
        menu.add_command(label=self.t("tab_farm"),command=self.moogle_command(lambda:self.select_tab("farm")))
        menu.add_separator()
        menu.add_command(label=self.t("settings"),command=self.moogle_command(self.toggle_settings))
        menu.add_command(label=self.t("history_title"),command=self.moogle_command(history))
        if self.mode==6:
            menu.add_command(label=self.t("farm_pick_world"),command=self.moogle_command(self.choose_farm_world))
        menu.add_separator()
        menu.add_command(label=self.t("previous"),command=self.moogle_command(lambda:self.cycle(-1)))
        menu.add_command(label=self.t("next"),command=self.moogle_command(lambda:self.cycle(1)))
        try:menu.tk_popup(e.x_root,e.y_root)
        finally:menu.grab_release()

    def leveling_job_name(self,job):
        if job in range(8,19):return self.t("recipe_job_"+str(job))
        return JOBS.get(job,str(job))
    def draw_tab_icon(self,target,x,y,size,color):
        draw_navigation_icon(self.canvas,target,x,y,size,color)
    def draw_main_tabs(self):
        c=self.canvas;w=self.W;self.main_tab_boxes=[]
        self.surface(12,38,w-12,65,self.PANEL,radius=7)
        cell=(w-24)/3
        for i,target in enumerate(("combat","farm","leveling")):
            x1=12+i*cell;x2=12+(i+1)*cell
            active=target==("farm" if self.mode==6 else "leveling" if self.mode==7 else "combat")
            if active:
                self.surface(x1+2,39,x2-2,64,self.SELECTED,radius=6)
                c.create_line(x1+12,61,x2-12,61,fill=self.GOLD,width=2,capstyle="round")
            label=self.t("tab_"+target)
            size=9;icon=17 if w<390 else 19 if not self.desktop_type_boost() else 21;gap=4
            available=x2-x1-8-icon-gap
            if self.font(size,True).measure(label)>available and w<390:size=8
            caption=self.fit(label,available,size,True)
            label_width=self.font(size,True).measure(caption)
            start=(x1+x2-icon-gap-label_width)/2
            self.draw_tab_icon(target,start+icon/2,51,icon,self.GOLD if active else self.MUTED)
            self.text(start+icon+gap,51,caption,self.TEXT if active else self.MUTED,size,True)
            self.main_tab_boxes.append((target,x1,39,x2,64))
    def page_context_key(self):
        return (self.mode,self.history_open,self.settings_open,self.detail_key,
                self.history_id,self.history_actor,getattr(self,"history_review",False),self.coach_open,self.coach_choose,getattr(self,"coach_report",None),getattr(self,"history_timeline",False),getattr(self,"timeline_filter",None),getattr(self,"history_performance",False),getattr(self,"performance_metric",None),getattr(self,"performance_notice",False),getattr(self,"raid_report_open",False),getattr(self,"raid_report_anonymized",True),getattr(self,"history_mvp_open",False),getattr(self,"history_mvp_category",None),
                self.farm_compare,self.recipe_open,self.recipe_category,self.recipe_job,
                self.recipe_id,getattr(self,"farm_recipe_purpose",None),getattr(self,"farm_from_leveling",False),getattr(self,"farm_tool",None),getattr(self,"craft_coach_view",None),
                getattr(self,"lv_category",None),self.settings_tab if self.settings_open else None)

    def draw(self):
        if self.minimized:return
        # The overlay has a fixed title and footer, but the body can be taller
        # than the window. Keep the existing row pagination inside this viewport.
        actual=self.H
        context=self.page_context_key()
        if context!=getattr(self,"page_context",None):
            self.page_scroll=0;self.page_context=context
        self.page_max=0
        self._physical_h=actual
        market_view=self.mode==6 and self.farm_compare and not self.recipe_open and not self.history_open and not self.settings_open
        compact_layout=dashboard_variant(self.W,actual)=="compact"
        farm_tools_view=self.mode==6 and not self.settings_open and not self.history_open
        plan_view=farm_tools_view and self.farm_tool=="planner"
        coach_view=farm_tools_view and self.farm_tool=="craftcoach"
        virtual=max(actual,790) if self.history_open and (getattr(self,"history_performance",False) or getattr(self,"raid_report_open",False)) else max(actual,900) if plan_view and compact_layout else max(actual,700) if coach_view and (compact_layout or self.craft_coach_view=="input") else max(actual,780) if self.settings_open and compact_layout else max(actual,1150) if market_view and compact_layout else max(actual,500)
        self.H=virtual
        try:self._draw_layout()
        finally:self.H=actual
        self.page_context=self.page_context_key()
        if virtual!=actual:self.compact_viewport(virtual,actual)
        else:self.page_scroll=0
        self.draw_farm_tooltip()
        self.draw_moogle()

    def compact_viewport(self,virtual,actual):
        c=self.canvas;virtual_footer=29+(8 if virtual>=350 else 4)
        top=36;bottom=actual-virtual_footer
        body=[i for i in c.find_all() if not set(c.gettags(i)).intersection(("fixed_header","fixed_footer"))]
        bounds=c.bbox(*body) if body else None
        # Only scroll the amount occupied by content, not an empty virtual page.
        extent=min(virtual-virtual_footer,max(top,bounds[3])) if bounds else top
        self.page_max=max(0,extent-bottom+2)
        self.page_scroll=min(getattr(self,"page_scroll",0),self.page_max)
        offset=self.page_scroll
        for i in body:c.move(i,0,-offset)
        c.move("fixed_footer",0,actual-virtual)
        c.tag_raise("fixed_header");c.tag_raise("fixed_footer")
        def clip(box):
            *prefix,x1,y1,x2,y2=box
            y1=max(top,y1-offset);y2=min(bottom,y2-offset)
            return (*prefix,x1,y1,x2,y2) if y1<y2 else None
        for attr in ("main_tab_boxes","role_tab_boxes","global_sort_boxes","row_boxes",
                     "farm_boxes","farm_name_boxes","history_boxes","rank_regions","breadcrumb_boxes","settings_boxes"):
            if hasattr(self,attr):setattr(self,attr,[b for box in getattr(self,attr) if (b:=clip(box))])
        if self.detail_back:self.detail_back=clip(self.detail_back)
        if getattr(self,"settings_open",False) and hasattr(self,"opacity_track"):
            x1,ty,x2=self.opacity_track;self.opacity_track=(x1,ty-offset,x2)
        self.sale_points=[(x,y-offset,stamp,price,qty) for x,y,stamp,price,qty in self.sale_points if top<=y-offset<bottom]
        self.window_boxes=[(a,x1,y1+(actual-virtual if y1>=virtual-virtual_footer else 0),x2,
                            y2+(actual-virtual if y1>=virtual-virtual_footer else 0)) for a,x1,y1,x2,y2 in self.window_boxes]
        self.credit_boxes=[(a,x1,y1+actual-virtual,x2,y2+actual-virtual) for a,x1,y1,x2,y2 in self.credit_boxes]
        self.scrollbars=[(k,x1,y1-offset,x2,y2-offset,ty-offset,th,m) for k,x1,y1,x2,y2,ty,th,m in self.scrollbars
                         if y2-offset>top and y1-offset<bottom]
        # Entry widgets live above the canvas; move or hide them with their row.
        widgets=[e for e,_ in getattr(self,"tool_fields",{}).values()]
        if getattr(self,"recipe_entry",None):widgets.append(self.recipe_entry)
        for widget in widgets:
            info=widget.place_info()
            if not info:continue
            y=int(info["y"])-offset
            if y>=top and y+int(info["height"])<=bottom:widget.place_configure(y=y)
            else:widget.place_forget()
        c.configure(width=self.W,height=actual)
        if self.preview:self.root.geometry(f"{self.W}x{actual}")
        self.draw_scrollbar("page_scroll",2,top+3,bottom-3,self.page_max+bottom-top,bottom-top,maximum=self.page_max)

    def _draw_layout(self):
        if self.minimized:return
        tools_active=(self.mode==7 or self.mode==6 and getattr(self,"farm_tool",None) or self.dash_is_home() or self.dash_is_catalogue() or self.mode==6 and self.recipe_open and self.farm_recipe_purpose and self.recipe_job is None) and not self.minimized and not self.settings_open and not self.history_open
        self.dashboard_active=False;self.shell_content_offset=0;self.shell_view_width=self.W;self.shell_nav_boxes=[];self.shell_nav_labels=[]
        if not tools_active and hasattr(self,"tool_fields"):self.hide_tool_fields()
        if not (self.mode==6 and self.recipe_open and not getattr(self,"farm_tool",None) and self.recipe_job is not None and self.recipe_id is None and not self.minimized and not self.settings_open and not self.history_open):self.hide_recipe_search()
        c=self.canvas;c.delete("all");w=self.W;h=self.H
        self.main_tab_boxes=[];self.role_tab_boxes=[];self.global_sort_boxes=[];self.scrollbars=[];self.rank_regions=[];self.window_boxes=[]
        self.row_boxes=[];self.detail_back=None;self.credit_boxes=[];self.farm_boxes=[];self.farm_name_boxes=[];self.sale_points=[];self.breadcrumb_boxes=[]
        self.wait_sprite_origin=None
        self.waiting_token=self.waiting_reason()
        c.configure(width=w,height=self._physical_h,bg=self.BG)
        if self.preview:self.root.geometry(f"{w}x{self._physical_h}")
        if self.dash_is_home():
            self.draw_professions_dashboard();return
        if self.mode==6 and self.farm_compare and not self.recipe_open and not self.history_open and not self.settings_open:
            self.draw_market_dashboard();return
        variant=dashboard_variant(w,self._physical_h)
        if variant!="compact":
            self.draw_shared_shell(variant,lambda:self._draw_content(False,shared=True));return
        compact=w<390 or self._physical_h<470
        head_y=21
        c.create_rectangle(0,0,w,36,fill=self.BG,outline="")
        mode=("TOP","DPS","TANK","HEAL","COMP","MVP","FARM","LEVELING")[self.mode]
        header_x=12
        if self.brand_icon:
            c.create_image(24,head_y,image=self.brand_icon);header_x=42
        button_left=self.draw_window_buttons(w) if self.settings_open or self.history_open else self.dash_window_controls()
        mode_label=self.t("settings" if self.settings_open else "history" if self.history_open else "mode_detail" if self.detail_key is not None else "mode_"+mode)
        from tkinter import font
        title="Luciole"
        mode_width=self.font(9,True).measure(mode_label)
        title_width=self.font(16 if compact else 18,True,"Georgia").measure(title)
        show_mode=(self.settings_open or self.history_open) and button_left-header_x>=title_width+mode_width+20
        self.dash_text(header_x,head_y,title,18,self.GOLD,True,width=max(25,button_left-header_x-(mode_width+16 if show_mode else 8)))
        if show_mode:self.text(button_left-8,head_y,mode_label,"#e8d8ba",9,True,"e")
        c.addtag_withtag("fixed_header","all")
        self._draw_content(compact,shared=False)

    def _draw_content(self,compact,shared=False):
        c=self.canvas;w=self.W;h=self.H
        mode=("TOP","DPS","TANK","HEAL","COMP","MVP","FARM","LEVELING")[self.mode]
        if self.settings_open:
            self.draw_settings();self.draw_footer(compact)
            return
        if self.history_open:
            if not self.coach_open and self.history_actor is None and hasattr(self,"draw_history_dashboard"):
                self.draw_history_dashboard(compact)
            else:
                self.draw_breadcrumb_section(self.history_trail(),38,lambda:self.draw_history(compact),"history")
            self.draw_footer(compact);return
        if self.dash_is_catalogue():
            self.draw_catalogue_root(compact);return
        if self.mode==6 and self.recipe_open and self.farm_recipe_purpose in ("planner","craftcoach") and self.recipe_job is None and not self.farm_tool and not self.farm_compare and hasattr(self,"draw_tool_recipe_picker"):
            self.draw_tool_recipe_picker(compact);self.draw_footer(compact);return
        if self.mode==6 and self.farm_tool=="planner" and hasattr(self,"draw_planner_dashboard"):
            self.draw_breadcrumb_section(self.farm_trail(),38,lambda:self.draw_planner_dashboard(compact),"farm");self.draw_footer(compact);return
        if self.mode==6 and self.farm_tool=="craftcoach" and hasattr(self,"draw_coach_dashboard"):
            self.draw_breadcrumb_section(self.farm_trail(),38,lambda:self.draw_coach_dashboard(compact),"farm");self.draw_footer(compact);return
        if self.mode==6 and self.recipe_open and self.recipe_job is not None and self.recipe_id is None and not self.farm_tool and not self.farm_compare:
            self.draw_catalogue_list(compact);self.draw_footer(compact);return
        if self.mode==6 and self.recipe_open and self.recipe_id is not None and not self.farm_tool and not self.farm_compare:
            self.draw_catalogue_detail(compact);self.draw_footer(compact);return
        if self.mode==6 and self.farm_tool=="opportunities" and hasattr(self,"draw_opportunities_dashboard"):
            self.draw_opportunities_dashboard(compact);self.draw_footer(compact);return
        if not shared:
            cell=(w-22)/3
            for i,k in enumerate(("combat","farm","leveling")):
                x=8+i*(cell+3);self.dash_button(x,42,x+cell,68,self.t("tab_"+k),k,active=k==("farm" if self.mode==6 else "leveling" if self.mode==7 else "combat"),group="tab",size=11)
        if self.mode==7:
            self.draw_leveling(compact);self.draw_footer(compact);return
        if self.mode==6:
            self.draw_breadcrumb_section(self.farm_trail(),68,lambda:self.draw_farm(compact),"farm");self.draw_footer(compact);return
        self.draw_role_tabs()
        role_bottom=self.combat_tabs_bottom
        if self.waiting_token:
            self.draw_wait(top=role_bottom+8);self.draw_footer(compact);return
        if self.reader.selected is None or self.reader.status!="live":
            token={"live":"init_direct","connecting":"direct_connect","version":"direct_version","collector_start":"collector_start","collector_failed":"collector_failed"}.get(self.reader.status,"direct_unavailable")
            self.dash_text(12,role_bottom+18,self.t(token),13,self.GOLD,True,width=w-24)
            self.draw_footer(compact);return
        if self.detail_session is not None and self.detail_session is not self.reader.selected:
            self.detail_key=None;self.detail_session=None
        s=self.detail_session if self.detail_key is not None else (getattr(self.reader,"latest_victory",None) or self.reader.selected) if mode=="MVP" else self.reader.selected
        if s is not self.rank_session:
            self.rank_session=s;self.rank_scroll.clear();self.mvp_scroll=0
        small=not getattr(self,"shell_content_offset",0);wide=w>=680 and not small
        tiny=small and getattr(self,"_physical_h",h)<350
        head=role_bottom+(6 if tiny else 12);needs_init=self.combat_initialization_needed();has_avatar=self.inline_avatar()
        label_x=(76 if compact else 90) if has_avatar else 24
        self.combat_avatar_offset=head+(1 if tiny else 3)
        head_h=(74 if tiny else 90 if small else 106)+(17 if needs_init else 0)
        self.surface(12,head,w-12,head+head_h,"#191c20",outline="#30343a",radius=9)
        content_top=head+head_h+(6 if tiny else 12)
        if not s:
            self.dash_text(label_x,head+18,self.t("wait"),14,self.TEXT,True,width=w-label_x-24)
        else:
            zone_label=self.zone_label(s.zone_id,s.zone)
            current=self.reader.current
            if mode!="MVP" and current is not None and current is not s and current.zone_id!="unknown" and current.zone_id!=s.zone_id:
                zone_label=self.zone_label(current.zone_id,current.zone)
            local_name=s.names.get(s.local_id,"") if s.local_id else ""
            if not local_name and self.reader.identity_confirmed:local_name=self.reader.avatar.name
            local_name=self.actor_label(local_name) if local_name else self.t("self_pending")
            ranks=s.ranked();players=all_players(ranks)
            info_right=w*.52 if wide else w-23
            self.dash_text(label_x,head+(12 if tiny else 17),local_name,14 if small else 21,self.TEXT,True,width=info_right-label_x-10)
            self.dash_text(label_x,head+(25 if tiny else 34 if small else 41),self.t("combat_location",zone=zone_label),11 if small else 13,self.GOLD,width=info_right-label_x-10)
            state=self.t("live" if s is self.reader.current and s.hostile and not self.reader.finished and time.time()-s.last<=20 else "last")
            self.dash_text(label_x,head+(38 if tiny else 49 if small else 60),self.t("combat",n=len(s.party),time=clock(s.duration()),state=state),10 if small else 12,self.MUTED,width=info_right-label_x-10)
            if duty_text:self.dash_text(label_x,head+(51 if tiny else 66 if small else 77),duty_text,10 if small else 12,self.GOLD,True,width=info_right-label_x-10)
            metrics=((self.t("team_dps"),self.brief_stat(sum(v["dps"] for v in players)),COLORS["DPS"]),(self.t("team_hps"),self.brief_stat(sum(v["hps"] for v in players)),COLORS["HEAL"]),(self.t("team_ko"),str(sum(v["deaths"] for v in players)),self.TEXT))
            mx=info_right+8 if wide else label_x;yy=head+15 if wide else head+(46 if tiny else 61 if small else 74)+duty_extra;hh=76 if wide else 25
            cw=(w-mx-24-8)/3
            for i,(label,value,color) in enumerate(metrics):
                x=mx+i*(cw+4);self.surface(x,yy,x+cw,yy+hh,"#242830",radius=6)
                self.dash_text(x+5,yy+(16 if wide else 7),label,12 if wide else 9,self.MUTED,width=cw-10)
                self.dash_text(x+5,yy+(49 if wide else 19),value,22 if wide and w<900 else 24 if wide else 11,color,True,width=cw-10)
            if needs_init:self.dash_text(label_x,head+head_h-7,self.t("zone_init_hint"),10,self.GOLD,True,width=w-label_x-22)
            if not s.party and not s.pet_events and mode!="COMP":self.text(12,content_top+12,self.fit(self.t("wait"),w-24,9),self.MUTED,9)
            if self.detail_key is not None:
                self.draw_breadcrumb_section(self.combat_trail(s),content_top,lambda:self.draw_detail(s,ranks,content_top,compact),"detail")
                self.draw_footer(compact,True)
                return
            if mode=="MVP":
                self.draw_mvp(s,ranks,content_top,compact)
                self.draw_footer(compact)
                return
            if mode=="TOP":
                self.draw_global(ranks,content_top,compact);self.draw_footer(compact);return
            if mode in ("DPS","TANK","HEAL"):
                ranks=dict(ranks);ranks[mode]=role_ranking(ranks,mode);roles=[mode] if ranks[mode] else []
            else:roles=["COMP"] if ranks["COMP"] else []
            if mode=="COMP" and not ranks["COMP"]:
                self.text(12,content_top+12,self.fit(self.t("no_comp"),w-24,9),self.MUTED,9)
            row_h=self.row_step(50 if h<360 else 56 if compact else 64);header_h=22 if compact else 24+self.row_pad()//2
            avail=max(0,h-content_top-30-self.footer_extra())
            # At large width independently fit DPS and support columns. At
            # narrow width stack them, and adapt number of visible rows to height.
            if w>=740 and mode=="TOP" and "DPS" in roles and len(roles)>1:
                split=(w-32)//2
                groups=[(["DPS"],12,split),([r for r in roles if r!="DPS"],20+split,w-32-split)]
            else:groups=[(roles,12,w-24)]
            for group,x,ww in groups:
                if not group:continue
                self.rank_group(group,ranks,x,content_top,ww,avail,row_h,header_h,compact)
        self.draw_footer(compact)
    def raid_report_model(self,data):
        return build_raid_report(data,self.zone_label(data.get("zone_id"),data.get("zone","")),self.language,getattr(self,"raid_report_anonymized",True),mvp_ranking)
    def export_raid_report(self):
        # Only the explicit Export button opens the save dialog or writes a file.
        if not getattr(self,"raid_report_open",False) or getattr(self,"raid_report_dialog",False):return
        from tkinter import filedialog
        data=self.reader.history.get(self.history_id)
        if not data:return
        report=self.raid_report_model(data)
        try:
            self.raid_report_dialog=True
            path=filedialog.asksaveasfilename(parent=self.root,title=raid_report_label("export",self.language),initialfile="Luciole-raid-report.html",defaultextension=".html",filetypes=[("HTML","*.html")])
            if not path:return
            output=Path(path)
            if output.suffix.lower() not in (".html",".htm"):raise ValueError("Invalid report file type")
            output.write_text(render_raid_report(report),encoding="utf-8")
            self.raid_report_notice="save_ok"
        except (OSError,ValueError,TypeError,tk.TclError):self.raid_report_notice="save_error"
        finally:self.raid_report_dialog=False

    def history_mvp_model(self,data):return history_rankings(data,mvp_ranking,role_ranking,heal_metric)

    def history_metric(self,v,k):
        val=v.get(k)
        if k=="overheal" and val is None and v.get("overheal_sample") is not None:
            return f"{self.t('stat_oh_partial')} {v['overheal_sample']:.1f}% ({v['heal_coverage']:.0f}% {self.t('stat_oh_sample')})"
        if val is None:return self.t("unavailable")
        if k=="type":return self.t("history_"+val)
        if k=="job":return str(val)
        return f"{val:,.1f}" if k in ("dps","hps","ehps","dtps","crit","direct_pct","overheal") else f"{val:,}"
    def coach_advice_text(self,entry):
        kind=entry.get("kind","review")
        fields={k:v for k,v in entry.items() if k!="kind"}
        for k in ("expected","action","previous"):
            if k in fields:fields[k]=self.skill_label(fields[k])
        token="coach_tip_"+kind
        return self.t(token,**fields) if token in I18N else self.t("coach_tip_review")

    def coach_wrap(self,label,width,size=9):
        font=self.font(size,False);lines=[];current=""
        for word in label.split():
            test=(current+" "+word).strip()
            if current and font.measure(test)>width:lines.append(current);current=word
            else:current=test
        if current:lines.append(current)
        return lines or [""]

    def draw_coach_report(self,data,v,button):
        c=self.canvas;w=self.W;h=self.H-self.footer_extra()
        summary=data.get("personal") if data.get("local_id")==v["id"] else None
        rotation=(summary or {}).get("rotation")
        self.text(12,75,self.fit(v["job"]+" · "+self.t("coach_rotation"),w-116,10,True),self.WARM,10,True)
        button("coach_stats",None,w-104,65,w-12,86,self.t("coach_stats_button"))
        if not rotation:
            message=self.t("coach_no_rotation")
            for i,line in enumerate(self.coach_wrap(message,w-30)):self.text(15,102+15*i,line,self.MUTED,9)
            return
        self.text(12,97,self.fit(self.t("coach_level_safe",level=rotation["level"],cap=rotation.get("duty_cap") or "–"),w-24,8),self.MUTED,8)
        cw=(w-32)/3
        checked=rotation["combo_checked"]
        for i,(label,value) in enumerate(((self.t("coach_gcd_count"),str(rotation["gcd"])),(self.t("coach_combo_count"),f"{rotation['combo_ok']}/{checked}" if checked else "–"),("K.O.",str(summary["deaths"])))):
            self.metric_card(12+i*(cw+4),108,cw,34,label,value,self.TEXT)
        cards=[]
        for entry in rotation.get("advice",[]):
            good=entry.get("kind")=="combo_ok";cards.append((self.t("coach_strength" if good else "coach_to_review"),self.coach_advice_text(entry),self.SUCCESS if good else self.GOLD))
        for chain in rotation.get("paths",[]):
            cards.append((self.t("coach_reference")," → ".join(self.skill_label(a) for a in chain),self.WARM))
        reference=rotation.get("reference")
        if reference and "coach_reference_"+reference in I18N:
            cards.append((self.t("coach_job_reference"),self.t("coach_reference_"+reference),self.WARM))
        cards.append(("",self.t("coach_data_note"),self.MUTED))
        wrapped=[(label,self.coach_wrap(value,w-44),color) for label,value,color in cards]
        heights=[self.row_step(16+14*len(lines)+(15 if label else 0)) for label,lines,_ in wrapped]
        top=150;avail=max(36,h-34-top);last=len(cards)-1
        used=0
        for i in range(len(cards)-1,-1,-1):
            if used and used+heights[i]>avail:break
            used+=heights[i];last=i
        self.history_offset=min(self.history_offset,max(0,last));y=top;n=0
        for (label,lines,color),height in zip(wrapped[self.history_offset:],heights[self.history_offset:]):
            if n and y+height>h-31:break
            self.surface(12,y,w-12,min(y+height-4,h-32),self.ROW,radius=5)
            if label:self.text(20,y+10+self.row_pad(),label,color,9,True)
            offset=(25 if label else 9)+self.row_pad()
            for i,line in enumerate(lines):
                if y+offset+i*14<h-34:self.text(20,y+offset+i*14,line,self.TEXT,9)
            y+=height;n+=1
        self.draw_scrollbar("history_offset",w-9,top,h-29,len(cards),n,maximum=last)

    def draw_coach(self,store,button):
        c=self.canvas;w=self.W;h=self.H-self.footer_extra()
        button("back",None,12,40,82,63,self.t("back"))
        self.text(94,51,"Coach",self.WARM,12,True)
        identities=[]
        r=self.reader
        if r.identity_confirmed and r.avatar.local and r.avatar.name:identities.append((r.avatar.local,r.avatar.name))
        if self.coach_identity:identities.append(self.coach_identity)
        total,records=store.coach_records(identities)
        self.text(w-12,51,self.fit(self.t("coach_coverage",n=len(records),total=total),max(16,w-165),8),self.MUTED,8,False,"e")
        candidates=store.coach_candidates()
        if self.coach_choose:
            self.text(12,75,self.fit(self.t("coach_choose"),w-24,9),self.WARM,9,True)
            step=self.row_step(27);top=88;cap=max(1,(h-31-top)//step)
            self.history_offset=min(self.history_offset,max(0,len(candidates)-cap))
            for i,(ident,name,n) in enumerate(candidates[self.history_offset:self.history_offset+cap]):
                y=top+i*step
                button("coach_identity",(ident,name),12,y,w-12,y+step-3,f"{name} ({n})")
            self.draw_scrollbar("history_offset",w-9,top,h-29,len(candidates),cap);return
        if candidates:button("coach_choose",None,12,65,w-12,85,self.t("coach_character")+(" : "+identities[-1][1] if identities else ""))
        jobs=sorted({r["summary"]["job"] for r in records})
        if not jobs:
            self.text(12,101,self.fit(self.t("coach_choose" if candidates else "coach_empty"),w-24,9),self.MUTED,9);return
        if self.coach_job not in jobs:
            current=JOBS.get(self.reader.avatar.job)
            self.coach_job=current if current in jobs else records[0]["summary"]["job"]
        j=jobs.index(self.coach_job)
        button("coach_job",jobs[(j-1)%len(jobs)],12,89,42,109,"<")
        button("coach_job",jobs[(j+1)%len(jobs)],w-42,89,w-12,109,">")
        role_id=next(k for k,v in JOBS.items() if v==self.coach_job)
        self.text(w/2,99,f"{self.coach_job}  ({j+1}/{len(jobs)})",COLORS[role(role_id)],12,True,"center")
        records,stats=coach_job_stats(records,self.coach_job)
        rate=lambda v:f"{v:.1f}" if v is not None else self.t("unavailable")
        latest=next((x for x in records if x["summary"].get("rotation")),None)
        self.text(12,120,self.fit(self.t("coach_sessions",n=stats["fights"],safe=stats["without_ko"]),w-24,9,True),self.WARM,9,True)
        top=139
        if latest:
            rotation=latest["summary"]["rotation"]
            entry=rotation["advice"][0]
            lines=self.coach_wrap(self.coach_advice_text(entry),w-44,8)[:3 if h>=420 else 2]
            height=28+13*len(lines)
            self.surface(12,top,w-12,top+height,self.CARD,radius=6)
            self.text(19,top+10,self.t("coach_latest")+" · "+self.t("coach_to_review" if entry["kind"]!="combo_ok" else "coach_strength"),self.GOLD,9,True)
            for i,line in enumerate(lines):self.text(19,top+25+i*13,line,self.TEXT,8)
            self.history_boxes.append(("coach_battle",(latest["id"],latest["local_id"]),12,top,w-12,top+height))
            top+=height+7
        else:
            self.text(12,top+7,self.fit(self.t("coach_no_rotation"),w-24,8),self.MUTED,8)
            top+=21
        step=self.row_step(39);cap=max(1,(h-31-top)//step)
        self.history_offset=min(self.history_offset,max(0,len(records)-cap))
        for i,r in enumerate(records[self.history_offset:self.history_offset+cap]):
            y=top+i*step;v=r["summary"]
            self.surface(12,y,w-12,y+step-3,self.ROW,radius=5)
            self.text(19,y+10,self.fit(self.zone_label(r["zone_id"],r["zone"]),w-94,9,True),self.TEXT,9,True)
            self.text(w-19,y+10,dt.datetime.fromtimestamp(r["started"]).strftime("%d/%m"),self.MUTED,8,False,"e")
            if v.get("legacy"):
                metric="DPS "+rate(v.get("dps")) if role(role_id)=="DPS" else self.t("hits",n=v.get("single") or 0) if role(role_id)=="TANK" else ("eHPS "+rate(v["ehps"]) if v.get("ehps") is not None else "HPS ~"+rate(v.get("hps")))
                label=self.t("coach_legacy",metric=metric,ko=v["deaths"])
            elif v.get("rotation"):
                rot=v["rotation"];label=f"{rot['gcd']} GCD | "+self.t("coach_combo_count")+f" {rot['combo_ok']}/{rot['combo_checked']} | KO {v['deaths']}"
            else:label=self.t("coach_record",rate=rate(v.get("rate")),gap=rate(v.get("longest")),ko=v["deaths"])
            self.text(19,y+24,self.fit(label,w-40,8),self.WARM,8)
            self.history_boxes.append(("coach_battle",(r["id"],r["local_id"]),12,y,w-12,y+step-3))
        self.draw_scrollbar("history_offset",w-9,top,h-29,len(records),cap)

    def draw_history(self,compact):
        c=self.canvas;w=self.W;h=self.H-self.footer_extra();self.history_boxes=[]
        store=self.reader.history
        store.save(self.reader.current)
        def button(action,value,x1,y1,x2,y2,label):
            if action=="back":self.draw_back_button(x1,y1,x2,y2)
            else:
                self.surface(x1,y1,x2,y2,self.CARD,radius=5)
                self.text((x1+x2)/2,(y1+y2)/2,self.fit(label,x2-x1-5,9,True),"#e8d8ba",9,True,"center")
            self.history_boxes.append((action,value,x1,y1,x2,y2))
        if self.coach_open:
            self.draw_coach(store,button);return
        if self.history_id is None:
            button("back",None,12,40,82,63,self.t("back"))
            self.text(90,51,self.fit(self.t("history_title"),w-190,10,True),self.WARM,10,True)
            button("coach",None,w-86,38,w-12,63,"Coach")
            n=store.count();step=self.row_step(38);cap=max(1,(h-100)//step)
            self.history_offset=min(self.history_offset,max(0,n-cap))
            rows=store.list(self.history_offset,cap)
            if not rows:self.text(12,85,self.fit(self.t("history_empty"),w-24,9),self.MUTED,9)
            for i,row in enumerate(rows):
                ident,started,zone,duration,actors,zone_id=row[:6]
                y=68+i*step;self.surface(12,y,w-12,y+step-3,self.ROW,radius=5)
                label=dt.datetime.fromtimestamp(started).strftime("%d/%m %H:%M:%S")
                self.text(20,y+10+self.row_pad(),self.fit(self.zone_label(zone_id,zone),w-105,10,True),self.TEXT,10,True)
                self.text(w-20,y+10+self.row_pad(),clock(duration),"#73ddae",10,True,"e")
                self.text(20,y+25+self.row_pad(),self.fit(label+"  •  "+self.t("history_count",n=actors),w-40,9),self.MUTED,9)
                self.history_boxes.append(("battle",ident,12,y,w-12,y+step-3))
            self.draw_scrollbar("history_offset",w-9,68,h-39,n,cap)
            note=self.t("history_note") if store.persistent else self.t("history_session")
            self.text(12,h-34,self.fit(note+f"  {n}",w-24,8),self.MUTED,8)
            return
        data=store.get(self.history_id)
        if not data:self.history_id=None;self.history_offset=0;return
        button("back",None,12,40,82,63,self.t("back"))
        self.text(90,51,self.fit(self.zone_label(data.get("zone_id"),data["zone"])+" • "+clock(data["duration"]),w-102,10,True),self.TEXT,10,True)
        rows=data["actors"]
        if self.history_actor is not None:
            v=next((x for x in rows if x["id"]==self.history_actor),None)
            if not v:self.history_actor=None;return
            if self.coach_return and getattr(self,"coach_report",True):self.draw_coach_report(data,v,button);return
            self.text(12,76,self.fit(self.actor_label(v["name"],v.get("npc_id"))+"  "+v["job"]+"  "+self.t("history_"+v["type"]),w-24,11,True),"#e8d8ba",11,True)
            top=94
            if v.get("type")=="player":
                is_review=getattr(self,"history_review",False)
                fr=self.language=="fr"; mid=w/2
                self.history_dash_button("actor_review",False,12,89,mid-3,114,"Statistiques" if fr else "Statistics",10,selected=not is_review)
                self.history_dash_button("actor_review",True,mid+3,89,w-12,114,"Bilan" if fr else "Review",10,selected=is_review)
                top=120
                if is_review:
                    good,review,limits=review_player(v,data,self.language)
                    content=[]
                    for heading,items,color in (("Points forts" if fr else "Strengths",good,self.SUCCESS),("Axes d'amélioration" if fr else "Areas to review",review,self.GOLD),("Limites des données" if fr else "Data limits",limits,self.MUTED)):
                        if not items:continue
                        content.append((heading,color,True))
                        for item in items:
                            content.extend((line,self.TEXT,False) for line in self.coach_wrap(item,w-44))
                    step=self.row_step(22);cap=max(1,(h-34-top)//step)
                    self.history_offset=max(0,min(self.history_offset,max(0,len(content)-cap)))
                    for i,(label,color,bold) in enumerate(content[self.history_offset:self.history_offset+cap]):
                        y=top+i*step;self.surface(12,y,w-12,y+step-2,self.ROW,radius=5)
                        self.text(20,y+step/2,label,color,9,bold)
                    self.draw_scrollbar("history_offset",w-9,top,h-30,len(content),cap)
                    return
            lines=[(self.t("history_"+k),self.history_metric(v,k)) for k in ("dps","hps","ehps","overheal","damage","heal","taken","dtps","single","received_heal","deaths","crit","direct_pct")]
            if v.get("owner"):lines.insert(0,(self.t("history_companion"),self.actor_label(v["owner"])))
            if v["id"]==data.get("local_id"):lines=self.personal_rows(data.get("personal"))+lines
            lines.append((self.t("history_actions"),""))
            lines.extend((self.skill_label(x.get("id"),x["name"]) if x.get("id") is not None else self.skill_label(x["name"]),f"{x['damage']:,} / {x['heal']:,}") for x in sorted(v.get("skills",[]),key=lambda x:-x["damage"]-x["heal"]))
            step=self.row_step(22);cap=max(1,(h-30-top)//step)
            self.history_offset=min(self.history_offset,max(0,len(lines)-cap))
            for i,(label,right) in enumerate(lines[self.history_offset:self.history_offset+cap]):
                y=top+i*step;self.surface(12,y,w-12,y+step-3,"#20242a",radius=6)
                self.text(19,y+10+self.row_pad(),self.fit(label,w-150,9),self.TEXT,9)
                self.text(w-19,y+10+self.row_pad(),self.fit(right,116,9),"#e8d8ba",9,True,"e")
            self.draw_scrollbar("history_offset",w-9,top,h-30,len(lines),cap)
            return
        # Fixed name column; metric pages adapt to available width.
        metrics=["dps","hps","taken","dtps","damage","heal","single","received_heal","deaths","crit","direct_pct","overheal","ehps","type","job"]
        name_w=max(112,min(220,int(w*.39)));cw=90
        visible=max(1,min(len(metrics),(w-24-name_w)//cw));cw=(w-24-name_w)/visible
        self.history_col=min(self.history_col,len(metrics)-visible)
        button("col",-1,w-68,67,w-42,89,"‹")
        button("col",1,w-39,67,w-12,89,"›")
        self.text(12,78,self.fit(self.t("history_note"),w-88,8),self.MUTED,8)
        cols=[("name",12,name_w)]+[(k,12+name_w+i*cw,cw) for i,k in enumerate(metrics[self.history_col:self.history_col+visible])]
        for k,x,width in cols:
            label=self.t("history_actor" if k=="name" else "history_"+k)
            if self.history_sort==k:label+=" ↓" if self.history_desc else " ↑"
            button("sort",k,x,95,x+width-2,119,label)
        key=self.history_sort
        known=[a for a in rows if a.get(key) is not None]
        unknown=[a for a in rows if a.get(key) is None]
        rows=sorted(known,key=lambda a:(str(a[key]).casefold() if key in ("name","type","job") else a[key]),reverse=self.history_desc)+unknown
        step=self.row_step(31 if compact else 36);cap=max(1,(h-150)//step)
        self.history_offset=min(self.history_offset,max(0,len(rows)-cap))
        colors={"player":"#e8d8ba","monster":"#ee727d","companion":"#e8c77d"}
        for i,v in enumerate(rows[self.history_offset:self.history_offset+cap]):
            y=123+i*step;local=v["type"]=="player" and own_player(v["id"],data.get("local_id"))
            self.rank_background(12,y,w-12,y+step-2,self.CARD,local)
            self.text(19,y+9+self.row_pad(),self.fit(self.actor_label(v["name"],v.get("npc_id")),name_w-15,9,True),self.OWN_BORDER if local else colors[v["type"]],9,True)
            sub=self.t("history_"+v["type"])+(f" • {v['job']}" if v["job"] else "")
            self.text(19,y+step-10,self.fit(sub,name_w-15,8),self.MUTED,8)
            for k,x,width in cols[1:]:
                label=self.history_metric(v,k)
                self.text(x+width-6,y+step/2,self.fit(label,width-8,9),self.TEXT,9,True,"e")
            self.history_boxes.append(("actor",v["id"],12,y,w-12,y+step-2))
        self.draw_scrollbar("history_offset",w-9,123,h-39,len(rows),cap)
        self.text(12,h-34,f"{self.history_offset+1 if rows else 0}–{min(len(rows),self.history_offset+cap)}/{len(rows)}",self.MUTED,8)

    def footer_extra(self):
        return 8 if self.H>=350 else 4
    def draw_footer(self,compact,detail=False):
        c=self.canvas;w=self.W;h=self.H;extra=self.footer_extra();top=h-29-extra
        previous=set(c.find_all())
        c.create_rectangle(0,top,w,h,fill=self.BG,outline="")
        footer=self.t("footer",prev=self.key_label(self.bindings["previous"]),next=self.key_label(self.bindings["next"]),toggle=self.key_label(self.bindings["toggle"]),quit="Alt+F4")
        self.rule(top,diamond=False)
        by=top+4;bh=16 if extra==8 else 14
        for action,x1,x2,label in (() if getattr(self,"shell_content_offset",0) else (("history",12,84,self.t("history")),("settings",w-88,w-12,self.t("settings")))):
            self.surface(x1,by,x2,by+bh,self.CARD,radius=4)
            self.text((x1+x2)/2,by+bh/2,self.fit(label,x2-x1-5,7,True),self.WARM,7,True,"center")
            self.window_boxes.append((action,x1,by,x2,by+bh))
        center=self.t("detail_hint") if detail else footer
        market_busy=(self.mode==6 and not self.history_open and not self.settings_open and (self.market.pending or self.market.demand_pending or self.market.screen_pending))
        if market_busy:
            self.draw_loader(94,by+bh/2,4)
            self.text(104,by+bh/2,self.fit(self.t("sales_loading"),max(10,w-202),7),self.MUTED,7)
        else:self.text(w/2,by+bh/2,self.fit(center,max(6,w-184),7),self.MUTED,7,False,"center")
        credit=self.t("credit",name=DEVELOPER_NAME)
        f=self.font(7,True)
        gap=9;right=w-28 if self.edit and not self.maximized else w-12
        if 12+f.measure(credit)+sum(f.measure(label)+gap for label,_ in DEVELOPER_LINKS)>right:credit=DEVELOPER_NAME
        cy=h-8-extra//2
        self.text(12,cy,credit,"#aaa297",7,True)
        x=12+f.measure(credit)+gap;self.credit_boxes=[]
        for label,url in DEVELOPER_LINKS:
            width=f.measure(label)
            self.text(x,cy,label,"#dbc398",7,True)
            self.credit_boxes.append((url,x-2,cy-6,x+width+2,cy+6))
            x+=width+gap
        if self.edit and not self.maximized:
            for i in (0,5,10):
                c.create_line(w-18+i,h-4,w-4,h-18+i,fill=self.GOLD,width=1)
        for i in c.find_all():
            if i not in previous:c.addtag_withtag("fixed_footer",i)
        if self.inline_avatar() and not self.waiting_token and not self.settings_open and not self.history_open and self.mode<6:self.draw_combat_avatar(time.time(),compact)
        self.avatar_frame=None
        if self.preview:self.root.geometry(f"{w}x{getattr(self,'_physical_h',h)}")
    def personal_rows(self,summary):
        if not summary:return []
        na=self.t("unavailable")
        return [(self.t("personal_title"),""),
                (self.t("personal_actions"),f"{summary['rate']:.1f}" if summary["rate"] is not None else na),
                (self.t("personal_gap"),f"{summary['longest']:.1f} s" if summary["longest"] is not None else na),
                (self.t("personal_gaps"),str(summary["gaps"]) if summary["gaps"] is not None else na),
                (self.t("personal_no_ko") if not summary["deaths"] else self.t("personal_ko"),str(summary["deaths"])),
                (self.t("personal_review"),"") if summary["gaps"] else (self.t("personal_note"),""),
                (self.t("personal_limit"),"")]

    def draw_detail(self,s,ranks,top,compact):
        c=self.canvas;w=self.W;h=self.H-self.footer_extra()
        v=next((v for r in ("DPS","TANK","HEAL") for v in ranks[r] if v.get("key")==self.detail_key),None)
        if not v:return
        color=COLORS[v["role"]]
        self.surface(12,top,w-12,top+24,self.CARD,radius=5)
        self.dash_button(12,top,95,top+24,self.t("back"),"back",group="detail",size=11)
        self.text(w-20,top+12,self.fit(v["job"]+"  "+self.actor_label(v["name"]),w-114,10,True),color,10,True,"e")
        self.detail_back=(12,top,95,top+24)
        stats,crit,hits=s.player_details(self.detail_key)
        fmt=lambda kind:f"{100*crit[kind]/hits[kind]:.1f}%" if hits[kind] else "—"
        lines=[]
        if self.mode==5:
            mv=next((x for x in mvp_ranking(ranks,limit=None) if x.get("key")==self.detail_key),None)
            if mv:
                na=self.t("unavailable")
                total=na if mv["mvp_score"] is None else ("~" if mv["mvp_partial"] else "")+f"{mv['mvp_score']:.1f} pts"
                lines.append((self.t("mvp_breakdown"),self.GOLD,True,total))
                for key,weight,points in mv["mvp_parts"]:
                    label=self.t("mvp_component",label=self.t("mvp_part_"+key),weight=round(100*weight))
                    lines.append((label,self.TEXT,False,na if points is None else f"{points:.1f} pts"))
                lines.append(("K.O.",self.MUTED,False,f"{v['deaths']} | ÷ {1+.1*v['deaths']:.1f}"))
                if mv["mvp_partial"]:lines.append((self.t("mvp_missing_note"),self.MUTED,False))
                if "effective" in mv["mvp_missing"]:lines.append((self.t("mvp_heal_bound_note"),self.MUTED,False))
                if v["role"]=="TANK":
                    checked=v.get("guard_checked") or 0
                    lines.append((self.t("mvp_guard_observed"),self.MUTED,False,f"{v.get('guard_observed',0)}/{checked}" if checked else na))
                if v["role"]=="HEAL":
                    lines.append((self.t("mvp_shield_observed"),self.MUTED,False,str(v.get("shield_observed",0))))
        if self.detail_key==s.local_id:
            summary=s.personal_summary()
            for i,(label,right) in enumerate(self.personal_rows(summary)):
                color=COLORS["HEAL"] if i==4 and not summary["deaths"] else self.WARM if i==0 else self.MUTED if not right else self.TEXT
                lines.append((label,color,i==0,right) if right else (label,color,i==0))
        if self.display["detail_dps"]:lines.append((self.t("totals_dps",n=v["damage"],rate=v["dps"]),COLORS["DPS"],True))
        if self.display["detail_heal"]:
            lines.append((self.t("totals_heal",n=v["heal"],rate=v["hps"]),COLORS["HEAL"],True))
            if v.get("overheal") is None:
                lines.append((self.overheal_label(v),self.MUTED,False))
                lines.append((self.t("stat_oh_explain"),self.MUTED,False))
            else:
                lines.append((f"eHPS {v['ehps']:,.1f} | Overheal {v['overheal']:.1f}%",COLORS["HEAL"],True))
            lines.append((self.t("received_heal",n=v["received_heal"]),self.MUTED,False))
        if self.display["detail_crit"]:
            lines.append((self.t("hit_crit")+" : "+fmt("damage")+" / "+fmt("heal"),"#e8c77d",False))
            lines.append((self.t("stat_direct")+" : "+(f"{v['direct_pct']:.1f}%" if v.get("direct_pct") is not None else "-"),"#e8c77d",False))
            lines.append((self.t("crit_hint"),self.MUTED,False))
        if self.display["detail_taken"]:
            lines.append((self.t("taken",n=v["taken"])+f" | {v['dtps']:.0f} DTPS",COLORS["TANK"],False))
            if v["role"]=="TANK":lines.append((self.t("hits",n=v["single"]),COLORS["TANK"],False))
        if self.display["detail_deaths"]:lines.append((self.t("death",n=v["deaths"]),self.TEXT,False))
        if self.display["detail_skills"]:
            lines.append((self.t("skills_head"),"#e8d8ba",True))
            order=sorted(stats.items(),key=lambda item:-item[1]["heal" if v["role"]=="HEAL" else "damage"])
            for name,values in order:
                name=self.skill_label(name)
                lines.append((name,self.TEXT,False,f"{values['damage']:,} / {values['heal']:,}"))
        y=top+28;step=self.row_step(19 if compact else 23)
        capacity=max(1,(h-28-y)//step)
        self.detail_scroll=min(self.detail_scroll,max(0,len(lines)-capacity))
        for line in lines[self.detail_scroll:self.detail_scroll+capacity]:
            label,color,bold=line[:3]
            self.surface(12,y,w-12,y+step-2,self.ROW,radius=4)
            if len(line)==4:
                from tkinter import font
                right=line[3];rw=font.Font(root=self.root,family="Segoe UI",size=9,weight="bold").measure(right)
                self.text(19,y+(step-2)/2,self.fit(label,max(18,w-46-rw),9),color,9)
                self.text(w-19,y+(step-2)/2,right,"#e8d8ba",9,True,"e")
            else:self.text(19,y+(step-2)/2,self.fit(label,w-38,9,bold),color,9,bold)
            y+=step
        self.draw_scrollbar("detail_scroll",w-9,top+28,h-29,len(lines),capacity)
    def draw_mvp(self,s,ranks,top,compact):
        c=self.canvas;w=self.W;h=self.H-self.footer_extra()
        self.text(12,top+9,"MVP · TOP 4",self.GOLD,10,True)
        standings=mvp_ranking(ranks,limit=None)
        entries=standings[:4]
        own=next((v for v in standings if v.get("is_local")),None)
        if own and own not in entries:entries=entries+[own]
        caption=self.t("mvp_partial_label") if any(v["mvp_partial"] for v in entries) else self.t("provisional") if not s.victory else ""
        if caption:self.text(w-12,top+9,self.fit(caption,w-128,8,True),self.MUTED,8,True,"e")
        top+=23
        if own:
            rank=f"#{own['mvp_rank']}/{sum(v['mvp_score'] is not None for v in standings)}" if own["mvp_rank"] else self.t("unavailable")
            score=self.t("unavailable") if own["mvp_score"] is None else ("~" if own["mvp_partial"] else "")+f"{own['mvp_score']:.1f} pts"
            self.text(12,top+6,self.fit(self.t("mvp_my_rank",rank=rank,score=score),w-24,8,True),self.OWN_BORDER,8,True)
            top+=17
        step=self.row_step(64 if compact else 68)
        columns=2 if w>=740 else 1;gap=10
        card_width=(w-24-(columns-1)*gap)/columns
        cap=max(1,(h-top-29)//step)*columns
        self.mvp_scroll=min(self.mvp_scroll,max(0,len(entries)-cap))
        self.draw_scrollbar("mvp_scroll",w-9,top,h-29,len(entries),cap)
        for i,v in enumerate(entries[self.mvp_scroll:self.mvp_scroll+cap]):
            rank=v["mvp_rank"] if v["mvp_rank"] is not None else "–";r=v["role"];y=top+(i//columns)*step;x0=12+(i%columns)*(card_width+gap);x2=x0+card_width;color=COLORS[r]
            self.rank_background(x0,y,x2,y+step-4,self.CARD,v.get("is_local",False))
            c.create_line(x0+2,y+4,x0+2,y+step-8,fill=self.OWN_BORDER if v.get("is_local") else color,width=3,capstyle="round")
            x=x0+10
            if self.display["mvp_art"]:
                self.job_badge(v["job"],x0+9,y+(step-30)/2-2,color,30);x=x0+47
            score=self.t("unavailable") if v["mvp_score"] is None else ("~" if v["mvp_partial"] else "")+f"{v['mvp_score']:.1f} pts"
            self.text(x2-10,y+12+self.row_pad(),score,self.GOLD,10,True,"e")
            self.text(x,y+12+self.row_pad(),self.fit(f"#{rank} · {v['job']} {self.actor_label(v['name'])}",max(16,x2-x-102),9,True),self.OWN_BORDER if v.get("is_local") else self.TEXT,9,True)
            na=self.t("unavailable")
            primary=self.role_primary(r,v,v["mvp_metric"])
            lines=self.role_metric_lines(r,v)
            if r=="TANK":
                share=f"{v['mvp_aggro']:.0%}" if v["mvp_aggro"] is not None else na
                individual=f"{v['mvp_individual']:.0%}" if v["mvp_individual"] is not None else na
                primary=self.t("mvp_aggro_both",group=share,own=individual)
                lines=(self.t("mvp_mitigation",value=na if v.get("mitigation_score") is None else f"{100*v['mitigation_score']:.0f}%"),lines[1])
            elif r=="HEAL":
                primary=self.t("mvp_heal_bounds",low=self.brief_stat(v["mvp_heal_low"]),high=self.brief_stat(v["mvp_heal_high"])) if v["mvp_heal_low"]!=v["mvp_heal_high"] else f"{self.brief_stat(v['mvp_heal_low'])} eHPS"
                lines=(self.t("mvp_shield",value=na if v.get("absorbed_hps") is None else self.brief_stat(v["absorbed_hps"])),lines[1]+f" | KO {v['deaths']}")
            self.text(x,y+(31 if self.desktop_type_boost() else 27)+self.row_pad(),self.fit(primary,x2-x-12,9,True),color,9,True)
            for j,line in enumerate(lines):
                self.text(x,y+(49 if self.desktop_type_boost() else 40)+self.row_pad()+j*(16 if self.desktop_type_boost() else 12),self.fit(line,x2-x-12,8),self.MUTED,8)
            if self.display["show_details"] and s is self.reader.selected:self.row_boxes.append((v["key"],x0,y,x2,y+step))
    def maybe_mvp(self):
        new=getattr(self.reader,"latest_victory",None)
        if new is not None and new is not self.seen_victory:
            self.seen_victory=new
            if self.display["show_mvp"] and self.display["auto_mvp"] and not self.settings_open and not self.history_open and self.enabled and abs(time.time()-new.victory)<30:
                self.detail_key=None;self.detail_session=None;self.mode=5;self.draw()
    def is_game_window(self,hwnd):
        action=getattr(self,"window_return",None)
        return bool(action and action.identity.matches(hwnd))
    def keys(self):
        if self.recipe_editing or getattr(self,"tool_editing",False) or getattr(self,"raid_report_dialog",False):
            self.hotkeys={a:True for a in self.bindings};return True
        fg=self.u.GetForegroundWindow()
        ingame=(self.edit and fg==self.hwnd) or self.is_game_window(fg)
        if not ingame:
            self.capture_prev=None
            self.hotkeys={a:True for a in self.bindings}
            return True
        down=lambda v: bool(self.u.GetAsyncKeyState(v)&0x8000)
        mods=(1 if down(0x11) else 0)|(2 if down(0x10) else 0)|(4 if down(0x12) else 0)
        if self.settings_open:
            # Broader key detection is only active while a user explicitly
            # selects a binding and FFXIV is in the foreground.
            if self.capture:
                pressed={k for k in KEY_NAMES if down(k)}
                if down(0x1B):
                    self.capture=None;self.capture_prev=None;self.settings_notice=self.t("cancelled");self.draw()
                elif self.capture_prev is not None:
                    fresh=pressed-self.capture_prev
                    if fresh:self.assign(self.capture,min(fresh),mods)
                self.capture_prev=pressed
            else:
                k,m=self.bindings["toggle"]
                if down(k) and not self.hotkeys.get("toggle",False) and mods==m:self.toggle_minimize()
            self.hotkeys={a:down(k) for a,(k,m) in self.bindings.items()}
            return True
        for action in DEFAULT_KEYS:
            k,m=self.bindings[action];v=down(k)
            if v and not self.hotkeys.get(action,False) and mods==m:
                if action=="previous":self.cycle(-1)
                elif action=="next":self.cycle(1)
                elif action=="toggle":self.toggle_minimize()
            self.hotkeys[action]=v
        return True
    def position(self):
        # A launcher can inherit a minimized startup state. Restore explicitly
        # on first show, not on subsequent taskbar minimizations.
        if not getattr(self,"startup_pending",False):self.sync_native_minimize()
        else:self.minimized=False
        if self.minimized:return
        fg=self.u.GetForegroundWindow()
        ingame=self.is_game_window(fg)
        if ingame:self.game_hwnd=fg
        if fg==self.hwnd and self.game_hwnd and not self.is_game_window(self.game_hwnd):self.game_hwnd=None
        # Only the verified executable or our own controls with a verified
        # game may be topmost; browser pages can contain the same title.
        self.topmost_requested=bool(ingame or (fg==self.hwnd and self.game_hwnd))
        if not self.enabled:
            if self.visible:self.u.ShowWindow(self.hwnd,0);self.visible=False
            return
        if self.desktop_pos is None:self.desktop_pos=self.offset or (50,50)
        l,t,r,b=self.monitor_area(True)
        if self.maximized:
            nw,nh=max(300,r-l),max(250,b-t)
            if (self.W,self.H)!=(nw,nh):self.W,self.H=nw,nh;self.draw()
            dw,dh=self.display_size();x,y=l,t
        else:
            dw,dh=self.display_size();x,y=self.desktop_pos
            # A drag can cross monitor boundaries freely. Clamp only afterwards
            # to handle removed monitors and keep the window reachable.
            if not self.drag:
                nw,nh=min(dw,max(300,r-l)),min(dh,max(250,b-t))
                if (self.W,self.H)!=(nw,nh):self.W,self.H=nw,nh;self.draw()
                dw,dh=self.display_size()
                x,y=clamp_desktop(x,y,dw,dh,(l,t,r,b));self.desktop_pos=(x,y)
        self.apply_geometry(x,y,dw,dh)
    def apply_geometry(self,x,y,dw,dh):
        geom=(x,y,dw,dh);top=bool(self.topmost_requested)
        if getattr(self,"startup_pending",False):
            self.nofocus()
            # Place the hidden window first, then restore and activate it once.
            # HWND_TOP is sufficient for a normal desktop window; only the
            # FFXIV foreground policy may request permanent topmost.
            z=ctypes.c_void_p(-1 if top else 0)
            self.u.SetWindowPos(self.hwnd,z,x,y,dw,dh,0x0010|0x0020)
            self.u.ShowWindow(self.hwnd,9) # SW_RESTORE, never SW_SHOWNOACTIVATE
            self.u.SetWindowPos(self.hwnd,z,x,y,dw,dh,0x0040|0x0020)
            self.u.SetForegroundWindow(self.hwnd)
            self.startup_pending=False;self.minimized=False
            self.ensure_overlay_keyboard_focus()
            self.last_geom=geom;self.last_topmost=top;self.visible=True
        elif geom!=self.last_geom or top!=self.last_topmost or not self.visible:
            self.nofocus()
            z=ctypes.c_void_p(-1 if top else -2)
            self.u.SetWindowPos(self.hwnd,z,x,y,dw,dh,0x0010|0x0040|0x0020)
            if not self.visible:self.u.ShowWindow(self.hwnd,4)
            self.last_geom=geom;self.last_topmost=top;self.visible=True
    def scroll_sprite(self,tag):
        if tag=="avatar" and getattr(self,"shell_content_offset",0):
            self.canvas.move(tag,self.shell_content_offset,0)
        if getattr(self,"page_max",0):
            self.canvas.move(tag,0,-self.page_scroll)
            self.canvas.tag_raise("fixed_header");self.canvas.tag_raise("fixed_footer")

    def tick_step(self,name,action):
        try:action()
        except Exception as exc:diagnostics.error(name,type(exc),exc.__traceback__)
    def poll_tick(self):
        self.tick_step("reader",self.reader.update)
        self.tick_step("farm_poll",self.farm_poll)
        if self.icons.poll():self.nextdraw=0
        if self.mode<6:self.maybe_mvp()
        if self.waiting_token and self.waiting_reason()!=self.waiting_token:self.nextdraw=0
    def animate_tick(self,now):
        if not self.minimized and self.waiting_token and self.show_avatar and self.wait_sprite_origin is not None:
            frame=("wait",int(now*5)%4)
            if frame!=self.avatar_frame:
                draw_waiting_sprite(self.canvas,frame[1],*self.wait_sprite_origin);self.scroll_sprite("waiting_sprite");self.avatar_frame=frame
        elif not self.minimized and not self.settings_open and not self.history_open and self.mode==6 and not self.recipe_open and self.show_avatar:
            wall=time.time();frame=self.farm_avatar_frame(now,wall)
            if frame!=self.avatar_frame:
                self.draw_farm_avatar(wall,now);self.scroll_sprite("farm_avatar");self.avatar_frame=frame
        if not self.minimized and not self.waiting_token and not self.settings_open and not self.history_open and self.mode<6 and self.inline_avatar():
            wall=time.time();frame=self.combat_avatar_frame(now,wall)
            if frame!=self.avatar_frame:
                self.draw_combat_avatar(wall,getattr(self,"combat_avatar_compact",self.W<390 or self.H<470),now);self.scroll_sprite("avatar");self.avatar_frame=frame
        if not self.minimized:self.animate_loaders(now)
    def tick(self):
        try:
            if getattr(self,"closing",False):return
            if not self.preview:
                self.tick_step("hotkeys",self.keys)
                self.tick_step("return_focus",self.poll_return_focus)
            now=time.monotonic()
            if now>=self.nextread:
                self.nextread=now+.25
                self.tick_step("poll",self.poll_tick)
            if not self.minimized and now>=self.nextdraw and not self.drag and not self.opacity_drag and not self.scroll_drag and not self.role_drag:
                self.nextdraw=now+1.0
                self.tick_step("draw",self.draw)
            self.tick_step("animation",lambda:self.animate_tick(now))
            if not self.preview:self.tick_step("position",self.position)
        except Exception as exc:diagnostics.error("tick",type(exc),exc.__traceback__)
        finally:
            if not getattr(self,"closing",False):
                try:self.root.after(65,self.tick)
                except tk.TclError as exc:diagnostics.error("schedule",type(exc),exc.__traceback__)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--stats",action="store_true");parser.add_argument("--preview",action="store_true")
    parser.add_argument("--smoke",action="store_true")
    parser.add_argument("--standalone",action="store_true")
    a=parser.parse_args()
    if not (a.preview or a.smoke or a.stats):diagnostics.start(LUCIOLE_INSTALLED)
    reader=None
    try:
        reader=Reader(standalone=a.standalone and not (a.preview or a.smoke));reader.update()
        if a.stats:return sample(reader)
        app=Overlay(reader,a.preview,a.smoke)
        app.root.mainloop()
        diagnostics.event("mainloop_ended")
        return 0
    except Exception as exc:
        diagnostics.error("startup_or_mainloop",type(exc),exc.__traceback__)
        raise
    finally:
        if reader is not None:
            try:reader.close()
            except Exception as exc:diagnostics.error("reader_close",type(exc),exc.__traceback__)

if __name__=="__main__":sys.exit(main())
