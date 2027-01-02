"""Responsive native combat-history dashboard; historical values are read as saved."""
# SPDX-License-Identifier: GPL-3.0-only
from __future__ import annotations
from datetime import datetime
import json
from engine.duty_duration import duty_duration_label
from engine.timeline import timeline_rows, time_label
from engine.performance import TANKS, HEALERS, delta
from engine.raid_report import label as report_label, number as report_number

CARD="#20242a"
HEAD="#30343a"
WIDE_METRICS=("job","dps","hps","taken","dtps","damage","heal","single",
              "received_heal","deaths","crit","direct_pct","overheal","ehps","type")
MEDIUM_METRICS=("job","dps","hps","taken","dtps","damage","heal","deaths",
                "single","received_heal","crit","direct_pct","overheal","ehps","type")
SMALL_METRICS=("dps","hps","taken","dtps","damage","heal","deaths","single",
               "received_heal","crit","direct_pct","overheal","ehps","type","job")
_MONTHS={
    "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(),
    "en": "January February March April May June July August September October November December".split(),
    "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split(),
}
_LABELS={
    "list_short":("Combats","Fights","Kämpfe","戦闘"),
    "detail":("Détail du combat","Fight details","Kampfdetails","戦闘詳細"),
    "saved":("Combats enregistrés","Recorded fights","Gespeicherte Kämpfe","記録した戦闘"),
    "all":("Toutes les données","All data","Alle Daten","全データ"),
}
_LABELS.update({
    "timeline":("Chronologie","Timeline","Zeitverlauf","タイムライン"),
    "all_events":("Tout","All","Alle","すべて"),
    "actions":("Actions","Actions","Aktionen","アクション"),
    "gaps":("Intervalles","Intervals","Abstände","間隔"),
    "kos":("K.O.","K.O.","K.O.","戦闘不能"),
    "personal":("Vos actions, K.O. observés","Your actions, observed K.O.s","Eigene Aktionen, beobachtete K.O.","自身のアクションと戦闘不能"),
    "caveat":("Intervalle sans action observée ≥ 5 s.","Interval without an observed action ≥ 5s.","Abstand ohne beobachtete Aktion ≥ 5 s.","観測されたアクション間隔 ≥ 5秒。"),
    "caveat2":("Cela ne prouve pas une inactivité.","This does not prove inactivity.","Kein Nachweis von Untätigkeit.","非活動の証明ではありません。"),
    "unavailable":("Chronologie non enregistrée.","Timeline not recorded.","Zeitverlauf nicht aufgezeichnet.","タイムライン未記録。"),
    "old":("Combat ancien ou limite de conservation atteinte.","Older battle or retention limit reached.","Alter Kampf oder Aufbewahrungslimit erreicht.","過去の戦闘または保存上限。"),
    "empty_events":("Aucun événement observé pour ce filtre.","No observed events for this filter.","Keine beobachteten Ereignisse für diesen Filter.","該当する観測イベントなし。"),
    "truncated":("Chronologie partielle (limite atteinte).","Partial timeline (limit reached).","Teilweiser Zeitverlauf (Limit erreicht).","タイムラインは一部のみ（上限）。"),
    "gap":("Intervalle sans action observée","Interval without observed action","Abstand ohne beobachtete Aktion","アクション未観測間隔"),
    "ko":("K.O. observé","Observed K.O.","Beobachtetes K.O.","戦闘不能を観測"),
    "you":("Vous","You","Du","自分"),
    "from_start":("Depuis le premier effet observé","From first observed effect","Seit erstem beobachteten Effekt","最初の観測効果から"),
})
_LANGS=("fr","en","de","ja")
_PERF={
    "title":("Évolution","Performance trend"),"unavailable":("Comparaison indisponible","Comparison unavailable"),
    "reason":("Instance, personnage ou job non confirmé.","Instance, character or job not confirmed."),
    "reason2":("Combat en cours, trop court ou niveaux/jobs mixtes.","Ongoing/short fight or mixed levels/jobs."),
    "scope":("Instance entière, pas un boss isolé.","Whole duty, not an individual boss."),
    "level":("Niveau observé : {level}","Observed level: {level}"),"unknown":("Niveau non enregistré","Level not recorded"),
    "sync":("Équipement et niveau réel de synchro non vérifiés.","Gear and actual sync level not verified."),
    "sync_manual":("Mode déclaré manuellement (pas détecté)","Mode set manually (not detected)"),
    "sync_auto":("Auto : mode indéterminé","Auto: mode undetermined"),
    "sync_auto_confirmed":("Auto : synchro confirmée par le jeu","Auto: sync confirmed by game"),
    "sync_unknown":("Auto","Auto"),"sync_synced":("Synchronisé","Synced"),"sync_unsynced":("Désynchronisé","Unsynced"),
    "sync_error":("Impossible d’enregistrer le mode.","Could not save mode."),
    "clear":("Victoire observée","Observed victory"),"closed":("Session close, victoire non observée","Closed session, no observed victory"),
    "legacy":("Anciennes sessions : résultat inconnu","Older sessions: outcome unknown"),
    "few":("Un seul combat dans ce contexte.","Only one fight in this context."),
    "recorded":("{n} combats (20 max) jusqu'à celui choisi","{n} fights (20 max) through selected fight"),
    "delta":("Écart au précédent combat enregistré","Change vs previous recorded fight"),
    "no_score":("Contexte de groupe variable : pas un score.","Group context varies: not a score."),
    "selected":("Combat sélectionné","Selected fight"),
    "chart":("Courbe des valeurs observées","Observed values"),
    "none":("Valeur non enregistrée","Value not recorded"),
}



