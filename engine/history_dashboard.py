"""Responsive native combat-history dashboard; historical values are read as saved."""
# SPDX-License-Identifier: GPL-3.0-only
from __future__ import annotations
from datetime import datetime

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
_LANGS=("fr","en","de","ja")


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
        self.draw_history_detail_dashboard(data,compact)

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
        for i,(ident,started,zone,duration,actors,zone_id) in enumerate(rows):
            y=list_y+i*step
            if y+row_h>bottom:break
            self.surface(l,y,r,y+row_h,CARD,radius=6)
            label=self.zone_label(zone_id,zone)
            arrow_x=r-(13 if small else 28)
            duration_x=arrow_x-12
            duration=duration_text(duration)
            time_size=14 if small else 17
            time_width=self.dash_font(time_size,True).measure(duration)
            text_width=max(16,duration_x-time_width-l-14)
            self.dash_text(l+6 if small else l+12,y+(11 if small else 16),label,11 if small else 15,self.TEXT,True,width=text_width)
            stamp=datetime.fromtimestamp(started).strftime("%d/%m %H:%M:%S")
            self.dash_text(l+6 if small else l+12,y+(25 if small else 34),stamp+" · "+self.t("history_count",n=actors),9 if small else 12,self.MUTED,width=text_width)
            self.dash_text(duration_x,y+row_h/2,duration,time_size,self.SUCCESS,True,"e")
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
        self.dash_text(l,note_y,note,10 if small else 13,self.MUTED,width=width)
        pages,name_w,cw=history_columns(width,small)
        self.history_col=max(0,min(self.history_col,len(pages)-1))
        metrics=pages[self.history_col]
        sort_y=note_y+18 if small else note_y+27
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
