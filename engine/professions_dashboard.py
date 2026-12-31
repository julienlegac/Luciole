"""Native responsive Professions ledger, based on the Obsidian & Champagne Figma frames."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import base64, datetime as dt, struct, time
import tkinter as tk
from engine.gathering import JOB_CODES, possible_jobs
from engine.recipes import normalized

BG="#101113"; NAV="#141518"; CARD="#181a1d"; LINE="#292c30"; HEAD="#202226"
BUTTON="#24262a"; SELECTED="#302a22"; GOLD="#d9bc85"; TEXT="#f3f0ea"; MUTED="#969ba5"
DASH_I18N={
    "dash_title":("Votre activité","Your activity","Deine Aktivität","アクティビティ"),
    "dash_subtitle":("Suivez vos récoltes, vos créations et leur valeur sur le marché.","Track your gathering, crafts and market value.","Ernte, Handwerk und Marktwert verfolgen.","採集・製作・市場価値"),
    "dash_game":("ESPACE DE JEU","GAME SPACE","SPIELBEREICH","ゲーム"),
    "dash_tools":("OUTILS MÉTIERS","PROFESSION TOOLS","HANDWERKSZEUGE","製作ツール"),
    "dash_estimate":("VALEUR ESTIMÉE","ESTIMATED VALUE","GESCHÄTZTER WERT","推定価値"),
    "dash_resources":("RESSOURCES","RESOURCES","RESSOURCEN","素材"),
    "dash_last":("DERNIER GAIN","LAST GAIN","LETZTER ERTRAG","最終取得"),
    "dash_direct":("heure du dernier gain direct","time of last direct receipt","Zeit des letzten Ertrags","最終直接取得時刻"),
    "dash_tax":("Hors taxes","Before tax","Vor Steuern","税抜"),
    "dash_inventory":("Inventaire de session","Session inventory","Sitzungsinventar","セッション在庫"),
    "dash_count":("{n} ressources","{n} resources","{n} Ressourcen","{n} 素材"),
    "dash_search_short":("Rechercher…","Search…","Suchen…","検索"),
    "dash_history":("Historique","History","Verlauf","履歴"),
    "dash_settings":("Paramètres","Settings","Einstellungen","設定"),
    "dash_reset_medium":("Réinitialiser","Reset","Reset","リセット"),
    "dash_search":("Rechercher une ressource…","Search resources…","Ressourcen suchen…","素材検索"),
    "dash_all":("Tous les métiers","All professions","Alle Berufe","全クラス"),
    "dash_session":("Suivi de session","Session tracker","Sitzungsverlauf","セッション記録"),
    "dash_empty":("Aucune ressource correspondante.","No matching resources.","Keine passenden Ressourcen.","一致する素材なし"),
    "dash_reset":("Réinitialiser la session","Reset session","Sitzung zurücksetzen","リセット"),
    "dash_reset_short":("Réinit.","Reset","Reset","リセット"),
    "dash_reset_confirm":("Confirmer","Confirm","Bestätigen","確認"),
    "dash_author":("Développé par Ozzlo","Developed by Ozzlo","Entwickelt von Ozzlo","Ozzlo 作"),
}

def dashboard_variant(width,height):
    if width>=1100 and height>=640:return "wide"
    if width>=680 and height>=500:return "medium"
    return "compact"

def filtered_rows(rows,query,job):
    q=normalized(query.strip())
    return [(row,quote,label) for row,quote,label in rows if
            (not q or q in normalized(label) or q in normalized(row.name)) and
            (not job or row.job==job or JOB_CODES.get(job) in possible_jobs(row.item))]

class ProfessionsDashboard:
    def dash_is_home(self):
        return self.mode==6 and not self.recipe_open and not self.farm_compare and not self.history_open and not self.settings_open

    def dash_font(self,size,bold=False):
        from tkinter import font
        if not hasattr(self,"_dash_font_cache"):
            self._dash_font_cache={}
            self._dash_family="Inter" if "Inter" in font.families(self.root) else "Segoe UI"
        key=(int(size),bool(bold))
        if key not in self._dash_font_cache:
            self._dash_font_cache[key]=font.Font(root=self.root,family=self._dash_family,size=-int(size),weight="bold" if bold else "normal")
        return self._dash_font_cache[key]

    def dash_fit(self,text,width,size,bold=False):
        text=str(text);f=self.dash_font(size,bold)
        if f.measure(text)<=width:return text
        if width<=f.measure("…"):return ""
        lo,hi=0,len(text)
        while lo<hi:
            mid=(lo+hi+1)//2
            if f.measure(text[:mid]+"…")<=width:lo=mid
            else:hi=mid-1
        return text[:lo]+"…"

    def dash_text(self,x,y,label,size=13,color=TEXT,bold=False,anchor="w",width=None):
        if width is not None:label=self.dash_fit(label,width,size,bold)
        self.canvas.create_text(x,y,text=label,font=self.dash_font(size,bold),fill=color,anchor=anchor)

    def dash_logo(self,x,y,size):
        if size not in getattr(self,"_dash_logos",{}):
            if not hasattr(self,"_dash_logos"):self._dash_logos={}
            try:
                raw=(Path(__file__).resolve().parents[1]/"collector"/"Luciole-blue.ico").read_bytes()
                entries=[struct.unpack_from("<BBBBHHII",raw,6+i*16) for i in range(struct.unpack_from("<H",raw,4)[0])]
                frame=min(entries,key=lambda e:abs((e[0] or 256)-size))
                png=raw[frame[-1]:frame[-1]+frame[-2]]
                self._dash_logos[size]=tk.PhotoImage(master=self.root,data=base64.b64encode(png))
            except (OSError,ValueError,tk.TclError,struct.error):
                self._dash_logos[size]=self.brand_icon
        logo=self._dash_logos[size]
        if logo:self.canvas.create_image(x,y,image=logo)

    def dash_button(self,x,y,x2,y2,label,action,value=None,active=False,group="farm",outlined=False,size=12):
        self.surface(x,y,x2,y2,SELECTED if active else BG if outlined else BUTTON,outline=LINE if outlined else "",radius=7)
        self.dash_text((x+x2)/2,(y+y2)/2,label,size,GOLD if active else MUTED,active,"center",x2-x-10)
        if group=="tab":self.main_tab_boxes.append((action,x,y,x2,y2))
        elif group=="window":self.window_boxes.append((action,x,y,x2,y2))
        else:self.farm_boxes.append((action,value,x,y,x2,y2))

    def dash_window_controls(self):
        c=self.canvas;w=self.W
        for i,action in enumerate(("close","maximize","minimize")):
            x=w-18-i*28;y=22
            if action=="close":
                c.create_line(x-4,y-4,x+4,y+4,fill=MUTED);c.create_line(x-4,y+4,x+4,y-4,fill=MUTED)
            elif action=="minimize":c.create_line(x-4,y+3,x+4,y+3,fill=MUTED)
            else:
                c.create_rectangle(x-4,y-4,x+4,y+4,outline=MUTED)
                if self.maximized:c.create_line(x-6,y-6,x+2,y-6,x+2,y-4,fill=MUTED)
            self.window_boxes.append((action,x-12,7,x+12,35))
        return w-88

    def dash_choose_job(self):
        menu=tk.Menu(self.root,tearoff=False,bg=CARD,fg=TEXT,activebackground=SELECTED,activeforeground=GOLD)
        def select(job):
            self.dash_job_filter=job;self.farm_scroll=0;self.draw()
        menu.add_command(label=self.t("dash_all"),command=lambda:select(None))
        for job in JOB_CODES:
            menu.add_command(label=self.t("recipe_job_"+str(job)),command=lambda j=job:select(j))
        try:menu.tk_popup(self.root.winfo_pointerx(),self.root.winfo_pointery())
        finally:menu.grab_release()

    def dash_search_field(self,x,y,w,h,active,short=False):
        key="dash_search";new=key not in self.tool_fields
        self.tool_field(key,"",x,y,w,active,height=h,font_size=9)
        entry,var=self.tool_fields[key]
        entry.configure(bg=BG,fg=MUTED if getattr(self,"dash_placeholder",False) else TEXT,insertbackground=TEXT,justify="left",font=self.dash_font(12))
        if new:
            self.dash_placeholder=False
            def focus(_e):
                if self.dash_placeholder:self.dash_placeholder=False;var.set("");entry.configure(fg=TEXT)
            entry.bind("<FocusIn>",focus,add="+")
            def changed(_e):
                self.dash_placeholder=False;self.farm_scroll=0;self.nextdraw=0
            entry.bind("<KeyRelease>",changed,add="+")
        if (not var.get() or getattr(self,"dash_placeholder",False)) and self.root.focus_get()!=entry:
            self.dash_placeholder=True;placeholder=self.t("dash_search_short" if short else "dash_search")
            if var.get()!=placeholder:var.set(placeholder)
            entry.configure(fg=MUTED)

    def dash_sidebar(self,variant,side):
        c=self.canvas;h=self.H;t=self.t;wide=variant=="wide"
        c.create_rectangle(0,0,side,h,fill=NAV,outline="")
        self.dash_logo(39 if wide else 32,43 if wide else 32,32)
        if wide:
            self.dash_text(64,43,"LUCIOLE",23,GOLD,True)
            self.dash_text(28,71,"COMPANION / FFXIV",10,MUTED,True)
            self.dash_text(28,132,t("dash_game"),10,MUTED,True)
        nav=[("combat",t("tab_combat"),"C","tab"),("farm",t("tab_farm"),"M","tab"),("leveling",t("tab_leveling"),"P","tab"),
             ("catalog",t("recipe_library"),"Ca","farm"),("opportunities",t("tool_opportunities"),"O","farm"),("planner",t("tool_planner"),"Pl","farm"),("craftcoach",t("tool_craftcoach"),"Co","farm")]
        if wide:self.dash_text(28,335,t("dash_tools"),10,MUTED,True)
        for i,(target,label,short,group) in enumerate(nav):
            yy=(151+48*i if i<3 else 352+(i-3)*44) if wide else 76+48*i
            # At short desktop heights keep all routes above footer.
            if wide and h<730:yy=(118+37*i if i<3 else 272+(i-3)*37)
            if not wide and h<600:yy=64+min(48,(h-170)/7)*i
            current="history" if self.history_open else "settings" if self.settings_open else "farm" if self.mode==6 else "leveling" if self.mode==7 else "combat"
            if self.mode==6:
                tool=getattr(self,"farm_recipe_purpose",None) or getattr(self,"farm_tool",None)
                if tool is None and self.recipe_open:tool="opportunities" if self.farm_tool_from_op else "catalog"
            else:tool=None
            active=(target==current or (current=="farm" and target==tool));x1=16 if wide else 12;x2=side-x1;bh=40 if wide else min(36,(h-170)/7-4)
            if wide:
                if active:self.surface(x1,yy,x2,yy+bh,SELECTED,radius=8)
                self.dash_text(44,yy+bh/2,label,15 if i<3 else 14,GOLD if active else MUTED,active,width=x2-48)
            else:
                self.surface(x1,yy,x2,yy+bh,SELECTED if active else BUTTON,radius=5)
                if group=="tab":self.draw_tab_icon(target,side/2,yy+bh/2,19,GOLD if active else MUTED)
                else:self.dash_text(side/2,yy+bh/2,short,14,GOLD if active else MUTED,active,"center")
                self.shell_nav_labels.append((label,x1,yy,x2,yy+bh))
            if group=="tab":self.main_tab_boxes.append((target,x1,yy,x2,yy+bh))
            else:
                self.farm_boxes.append(("farm_nav",target,x1,yy,x2,yy+bh))
                self.shell_nav_boxes.append((target,x1,yy,x2,yy+bh))
        for i,(action,label,short) in enumerate((("history",t("dash_history"),"Hist."),("settings",t("dash_settings"),"Param."))):
            yy=h-(115 if wide else 100)+i*44
            if wide:
                selected=(action=="history" and self.history_open) or (action=="settings" and self.settings_open)
                if selected:self.surface(16,yy,side-16,yy+32,SELECTED,radius=7)
                self.dash_text(44,yy+12,label,14,GOLD if selected else MUTED,selected,width=side-52)
                self.window_boxes.append((action,16,yy,side-16,yy+32))
            else:self.dash_button(8,yy,side-8,yy+32,short,action,group="window",size=11,active=(action=="history" and self.history_open) or (action=="settings" and self.settings_open))
        if wide:self.dash_text(28,h-20,t("dash_author"),10,MUTED,width=side-40)

    def draw_shared_shell(self,variant,draw_content):
        """Draw the common sidebar and native controls; host existing views in a local viewport."""
        c=self.canvas;full=self.W;wide=variant=="wide"
        side=224 if wide else 64;pad=32 if wide else 20
        self.dash_sidebar(variant,side)
        controls=self.dash_window_controls()
        title=self.t("dash_history") if self.history_open else self.t("dash_settings") if self.settings_open else self.t("tab_farm") if self.mode==6 else self.t("tab_leveling") if self.mode==7 else self.t("tab_combat")
        self.dash_text(side+pad,28,"Luciole / "+title,13,GOLD,True,width=controls-side-pad-10)
        before=set(c.find_all())
        old_windows=list(self.window_boxes);old_names=list(self.farm_name_boxes)
        self.window_boxes=[];self.farm_boxes=[];self.farm_name_boxes=[];self.history_boxes=[]
        offset=side+pad-12;view_width=full-offset-(pad-12)
        self.shell_content_offset=offset;self.shell_view_width=view_width
        self.W=view_width
        try:draw_content()
        finally:self.W=full
        for ident in set(c.find_all())-before:c.move(ident,offset,0)
        def shift(box):
            *prefix,x1,y1,x2,y2=box
            return (*prefix,x1+offset,y1,x2+offset,y2)
        for key in ("farm_boxes","farm_name_boxes","history_boxes","role_tab_boxes","global_sort_boxes","row_boxes","rank_regions","credit_boxes","breadcrumb_boxes","window_boxes"):
            if hasattr(self,key):setattr(self,key,[shift(b) for b in getattr(self,key)])
        self.window_boxes=old_windows+self.window_boxes
        self.farm_name_boxes=old_names+self.farm_name_boxes
        if self.detail_back:self.detail_back=shift(self.detail_back)
        self.sale_points=[(x+offset,y,*r) for x,y,*r in self.sale_points]
        self.scrollbars=[(key,x1+offset,y1,x2+offset,y2,ty,th,m) for key,x1,y1,x2,y2,ty,th,m in self.scrollbars]
        if self.waiting_token:self.wait_sprite_origin=(self.wait_sprite_origin[0]+offset,self.wait_sprite_origin[1])
        widgets=[e for e,_ in self.tool_fields.values()]
        if self.recipe_entry:widgets.append(self.recipe_entry)
        for widget in widgets:
            info=widget.place_info()
            if info:widget.place_configure(x=int(info["x"])+offset)
        c.configure(width=full,height=self._physical_h)
        if self.preview:self.root.geometry(f"{full}x{self._physical_h}")

    def dash_card(self,x,y,w,h,label,value,sub,gold=False,avatar=False,big=32):
        self.surface(x,y,x+w,y+h,CARD,outline=LINE if h>=100 else "",radius=12 if h>=100 else 8)
        m=20 if h>=100 else 14
        extra=40 if avatar else 0
        self.dash_text(x+m,y+m-2,label,11 if h>=100 else 10,MUTED,True,width=w-2*m-extra)
        while big>14 and self.dash_font(big,True).measure(value)>w-2*m-extra:big-=1
        self.dash_text(x+m,y+(58 if h>=100 else h*.46),value,big,GOLD if gold else TEXT,True,width=w-2*m-extra)
        self.dash_text(x+m,y+h-20,sub,12 if h>=100 else 11,MUTED,width=w-2*m-extra)
        if avatar:self.dash_avatar_origin=(x+w-m-15,y+h/2)

    def draw_professions_dashboard(self):
        c=self.canvas;w=self.W;h=self.H;t=self.t
        variant=dashboard_variant(w,self._physical_h);wide=variant=="wide";compact=variant=="compact"
        self.dashboard_active=True;self.dash_avatar_origin=None
        c.configure(bg=BG)
        rows=self.farm.resource_rows()
        priced=[(row,self.market.request(self.farm_world,row.item,row.quality),self.farm_item_label(row.item,row.name)) for row in rows]
        priced.sort(key=lambda z:(-(z[0].quantity*(z[1].mean or 0) if z[1] else 0),z[2],z[0].job))
        value=sum(row.quantity*q.mean for row,q,_ in priced if q and q.mean is not None)
        unpriced=sum(1 for row,q,_ in priced if row.quality!="COL" and (q is None or q.mean is None))
        amount=self.farm_num(value)
        units=self.farm_num(sum(row.quantity for row,_,_ in priced))
        stamp=dt.datetime.fromtimestamp(self.farm.last_direct/1000).strftime("%H:%M:%S") if self.farm.last_direct else "-"
        wid=self.market.worlds.get(self.farm_world);dc=next((n for n,ids in self.market.centers.items() if wid is not None and wid in ids),"")
        world=self.farm_world+(" · "+dc if dc else "") if self.farm_world else t("farm_pick_world")
        controls=self.dash_window_controls()
        active=set()
        show_avatar=self.show_avatar and self.farm_job in JOB_CODES
        if compact:
            header=c.create_rectangle(0,0,w,36,fill=BG,outline="")
            c.tag_lower(header)
            self.dash_logo(22,21,24);self.dash_text(42,21,"Luciole",18,GOLD,True,width=controls-48)
            # Header and actual native window controls stay fixed during vertical scrolling.
            c.addtag_withtag("fixed_header","all")
            cell=(w-16-6)/3
            for i,k in enumerate(("combat","farm","leveling")):
                x=8+i*(cell+3);self.dash_button(x,42,x+cell,68,t("tab_"+k),k,active=k=="farm",group="tab",size=11)
            self.dash_text(10,84,world,12,MUTED,width=w-80);self.farm_boxes.append(("world",None,8,72,w-70,96))
            self.dash_button(w-68,72,w-8,96,t("dash_reset_confirm" if time.monotonic()<self.farm_reset_until else "dash_reset_short"),"reset",size=11)
            self.surface(8,100,w-8,176,CARD,radius=8)
            self.dash_text(18,115,t("dash_estimate"),11,MUTED,True)
            label=amount+" Gils";sz=24
            while sz>14 and self.dash_font(sz,True).measure(label)>w-(68 if show_avatar else 36):sz-=1
            self.dash_text(18,138,label,sz,GOLD,True,width=w-(68 if show_avatar else 36))
            note=units+" "+t("farm_units")+" · "+stamp+(" (+"+str(unpriced)+" ?)" if unpriced else "")
            self.dash_text(18,161,note,11,MUTED,width=w-(68 if show_avatar else 36))
            if show_avatar:self.dash_avatar_origin=(w-31,139)
            cell=(w-20)/2
            for i,(key,label) in enumerate((("catalog",t("recipe_library")),("opportunities",t("tool_opportunities")),("planner",t("tool_planner")),("craftcoach",t("tool_craftcoach")))):
                x=8+i%2*(cell+4);y=184+i//2*28
                self.dash_button(x,y,x+cell,y+24,label,"farm_nav",key,size=11)
            left,right,table_y=8,w-8,250
            bottom=h-42
        else:
            side=224 if wide else 64
            self.dash_sidebar(variant,side)
            pad=32 if wide else 20;left=side+pad;right=w-pad
            self.dash_text(left,33 if wide else 28,(t("tab_farm")+" / "+t("dash_session")) if wide else ("Luciole / "+t("tab_farm")),12,GOLD if not wide else MUTED,not wide,width=controls-left-155)
            self.dash_text(controls-16,32 if wide else 28,world,13,TEXT if wide else MUTED,wide,"e",145)
            self.farm_boxes.append(("world",None,controls-165,8,controls-6,43))
            self.dash_text(left,95 if wide else 73,t("dash_title"),34 if wide else 28,TEXT,True,width=right-left-180)
            if wide:self.dash_text(left,131,t("dash_subtitle"),14,MUTED,width=right-left)
            x=right-(174 if wide else 112);y=88 if wide else 58
            self.dash_button(x,y,right,y+(40 if wide else 32),t("dash_reset_confirm" if time.monotonic()<self.farm_reset_until else "dash_reset" if wide else "dash_reset_medium"),"reset",outlined=wide,size=12 if wide else 11)
            top=166 if wide else 108;ch=118 if wide else 96;gap=12;n=3 if wide else 2;cw=(right-left-gap*(n-1))/n
            note=t("dash_tax")+(" · +"+str(unpriced)+" ?" if unpriced else "")
            self.dash_card(left,top,cw,ch,t("dash_estimate"),amount+(" Gils" if not wide else ""),("Gils · " if wide else "")+note,True,show_avatar,32 if wide else 28)
            self.dash_card(left+cw+gap,top,cw,ch,t("dash_resources"),units,t("farm_units") if wide else t("dash_last").capitalize()+" : "+stamp,big=32 if wide else 28)
            if wide:self.dash_card(left+2*(cw+gap),top,cw,ch,t("dash_last"),stamp,t("dash_direct"))
            table_y=308 if wide else 220;bottom=h-57 if wide else h-30
        # Dashboard search/filter operate on displayed rows, not collected totals.
        self.surface(left,table_y,right,bottom,CARD,outline=LINE if wide else "",radius=12 if wide else 8)
        margin=20 if wide else 14 if not compact else 10
        query="" if getattr(self,"dash_placeholder",False) else self.tool_get("dash_search","")
        job=getattr(self,"dash_job_filter",None)
        visible=filtered_rows(priced,query,job)
        self.dash_text(left+margin,table_y+(30 if wide else 25),t("dash_inventory"),19 if wide else 17 if not compact else 14,TEXT,True,width=(right-left)*.5 if not compact else right-left-20)
        filter_label=t("recipe_job_"+str(job)) if job else t("dash_all")
        if wide:
            self.dash_text(left+margin,table_y+53,t("dash_count",n=len(visible)),12,MUTED)
            sw,fw,fh=220,160,36;fy=table_y+17
        elif not compact:
            sw,fw,fh=130,128,30;fy=table_y+10
        else:
            sw=max(60,(right-left-28)/2);fw=sw;fh=23;fy=table_y+38
        fx=right-margin-fw;sx=fx-8-sw
        if compact:sx=left+margin;fx=sx+sw+6
        self.surface(sx,fy,sx+sw,fy+fh,BG,outline=LINE,radius=6)
        self.dash_search_field(sx+7,fy+4,sw-14,fh-8,active,short=not wide)
        self.dash_button(fx,fy,fx+fw,fy+fh,filter_label+" ▾","dash_filter",size=11)
        header_y=table_y+(77 if wide else 48 if not compact else 67)
        rh=46 if wide else 48 if not compact else 37
        header_h=36 if wide else 25
        rowtop=header_y+header_h
        # In narrow windows names and job/quality are stacked. Unit price remains in the tooltip.
        tw=right-left
        if wide:
            self.surface(left+1,header_y,right-1,rowtop,HEAD,radius=0)
            col=(left+margin,left+tw*.45,left+tw*.60,left+tw*.72,left+tw*.86)
            labels=(t("farm_resource"),t("farm_trade"),t("farm_qty"),"Gils/u",t("farm_total")+" ↓")
        else:
            col=(left+margin,left+tw*.67,left+tw*.83)
            labels=(t("farm_resource"),t("farm_qty"),t("farm_total"))
        for x,label in zip(col,labels):self.dash_text(x,header_y+header_h/2,label.upper(),11 if wide else 10,MUTED,True,width=max(22,right-x-4))
        cap=max(1,(bottom-rowtop-3)//rh)
        self.farm_scroll=min(self.farm_scroll,max(0,len(visible)-cap))
        for i,(row,q,name) in enumerate(visible[self.farm_scroll:self.farm_scroll+cap]):
            yy=rowtop+i*rh
            c.create_line(left+margin,yy+rh-1,right-margin,yy+rh-1,fill=LINE)
            badge="COL" if row.quality=="COL" else "HQ" if row.quality=="HQ" else ""
            quality=(badge+" · " if badge else "")+(" / ".join(possible_jobs(row.item)) or ("—"))
            iso=24 if wide else 22 if not compact else 18;ix=left+margin+iso/2
            self.image_icon("item",row.item,ix,yy+rh/2,iso)
            xx=ix+iso/2+8;limit=col[1]-xx-8
            if wide:
                self.dash_text(xx,yy+rh/2,name,13,TEXT,True,width=limit)
                self.dash_text(col[1],yy+rh/2,quality,13,GOLD if badge=="HQ" else MUTED,width=col[2]-col[1]-8)
                self.dash_text(col[2],yy+rh/2,self.farm_num(row.quantity),13,TEXT,width=col[3]-col[2]-8)
                unit=f"{q.mean:,.1f}".replace(","," ") if q and q.mean is not None else self.market_label(self.farm_world,row.item,row.quality)
                self.dash_text(col[3],yy+rh/2,unit,13,TEXT,width=col[4]-col[3]-8)
                self.dash_text(col[4],yy+rh/2,self.farm_num(row.quantity*q.mean) if q and q.mean is not None else "—",13,GOLD,True,width=right-col[4]-8)
            else:
                self.dash_text(xx,yy+rh*.34,name,13 if not compact else 11,TEXT,True,width=limit)
                self.dash_text(xx,yy+rh*.72,quality,10 if not compact else 9,GOLD if badge=="HQ" else MUTED,width=limit)
                self.dash_text(col[1],yy+rh/2,self.farm_num(row.quantity),12 if not compact else 10,TEXT,width=col[2]-col[1]-5)
                self.dash_text(col[2],yy+rh/2,self.farm_num(row.quantity*q.mean) if q and q.mean is not None else "—",13 if not compact else 10,GOLD,True,width=right-col[2]-5)
            full=(badge+" " if badge else "")+name
            unit_tip=(f"{q.mean:,.1f} Gils/u" if q and q.mean is not None else self.market_label(self.farm_world,row.item,row.quality))
            self.farm_name_boxes.append((full+" | "+quality+" | "+unit_tip,left,yy,right,yy+rh-1))
            self.farm_boxes.append(("compare",(row.item,row.quality,full),left+1,yy,right-1,yy+rh-1))
        if not visible:
            msg=t("dash_empty") if rows else t(self.waiting_token) if self.waiting_token else t("farm_wait")
            c.create_text(left+margin,rowtop+16,text=msg,font=self.dash_font(12),fill=MUTED,anchor="nw",width=max(80,right-left-2*margin))
        self.draw_scrollbar("farm_scroll",right-7,rowtop,bottom-3,len(visible),cap)
        self.hide_tool_fields(active)
        if show_avatar:self.draw_farm_avatar(time.time())
        if compact:
            old=set(c.find_all())
            c.create_rectangle(0,h-37,w,h,fill=BG,outline="")
            self.dash_text(10,h-20,t("dash_history"),11,MUTED,width=w/2-20)
            self.dash_text(w-13,h-20,t("dash_settings"),11,MUTED,False,"e",w/2-20)
            self.window_boxes.extend([("history",8,h-34,w/2,h-4),("settings",w/2,h-34,w-8,h-4)])
            for ident in set(c.find_all())-old:c.addtag_withtag("fixed_footer",ident)
        else:
            self.dash_text(left,h-30,t("farm_click"),11,MUTED,width=(right-left)*.72)
            self.dash_text(right,h-30,t("dash_tax"),11,MUTED,False,"e",(right-left)*.25)