def history_date(timestamp,lang):
    day=datetime.fromtimestamp(timestamp)
    if lang=="ja":return f"{day.month}月{day.day}日"
    month=_MONTHS.get(lang,_MONTHS["en"])[day.month-1]
    return f"{month} {day.day}" if lang=="en" else f"{day.day}. {month}" if lang=="de" else f"{day.day} {month}"


def duration_text(value):
    n=max(0,int(value or 0))
    return f"{n//60:02d}:{n%60:02d}"


def history_columns(width,compact=False):
    """Fixed name column plus pages of all metrics. No hidden final columns."""
    available=max(1,width)
    if not compact and available>=1020:
        order=WIDE_METRICS
        visible=len(order)
        name_w=available*.162
    elif not compact:
        order=MEDIUM_METRICS
        name_w=max(112,min(236,available*.245))
        visible=max(2,min(len(order),int((available-name_w)//60)))
    else:
        order=SMALL_METRICS
        name_w=max(83,available*.52)
        visible=max(1,min(2,int((available-name_w)//45)))
    pages=tuple(order[i:i+visible] for i in range(0,len(order),visible))
    # Keep column geometry identical on a shorter last page.
    return pages,name_w,(available-name_w)/visible


def ordered_history_actors(rows,key,descending):
    known=[row for row in rows if row.get(key) is not None]
    unknown=[row for row in rows if row.get(key) is None]
    return sorted(known,key=lambda a:str(a[key]).casefold() if key in ("name","type","job") else a[key],reverse=descending)+unknown


class HistoryDashboard:
    def history_dash_label(self,key):
        lang=self.language if self.language in _LANGS else "en"
        return _LABELS[key][_LANGS.index(lang)]

    def history_dash_button(self,action,value,x,y,x2,y2,label,size=12,selected=False):
        self.dash_button(x,y,x2,y2,label,action,value,active=selected,group="history",size=size)

    def draw_history_dashboard(self,compact):
        """Draw the list/detail only. Existing coach and individual actor views
        retain their rendering, actions, and breadcrumb navigation.
        """
        self.history_boxes=[]
        store=self.reader.history
        store.save(self.reader.current)
        if self.history_id is None:
            self.draw_history_list_dashboard(store,compact)
            return
        data=store.get(self.history_id)
        if not data:
            self.history_id=None;self.history_offset=0
            self.draw_history_list_dashboard(store,compact)
            return
        if getattr(self,"history_mvp_open",False):self.draw_history_mvp(data,self.history_mvp_model(data),compact)
        elif getattr(self,"raid_report_open",False):self.draw_raid_report(self.raid_report_model(data),compact)
        elif getattr(self,"history_performance",False):self.draw_history_performance(data,store.performance(data),compact)
        elif getattr(self,"history_timeline",False):self.draw_history_timeline(data,store.get_timeline(self.history_id),compact)
        else:self.draw_history_detail_dashboard(data,compact)

    def draw_history_list_dashboard(self,store,compact):
        w=self.W;h=self.H-self.footer_extra()
        small=compact or w<390
        l=8 if small else 12;r=w-l-4
        width=r-l
        top=40 if small else 50
        bh=24 if small else 34;bw=58 if small else 80
        self.history_dash_button("back",None,r-bw,top,r,top+bh,self.t("back"),11)
        # At small sizes, keep the coach action next to the heading.
        title_y=top+35 if small else top+24
        coach_y=top+25 if small else top+40
        self.history_dash_button("coach",None,r-bw,coach_y,r,coach_y+bh,"Coach",11)
        title=self.history_dash_label("list_short") if small else self.t("history_title")
        self.dash_text(l,title_y,title,17 if small else 30,self.TEXT,True,width=width-bw-10)
        label_y=top+61 if small else top+76
        list_y=label_y+12 if small else label_y+20
        row_h=36 if small else 48
        gap=4;step=row_h+gap
        bottom=h-29
        count=store.count()
        cap=max(1,int((bottom-list_y+gap)//step))
        self.history_offset=max(0,min(self.history_offset,max(0,count-cap)))
        rows=store.list(self.history_offset,cap)
        if rows:
            date=history_date(rows[0][1],self.language)
            note=date if small else date+" · "+self.history_dash_label("saved")
            if not store.persistent and not self.preview:note+=" · "+self.t("history_session")
        else:
            note=self.history_dash_label("saved")
        self.dash_text(l,label_y,note,10 if small else 13,self.MUTED,width=width)
        if not rows:
            self.dash_text(l,list_y+row_h/2,self.t("history_empty"),11 if small else 14,self.MUTED,width=width)
        for i,row in enumerate(rows):
            ident,started,zone,duration,actors,zone_id=row[:6]
            duty=row[6] if len(row)>6 else None
            try:meta=json.loads(row[7]) if len(row)>7 and row[7] else None
            except (TypeError,ValueError):meta=None
            duty_label=duty_duration_label(meta,self.language) if duty or meta else ""
            y=list_y+i*step
            if y+row_h>bottom:break
            self.surface(l,y,r,y+row_h,CARD,radius=6)
            label=self.zone_label(zone_id,zone)
            arrow_x=r-(13 if small else 28)
            duration_x=arrow_x-12
            duration=duration_text(duration)
            combat_label=("Combat " if self.language=="fr" else "Combat ")+duration if duty_label else duration
            time_size=10 if small and duty_label else 12 if duty_label else 14 if small else 17
            time_width=max(self.dash_font(time_size,True).measure(combat_label),self.dash_font(9 if small else 11,True).measure(duty_label))
            text_width=max(16,duration_x-time_width-l-14)
            self.dash_text(l+6 if small else l+12,y+(11 if small else 16),label,11 if small else 15,self.TEXT,True,width=text_width)
            stamp=datetime.fromtimestamp(started).strftime("%d/%m %H:%M:%S")
            self.dash_text(l+6 if small else l+12,y+(25 if small else 34),stamp+" · "+self.t("history_count",n=actors),9 if small else 12,self.MUTED,width=text_width)
            self.dash_text(duration_x,y+(10 if small else 15) if duty_label else y+row_h/2,combat_label,time_size,self.SUCCESS,True,"e")
            if duty_label:self.dash_text(duration_x,y+(25 if small else 34),duty_label,9 if small else 11,self.GOLD,True,"e")
            self.dash_text(arrow_x,y+row_h/2,"›",15 if small else 17,self.GOLD,False,"center")
            self.history_boxes.append(("battle",ident,l,y,r,y+row_h))
        self.draw_scrollbar("history_offset",w-6,list_y,bottom,count,cap)

    def draw_history_detail_dashboard(self,data,compact):
        w=self.W;h=self.H-self.footer_extra()
        small=compact or w<390
        l=8 if small else 12;r=w-l-4
        width=r-l
        top=40 if small else 50
        bw=58 if small else 80;bh=24 if small else 34
        self.history_dash_button("back",None,r-bw,top,r,top+bh,self.t("back"),11)
        crumb=self.t("history")
        crumb_size=10 if small else 12
        crumb_w=min(width-bw-10,self.dash_font(crumb_size,True).measure(crumb)+4)
        self.dash_text(l,top+bh/2,crumb,crumb_size,self.GOLD,True,width=crumb_w)
        self.history_boxes.append(("back",None,l,top,l+crumb_w,top+bh))
        detail=self.t("crumb_recipe")
        self.dash_text(l+crumb_w+4,top+bh/2,"/ "+detail,crumb_size,self.MUTED,width=max(12,width-bw-crumb_w-12))
        zone=self.zone_label(data.get("zone_id"),data["zone"])
        duration=duration_text(data["duration"])
        duty=isinstance(data.get("comparison"),dict) and data["comparison"].get("duty")
        duty_label=duty_duration_label(data.get("duty_duration"),self.language) if duty or data.get("duty_duration") else ""
        if duty_label:duration=("Combat " if self.language=="fr" else "Combat ")+duration
        title_y=top+35 if small else top+27
        title=self.history_dash_label("detail") if small else zone
        time_size=14 if small else 23
        time_width=self.dash_font(time_size,True).measure(duration)
        # Shared top navigation has its own controls; detail title/duration
        # stay on the next line, avoiding overlap at the responsive minimum.
        if not small:title_y=top+52
        self.dash_text(r,title_y,duration,time_size,self.SUCCESS,True,"e")
        self.dash_text(l,title_y,title,17 if small else 28,self.TEXT,True,width=width-time_width-10)
        rows=data.get("actors",[])
        note=zone if small else self.t("history_note")+" · "+self.t("history_count",n=len(rows))
        note_y=title_y+22 if small else title_y+39
        if duty_label:
            # Standalone status row: action buttons are vertically centered on
            # the following row, so their top edge must clear the text bbox.
            self.dash_text(r,note_y,duty_label,10 if small else 13,self.GOLD,True,"e",width=width-4)
            note_y+=28 if small else 36
        # Four equally visible detail actions at small widths; wide windows keep
        # the context label alongside them when space permits.
        action_w=84 if small else 132
        action_h=22 if small else 28
        if small or width<620:
            self.dash_text(l,note_y,note,10,self.MUTED,width=width)
            note_y+=24;action_w=(width-12)/4;button_l=l
        else:
            button_l=r-4*action_w-12
            self.dash_text(l,note_y,note,13,self.MUTED,width=max(16,button_l-l-8))
        for i,(action,label) in enumerate((("performance",self.perf_label("title")),("timeline",self.history_dash_label("timeline")),("raid_report",("Rapport" if self.language=="fr" else "Report") if small else report_label("title",self.language)),("history_mvp","MVP"))):
            x=button_l+i*(action_w+4)
            self.history_dash_button(action,None,x,note_y-action_h/2,x+action_w,note_y+action_h/2,label,9 if small else 11)
        pages,name_w,cw=history_columns(width,small)
        self.history_col=max(0,min(self.history_col,len(pages)-1))
        metrics=pages[self.history_col]
        sort_y=note_y+24 if small else note_y+32
        label=self.t("history_actor" if self.history_sort=="name" else "history_"+self.history_sort)
        label+= " ↓" if self.history_desc else " ↑"
        if len(pages)>1:
            label+=" · "+f"{self.history_col+1}/{len(pages)}" if small else " · "+self.history_dash_label("all")+f"  {self.history_col+1}/{len(pages)}"
            bw=25 if small else 28;hh=19 if small else 24
            self.history_dash_button("col",-1,r-bw*2-4,sort_y-hh/2,r-bw-4,sort_y+hh/2,"‹",15)
            self.history_dash_button("col",1,r-bw,sort_y-hh/2,r,sort_y+hh/2,"›",15)
            label_width=width-2*bw-10
        else:label+=" · "+self.history_dash_label("all");label_width=width
        self.dash_text(l,sort_y,label,10 if small else 13,self.GOLD,True,width=label_width)
        table_y=sort_y+(13 if small else 21)
        header_h=25 if small else 34
        self.surface(l,table_y,r,table_y+header_h,HEAD,radius=0)
        cols=[("name",l,name_w)]+[(k,l+name_w+i*cw,cw) for i,k in enumerate(metrics)]
        for k,x,colw in cols:
            label=self.t("history_actor" if k=="name" else "history_"+k)
            if self.history_sort==k:label+=" ↓" if self.history_desc else " ↑"
            size=10 if small or len(metrics)>10 else 12
            # The long headers use two lines rather than disappearing.
            if k in ("taken","received_heal","single") and " " in label and self.dash_font(size,True).measure(label)>colw-8:
                parts=label.split(" ",1)
                self.dash_text(x+4,table_y+header_h/2-5,parts[0],size,self.GOLD,True,width=colw-7)
                self.dash_text(x+4,table_y+header_h/2+6,parts[1],size,self.GOLD,True,width=colw-7)
            else:
                self.dash_text(x+4,table_y+header_h/2,label,size,self.GOLD,True,width=colw-7)
            self.history_boxes.append(("sort",k,x,table_y,x+colw,table_y+header_h))
        rows=ordered_history_actors(rows,self.history_sort,self.history_desc)
        row_y=table_y+header_h+3
        rh=25 if small else 44;step=rh+3
        bottom=h-29
        cap=max(1,int((bottom-row_y+3)//step))
        self.history_offset=max(0,min(self.history_offset,max(0,len(rows)-cap)))
        for i,v in enumerate(rows[self.history_offset:self.history_offset+cap]):
            y=row_y+i*step
            if y+rh>bottom:break
            local=v.get("type")=="player" and bool(data.get("local_id")) and v.get("id")==data.get("local_id")
            self.surface(l,y,r,y+rh,self.OWN_BG if local else CARD,radius=0,
                         outline=self.GOLD if local else "")
            name=self.actor_label(v["name"],v.get("npc_id"))
            color=self.GOLD if local or v.get("type")=="companion" else self.DANGER if v.get("type") in ("monster","npc") else self.TEXT
            nx=l+4 if small else l+8
            # When the job is off-page, preserve its real icon in the name cell.
            if "job" not in metrics and v.get("job"):
                icon=14 if small else 22
                if self.image_icon("job",v["job"],nx+icon/2,y+rh/2,icon):nx+=icon+3
            self.dash_text(nx,y+rh/2,name,10 if small else 13,color,True,width=max(8,l+name_w-nx-4))
            for k,x,colw in cols[1:]:
                label=self.history_metric(v,k)
                if k=="job":
                    job=v.get("job")
                    if not job:label="—"
                    elif self.image_icon("job",job,x+12,y+rh/2,18 if not small else 14):
                        self.dash_text(x+23,y+rh/2,label,10 if small or len(metrics)>10 else 12,self.MUTED,width=max(8,colw-26))
                        continue
                self.dash_text(x+4,y+rh/2,label,10 if small or len(metrics)>10 else 12,self.MUTED,
                               k==self.history_sort,width=colw-7)
            self.history_boxes.append(("actor",v["id"],l,y,r,y+rh))
        self.draw_scrollbar("history_offset",w-6,row_y,bottom,len(rows),cap)

    def draw_history_mvp(self,data,model,compact):
        w=self.W;h=self.H-self.footer_extra();small=compact or w<390
        l=8 if small else 12;r=w-l-4;width=r-l
        fr=self.language=="fr";top=40 if small else 50;bh=24 if small else 34;bw=58 if small else 80
        self.history_dash_button("back",None,r-bw,top,r,top+bh,self.t("back"),11)
        self.dash_text(l,top+bh/2,"Classements MVP" if fr else "MVP rankings",17 if small else 27,self.TEXT,True,width=width-bw-10)
        y=top+bh+14
        self.dash_text(l,y,self.zone_label(data.get("zone_id"),data.get("zone","")),12 if small else 20,self.GOLD,True,width=width);y+=20 if small else 28
        if not model:
            self.dash_text(l,y,"Classement indisponible" if fr else "Ranking unavailable",11,self.MUTED,width=width);return
        scope=model.get("scope");state=model.get("state");version=model.get("version")
        note=("Recalculé • historique" if fr else "Recomputed • history") if scope=="recalculated" else ("Instantané • instance entière" if fr else "Snapshot • whole duty") if scope=="duty" else ("Instantané • combat" if fr else "Snapshot • fight")
        self.dash_text(l,y,note,10,self.MUTED,width=width);y+=16
        status={"clear":("Victoire observée","Observed victory"),"closed":("Session close","Closed session"),"active":("Provisoire","Provisional")}.get(state,("État inconnu","Unknown state"))[0 if fr else 1]
        self.dash_text(l,y,status+f" • v{version}",9,self.MUTED,width=width);y+=20
        category=getattr(self,"history_mvp_category","MVP")
        if category not in ("MVP","TANK","DPS","HEAL"):category="MVP"
        cell=(width-12)/4
        for i,k in enumerate(("MVP","TANK","DPS","HEAL")):
            x=l+i*(cell+4);self.history_dash_button("history_mvp_category",k,x,y,x+cell,y+bh,k,10 if small else 12,selected=k==category)
        y+=bh+12
        metric=model.get("metrics",{}).get(category)
        metric_label={"score":"Score MVP","single":"Coups monocibles" if fr else "Single-target hits","dps":"DPS","hps":"HPS bruts" if fr else "Raw HPS","ehps":"eHPS"}.get(metric,"N/D")
        self.dash_text(l,y,metric_label,10,self.GOLD,True,width=width);y+=14
        self.dash_text(l,y,("~ Partiel • pas une note absolue" if fr else "~ Partial • not an absolute grade") if category=="MVP" else ("Tous les joueurs observés" if fr else "All observed players"),9,self.MUTED,width=width);y+=13
        rows=model["tables"].get(category,[])
        if not rows:self.dash_text(l,y,"Aucun classement disponible" if fr else "No ranking available",10,self.MUTED,width=width);return
        rh=44 if small else 52;step=rh+4;bottom=h-30;cap=max(1,int((bottom-y)//step));self.history_offset=max(0,min(self.history_offset,max(0,len(rows)-cap)))
        for i,v in enumerate(rows[self.history_offset:self.history_offset+cap]):
            yy=y+i*step;self.surface(l,yy,r,yy+rh,CARD,radius=6)
            value=v.get("value");value="N/D" if value is None else ("~" if v.get("partial") else "")+f"{value:,.1f}"
            rank=v.get("rank");name=self.actor_label(v.get("name",""),None)
            self.dash_text(l+6,yy+13,(f"#{rank}" if rank is not None else "—")+"  "+name,10 if small else 13,self.TEXT,True,width=max(30,width-105))
            self.dash_text(r-7,yy+13,value,11 if small else 15,self.GOLD,True,"e")
            sub=str(v.get("job") or "?")+" • "+str(v.get("role") or "?")
            if v.get("deaths") is not None: sub+=f" • {v['deaths']:.0f} K.O."
            if category=="MVP" and v.get("coverage") is not None:sub+=f" • {v['coverage']:.0%}"
            self.dash_text(l+6,yy+30,sub,9 if small else 11,self.MUTED,width=width-12)
        self.draw_scrollbar("history_offset",w-6,y,bottom,len(rows),cap)

    def draw_raid_report(self,report,compact):
        w=self.W;h=self.H-self.footer_extra();small=compact or w<390
        l=8 if small else 12;r=w-l-4;width=r-l;g=4 if small else 8
        t=lambda k:report_label(k,report['lang']);fmt=lambda v:report_number(v,report['lang'])
        top=40 if small else 50;bh=24 if small else 34;bw=58 if small else 80
        self.history_dash_button('back',None,r-bw,top,r,top+bh,self.t('back'),11)
        self.dash_text(l,top+bh/2,t('title'),16 if small else 27,self.TEXT,True,width=width-bw-10)
        y=top+bh+13
        self.dash_text(l,y,report['zone'],12 if small else 20,self.GOLD,True,width=width);y+=17 if small else 26
        self.dash_text(l,y,report['date']+' · '+report['duration'],10 if small else 13,self.MUTED,width=width);y+=15 if small else 21
        self.dash_text(l,y,report['outcome']+' · '+report['sync'],9 if small else 12,self.MUTED,width=width);y+=16 if small else 22
        cell=(width-2*g)/3
        for i,(action,caption,selected) in enumerate((('raid_report_anon',t('anon'),report['anonymized']),('raid_report_names',t('names'),not report['anonymized']),('raid_report_export',t('export'),True))):
            x=l+i*(cell+g);self.history_dash_button(action,None,x,y,x+cell,y+bh,caption,9 if small else 12,selected=selected)
        y+=bh+g
        for message in (t('privacy') if report['anonymized'] else t('names_warning'),t('not_shared')):
            self.dash_text(l,y+6,message,9 if small else 11,self.GOLD if not report['anonymized'] else self.MUTED,width=width);y+=14 if small else 18
        notice=getattr(self,'raid_report_notice','')
        if notice:
            self.dash_text(l,y+6,t(notice),10 if small else 13,self.SUCCESS if notice=='save_ok' else self.DANGER,True,width=width);y+=17 if small else 20
        y+=g
        self.dash_text(l,y+6,t('summary'),12 if small else 16,self.TEXT,True,width=width);y+=17 if small else 22
        ch=39 if small else 64
        for i,key in enumerate(('dps','hps','deaths')):
            x=l+i*(cell+g);self.surface(x,y,x+cell,y+ch,CARD,outline=self.GOLD,radius=6)
            self.dash_text(x+5,y+9,t(key),9 if small else 12,self.MUTED,width=cell-10)
            self.dash_text(x+5,y+(25 if small else 42),fmt(report['totals'][key]),12 if small else 23,self.GOLD,True,width=cell-10)
        y+=ch+g
        self.dash_text(l,y+6,f"{len(report['rows'])} · {t('recorded')}",10 if small else 12,self.MUTED,width=width);y+=15 if small else 20
        self.dash_text(l,y+6,t('scope'),9 if small else 11,self.MUTED,width=width);y+=17 if small else 22
        self.dash_text(l,y+6,t('mvp'),12 if small else 17,self.GOLD,True,width=width);y+=18 if small else 24
        if not report['mvp']:
            self.dash_text(l,y+6,t('mvp_unavailable'),10 if small else 13,self.MUTED,width=width);y+=18 if small else 24
        else:
            cols=1 if small else 2;cw=(width-(cols-1)*g)/cols;rh=29 if small else 40
            for i,row in enumerate(report['mvp']):
                x=l+(i%cols)*(cw+g);yy=y+(i//cols)*(rh+g)
                self.surface(x,yy,x+cw,yy+rh,CARD,radius=5)
                self.dash_text(x+6,yy+rh/2,f"{i+1:02}",11 if small else 15,self.GOLD,True,width=22)
                name=row['name']+' · '+(row['job'] or t('unknown'))
                score=f"{row['score']:.1f}"+(' ~' if row['partial'] else '')
                self.dash_text(x+30,yy+rh/2,name,10 if small else 13,self.TEXT,True,width=cw-88)
                self.dash_text(x+cw-7,yy+rh/2,score,12 if small else 17,self.GOLD,True,'e',width=52)
            y+=((len(report['mvp'])+cols-1)//cols)*(rh+g)
        self.dash_text(l,y+6,t('mvp_note'),9 if small else 11,self.MUTED,width=width);y+=18 if small else 24
        self.dash_text(l,y+6,t('contributions'),12 if small else 17,self.TEXT,True,width=width);y+=18 if small else 24
        rows=report['rows'];rh=78 if small else 76;step=rh+g;bottom=h-29
        cap=max(1,int((bottom-y+g)//step));self.history_offset=max(0,min(self.history_offset,max(0,len(rows)-cap)))
        if not rows:self.dash_text(l,y+10,t('no_data'),10 if small else 13,self.MUTED,width=width)
        for i,row in enumerate(rows[self.history_offset:self.history_offset+cap]):
            yy=y+i*step
            if yy+rh>bottom:break
            self.surface(l,yy,r-6,yy+rh,CARD,radius=6)
            x=l+7
            if row['job'] and self.image_icon('job',row['job'],x+10,yy+12,20):x+=22
            self.dash_text(x,yy+12,row['name']+' · '+(row['job'] or t('unknown'))+' · '+t('role_'+row['role']),10 if small else 14,self.TEXT,True,width=r-x-12)
            values=' · '.join(t(k)+' '+fmt(row[k]) for k in ('dps','hps','deaths'))
            self.dash_text(l+7,yy+28,values,9 if small else 12,self.MUTED,width=width-20)
            for j,highlight in enumerate(row['highlights'][:3]):self.dash_text(l+7,yy+41+j*12,highlight,9 if small else 11,self.GOLD,width=width-20)
        self.draw_scrollbar('history_offset',r-2,y,bottom,len(rows),cap)

    def draw_history_timeline(self,battle,data,compact):
        w=self.W;h=self.H-self.footer_extra();small=compact or w<390
        l=8 if small else 12;r=w-l-4;width=r-l
        top=40 if small else 50;bh=24 if small else 34;bw=58 if small else 80
        t=self.history_dash_label
        self.history_dash_button("back",None,r-bw,top,r,top+bh,self.t("back"),11)
        self.dash_text(l,top+bh/2,t("timeline"),17 if small else 28,self.TEXT,True,width=width-bw-10)
        y=top+bh+13
        self.dash_text(l,y,self.zone_label(battle.get("zone_id"),battle.get("zone","")),11 if small else 15,self.GOLD,True,width=width)
        y+=18 if small else 25
        self.dash_text(l,y,t("personal"),10 if small else 13,self.TEXT,width=width)
        y+=14 if small else 20
        self.dash_text(l,y,t("from_start"),9 if small else 11,self.MUTED,width=width)
        y+=14 if small else 20
        self.dash_text(l,y,t("caveat"),9 if small else 11,self.MUTED,width=width)
        y+=14 if small else 18
        self.dash_text(l,y,t("caveat2"),9 if small else 11,self.MUTED,width=width)
        y+=13 if small else 18
        kind=getattr(self,"timeline_filter","all")
        rows=timeline_rows(data,battle.get("local_id"),kind)
        if rows is None:
            self.surface(l,y,r,y+(60 if small else 80),CARD,radius=6)
            self.dash_text(l+7,y+15,t("unavailable"),11 if small else 15,self.TEXT,True,width=width-14)
            self.dash_text(l+7,y+35,t("old"),9 if small else 12,self.MUTED,width=width-14)
            return
        gap=3 if small else 6;cell=(width-gap*3)/4;button_h=24 if small else 32
        for i,(name,label) in enumerate((("all","all_events"),("action","actions"),("gap","gaps"),("ko","kos"))):
            x=l+i*(cell+gap);self.history_dash_button("timeline_filter",name,x,y,x+cell,y+button_h,t(label),10 if small else 12,selected=name==kind)
        y+=button_h+8
        if data.get("omitted",0):
            self.dash_text(l,y+6,t("truncated"),9 if small else 12,self.GOLD,width=width);y+=17 if small else 22
        if not rows:
            self.dash_text(l,y+16,t("empty_events"),10 if small else 13,self.MUTED,width=width);return
        rh=34 if small else 45;step=rh+3;bottom=h-29
        cap=max(1,int((bottom-y+3)//step))
        self.history_offset=max(0,min(self.history_offset,max(0,len(rows)-cap)))
        actors={a.get("id"):a for a in battle.get("actors",[])}
        for i,(at,event,value,other) in enumerate(rows[self.history_offset:self.history_offset+cap]):
            yy=y+i*step
            if yy+rh>bottom:break
            color=self.GOLD if event=="gap" else self.DANGER if event=="ko" else self.SUCCESS
            self.surface(l,yy,r,yy+rh,CARD,radius=5)
            self.surface(l,yy+3,l+3,yy+rh-3,color,radius=1)
            tx=l+9;tw=64 if small else 100
            self.dash_text(tx,yy+rh/2,time_label(at),10 if small else 13,color,True,width=tw-6)
            x=tx+tw
            if event=="action":
                label=self.skill_label(value)
                sub=t("actions")+" · "+self.leveling_job_name(other)
            elif event=="gap":
                label=f"{value/1000:.1f} s · "+t("gaps")
                sub=t("gap")
            else:
                actor=actors.get(value,{})
                name=t("you") if value==battle.get("local_id") else self.actor_label(actor.get("name",value),actor.get("npc_id"))
                label=t("ko")+" · "+name;sub=t("kos")
            self.dash_text(x,yy+(10 if small else 15),label,11 if small else 15,self.TEXT,True,width=max(12,r-x-8))
            self.dash_text(x,yy+(24 if small else 32),sub,9 if small else 12,self.MUTED,width=max(12,r-x-8))
        self.draw_scrollbar("history_offset",w-6,y,bottom,len(rows),cap)

    def perf_label(self,key,**kwargs):
        return _PERF[key][0 if self.language=="fr" else 1].format(**kwargs)

    def draw_history_performance(self,battle,result,compact):
        w=self.W;h=self.H-self.footer_extra();small=compact or w<390
        l=8 if small else 12;r=w-l-4;width=r-l
        top=40 if small else 50;bh=24 if small else 34;bw=58 if small else 80
        t=self.perf_label
        self.history_dash_button("back",None,r-bw,top,r,top+bh,self.t("back"),11)
        self.dash_text(l,top+bh/2,t("title"),17 if small else 28,self.TEXT,True,width=width-bw-10)
        y=top+bh+13;key,rows=result
        self.dash_text(l,y,self.zone_label(battle.get("zone_id"),battle.get("zone","")),12 if small else 18,self.GOLD,True,width=width)
        y+=20 if small else 28
        def note(text,color=None):
            nonlocal y
            self.dash_text(l,y,text,10 if small else 13,color or self.MUTED,width=width);y+=16 if small else 21
        if key is None:
            note(t("unavailable"),self.TEXT);note(t("reason"));note(t("reason2"));return
        duty,own,name,job,level,state,mode=key
        note(job+"  •  "+t("level",level=level) if level else job+"  •  "+t("unknown"),self.TEXT)
        note(t("scope"));note(t(state));note(t("sync"));note(t("no_score"))
        manual=battle.get("sync_mode") in ("synced","unsynced")
        note(t("sync_manual" if manual else "sync_auto_confirmed" if mode=="synced" else "sync_auto"),self.TEXT)
        gap=4;cell=(width-gap*2)/3;button_h=24 if small else 32
        for i,ident in enumerate(("unknown","synced","unsynced")):
            x=l+i*(cell+gap);self.history_dash_button("performance_sync",ident,x,y,x+cell,y+button_h,t("sync_"+ident),9 if small else 12,selected=ident==(mode if manual else "unknown"))
        y+=button_h+8
        if getattr(self,"performance_notice",False):note(t("sync_error"),self.DANGER)
        note(t("recorded",n=len(rows)),self.GOLD)
        if len(rows)<2:note(t("few"))
        metrics=[("dps","DPS"),("hps","HPS"),("deaths","K.O.")]
        if job in HEALERS:metrics.append(("ehps","eHPS"))
        elif job in TANKS:metrics.append(("dtps","DTPS"))
        current=getattr(self,"performance_metric","dps")
        if current not in dict(metrics):current="dps"
        gap=4;cell=(width-gap*(len(metrics)-1))/len(metrics);button_h=24 if small else 32
        for i,(ident,label) in enumerate(metrics):
            x=l+i*(cell+gap);self.history_dash_button("performance_metric",ident,x,y,x+cell,y+button_h,label,10 if small else 12,selected=ident==current)
        y+=button_h+8
        values=[a[current] for a in rows if a[current] is not None]
        if len(values)>=2:
            chart_h=93 if small else 135;baseline=y+chart_h-19;left=l+10;right=r-10
            self.surface(l,y,r,y+chart_h,CARD,radius=6)
            upper=max(max(values),1)
            xstep=(right-left)/max(1,len(rows)-1);py=None;px=None
            for i,a in enumerate(rows):
                value=a[current];x=left+i*xstep
                if value is None:py=px=None;continue
                yy=baseline-(chart_h-33)*value/upper
                if px is not None:self.canvas.create_line(px,py,x,yy,fill=self.GOLD,width=2)
                color=self.SUCCESS if a["id"]==battle.get("id") else self.GOLD
                self.canvas.create_oval(x-3,yy-3,x+3,yy+3,fill=color,outline="")
                px,py=x,yy
            self.dash_text(l+6,y+8,f"{upper:,.0f}",9,self.MUTED,width=width-12)
            self.dash_text(l+6,y+chart_h-8,datetime.fromtimestamp(rows[0]["started"]).strftime("%d/%m"),9,self.MUTED)
            self.dash_text(r-6,y+chart_h-8,datetime.fromtimestamp(rows[-1]["started"]).strftime("%d/%m"),9,self.MUTED,False,"e")
            y+=chart_h+12
        elif len(rows)>=2:note(t("none"))
        note(t("delta"))
        rh=55 if small else 68;step=rh+4;bottom=h-29
        cap=max(1,int((bottom-y+4)//step));records=list(reversed(rows))
        self.history_offset=max(0,min(self.history_offset,max(0,len(records)-cap)))
        def fmt(value,change=False):
            if value is None:return "—"
            return f"{value:+,.0f}" if change else f"{value:,.0f}"
        for i,a in enumerate(records[self.history_offset:self.history_offset+cap],start=self.history_offset):
            yy=y+(i-self.history_offset)*step
            if yy+rh>bottom:break
            previous=records[i+1] if i+1<len(records) else {}
            selected=a["id"]==battle.get("id")
            self.surface(l,yy,r,yy+rh,self.OWN_BG if selected else CARD,radius=5,outline=self.GOLD if selected else "")
            date=datetime.fromtimestamp(a["started"]).strftime("%d/%m/%Y %H:%M")
            self.dash_text(l+7,yy+10,date,10 if small else 13,self.TEXT,True,width=width-65)
            self.dash_text(r-7,yy+10,duration_text(a["duration"]),10 if small else 13,self.MUTED,False,"e")
            def label(k,title):
                v=a.get(k);d=delta(v,previous.get(k))
                return title+" "+fmt(v)+(f" ({fmt(d,True)})" if d is not None else "")
            # Two columns at every width, the role-specific metric shares the K.O. row.
            col=width/2-9
            for j,(k,title) in enumerate(metrics):
                self.dash_text(l+7+(j%2)*width/2,yy+27+(j//2)*(16 if small else 20),label(k,title),10 if small else 13,self.GOLD if k==current else self.TEXT,width=col)
            self.history_boxes.append(("battle",a["id"],l,yy,r,yy+rh))
        self.draw_scrollbar("history_offset",w-6,y,bottom,len(records),cap)
