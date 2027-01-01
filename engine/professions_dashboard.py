"""Native responsive Professions ledger, based on the Obsidian & Champagne Figma frames."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import base64, datetime as dt, struct, time, re
import tkinter as tk
from engine.gathering import JOB_CODES, possible_jobs, sale_plot
from engine.recipes import normalized

def draw_close_glyph(canvas,cx,cy,color):
    """Use a single centered, symmetric close mark in every layout."""
    x,y=round(cx),round(cy)
    canvas.create_line(x-4,y-4,x+4,y+4,fill=color,width=2,capstyle="round")
    canvas.create_line(x-4,y+4,x+4,y-4,fill=color,width=2,capstyle="round")


BG="#101113"; NAV="#141518"; CARD="#181a1d"; LINE="#292c30"; HEAD="#202226"
BUTTON="#24262a"; SELECTED="#302a22"; GOLD="#d9bc85"; TEXT="#f3f0ea"; MUTED="#969ba5"
DASH_I18N={
    "settings_title":("Paramètres","Settings","Einstellungen","設定"),
    "settings_subtitle":("Personnalisez Luciole selon votre façon de jouer.","Make Luciole work the way you play.","Passe Luciole an deine Spielweise an.","プレイスタイルに合わせて設定。"),
    "settings_appearance":("Apparence","Appearance","Darstellung","外観"),
    "settings_opacity_desc":("Ajustez la transparence de la fenêtre.","Adjust window transparency.","Fenstertransparenz einstellen.","ウィンドウの透明度を調整。"),
    "settings_avatar_desc":("Afficher le personnage animé dans les vues compatibles.","Show the animated character in supported views.","Animierte Figur in unterstützten Ansichten anzeigen.","対応画面でキャラクターを表示。"),
    "settings_avatar_style":("Apparence du personnage","Character appearance","Figurendarstellung","キャラクターの外観"),
    "settings_male":("Masculine","Masculine","Männlich","男性"),
    "settings_female":("Féminine","Feminine","Weiblich","女性"),
    "settings_language_desc":("Choisissez la langue de l’interface.","Choose the interface language.","Sprache der Oberfläche wählen.","表示言語を選択。"),
    "settings_combat_options":("Options de combat","Combat options","Kampfoptionen","戦闘設定"),
    "settings_detail_options":("Détail des statistiques","Detailed statistics","Statistikdetails","詳細統計"),
    "settings_data_notice":("Données temporaires uniquement","Temporary data only","Nur temporäre Daten","一時データのみ"),
    "settings_cache_desc":("Libérez de l’espace ou rechargez les données du marché.","Free space or reload market data.","Speicher freigeben oder Marktdaten neu laden.","容量を解放、または市場データを再取得。"),
    "settings_change":("Modifier","Change","Ändern","変更"),
    "settings_shortcut_desc":("Cliquez sur une touche pour modifier son raccourci.","Click a key to change its shortcut.","Taste anklicken, um den Kurzbefehl zu ändern.","キーをクリックして変更。"),
    "settings_update_desc":("Vérifiez les versions disponibles sans installer automatiquement.","Check available versions without automatic installation.","Verfügbare Versionen ohne automatische Installation prüfen.","自動インストールせずバージョンを確認。"),
    "settings_stats_desc":("Choisissez les informations à afficher dans vos combats.","Choose the information shown for combat.","Angezeigte Kampfinformationen auswählen.","戦闘画面の情報を選択。"),
    "settings_update_abbr":("MàJ","Updates","Updates","更新"),
    "settings_stats_abbr":("Stats","Stats","Statistik","統計"),
    "detail_unit":("Prix unitaire","Unit price","Stückpreis","単価"),
    "detail_activity_value":("{units} u. / {sales} ventes","{units} u. / {sales} sales","{units} St. / {sales} Verk.","{units} 個 / {sales} 件"),
    "detail_strong_value":("{n} / 14 jours","{n} / 14 days","{n} / 14 Tage","{n} / 14 日"),
    "detail_median_value":("{n} u./j","{n} u./d","{n} St./T","{n} 個/日"),
    "detail_activity":("Activité · 24 h","Activity · 24 h","Aktivität · 24 h","24時間"),
    "detail_strong":("Jours forts · 14 j","Strong days · 14 d","Starke Tage · 14 T","好調日 · 14日"),
    "detail_median":("Médiane quotidienne","Daily median","Tagesmedian","日別中央値"),
    "detail_demand_rule":("Critère de demande forte","High-demand criterion","Kriterium hohe Nachfrage","高需要の基準"),
    "detail_units_short":("24 h · u./ventes","24 h · u./sales","24 h · St./Verk.","24h · 個/件"),
    "detail_cost_short":("Coût NQ","NQ cost","NQ-Kosten","NQ費用"),
    "detail_sales_short":("Ventes · {q}","Sales · {q}","Verkäufe · {q}","販売 · {q}"),
    "detail_qty":("Qté","Qty","Menge","数量"),
    "catalog_all_recipes":("Toutes les recettes","All recipes","Alle Rezepte","すべてのレシピ"),
    "catalog_all_resources":("Toutes les ressources","All resources","Alle Rohstoffe","すべての素材"),
    "catalog_search_recipe":("Rechercher une recette…","Search recipes…","Rezept suchen…","レシピを検索…"),
    "catalog_search_resource":("Rechercher une ressource…","Search resources…","Rohstoff suchen…","素材を検索…"),
    "catalog_intro":("Explorez les recettes et les ressources par métier.","Explore recipes and resources by profession.","Rezepte und Rohstoffe nach Beruf entdecken.","職業別のレシピと素材を閲覧。"),
    "catalog_search":("Rechercher un métier…","Search professions…","Beruf suchen…","職業を検索…"),
    "catalog_craft":("MÉTIERS D’ARTISANAT","CRAFTING PROFESSIONS","HANDWERKSBERUFE","製作職"),
    "catalog_gather":("MÉTIERS DE RÉCOLTE","GATHERING PROFESSIONS","SAMMELBERUFE","採集職"),
    "catalog_view_recipes":("Voir les recettes","View recipes","Rezepte ansehen","レシピを見る"),
    "catalog_view_resources":("Voir les ressources","View resources","Rohstoffe ansehen","素材を見る"),
    "catalog_count":("{n} métiers","{n} professions","{n} Berufe","{n} 職業"),
    "catalog_choose":("Sélectionnez un métier pour explorer son catalogue.","Select a profession to explore its catalog.","Wähle einen Beruf, um den Katalog zu erkunden.","職業を選択してカタログを閲覧。"),
    "catalog_empty":("Aucun métier correspondant.","No matching professions.","Keine passenden Berufe.","該当する職業なし。"),
    "market_average":("VENTE MOYENNE","AVERAGE SALE","DURCHSCHNITTSVERKAUF","平均販売"),
    "market_best":("MEILLEUR ACHAT","BEST BUY","BESTER KAUF","最安値"),
    "market_sales":("{n} ventes / 7 j","{n} sales / 7 d","{n} Verkäufe / 7 T","{n} 件 / 7 日"),
    "market_history":("Historique des ventes","Sales history","Verkaufsverlauf","販売履歴"),
    "market_worlds":("Comparaison des mondes","World comparison","Weltenvergleich","ワールド比較"),
    "market_jump":("Comparer les {n} mondes","Compare {n} worlds","{n} Welten vergleichen","{n} ワールド比較"),
    "market_tax":("Gils par unité · Prix hors taxes","Gils per unit · Before tax","Gil pro Stück · Ohne Steuern","単価 · 税抜"),
    "market_period":("{q} · 7 jours","{q} · 7 days","{q} · 7 Tage","{q} · 7 日"),
    "market_world_count":("{n} mondes","{n} worlds","{n} Welten","{n} ワールド"),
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

def catalog_job_matches(category,query,label_for):
    q=normalized(query.strip())
    jobs=range(16,19) if category=="gather" else range(8,16)
    return [j for j in jobs if not q or q in normalized(label_for(j)) or q in normalized(JOB_CODES[j])]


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
        elif group=="history":self.history_boxes.append((action,value,x,y,x2,y2))
        elif group=="detail":self.detail_back=(x,y,x2,y2)
        else:self.farm_boxes.append((action,value,x,y,x2,y2))

    def dash_window_controls(self):
        c=self.canvas;w=self.W
        for i,action in enumerate(("close","maximize","minimize")):
            x=w-18-i*28;y=22
            if action=="close":
                draw_close_glyph(c,x,21,MUTED)
            elif action=="minimize":c.create_line(x-4,y+3,x+4,y+3,fill=MUTED)
            else:
                c.create_rectangle(x-4,y-4,x+4,y+4,outline=MUTED)
                if self.maximized:c.create_line(x-6,y-6,x+2,y-6,x+2,y-4,fill=MUTED)
            self.window_boxes.append((action,x-12,7,x+12,35))
        return w-88

    def dash_choose_job(self):
        menu=tk.Menu(self.root,tearoff=False,bg=CARD,fg=TEXT,activebackground=SELECTED,activeforeground=GOLD)
        def select(job):
            self.moogle_click();self.dash_job_filter=job;self.farm_scroll=0;self.draw()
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
        if self.waiting_token and getattr(self,"wait_sprite_origin",None) is not None:self.wait_sprite_origin=(self.wait_sprite_origin[0]+offset,self.wait_sprite_origin[1])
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

    def dash_is_catalogue(self):
        return (self.mode==6 and self.recipe_open and self.recipe_job is None and self.recipe_id is None
                and not self.farm_tool and not self.farm_recipe_purpose and not self.farm_compare
                and not self.settings_open and not self.history_open)

    def catalog_search_field(self,x,y,w,h,active):
        key="catalog_search";new=key not in self.tool_fields
        self.tool_field(key,"",x,y,w,active,height=h,font_size=10)
        entry,var=self.tool_fields[key]
        entry.configure(bg=CARD,fg=MUTED if getattr(self,"catalog_placeholder",False) else TEXT,insertbackground=TEXT,justify="left",font=self.dash_font(12))
        if new:
            self.catalog_placeholder=False
            def focus(_e):
                if self.catalog_placeholder:self.catalog_placeholder=False;var.set("");entry.configure(fg=TEXT)
            entry.bind("<FocusIn>",focus,add="+")
            def change(_e):
                self.catalog_placeholder=False;self.farm_scroll=0;self.nextdraw=0
            entry.bind("<KeyRelease>",change,add="+")
        if (not var.get() or getattr(self,"catalog_placeholder",False)) and self.root.focus_get()!=entry:
            self.catalog_placeholder=True
            if var.get()!=self.t("catalog_search"):var.set(self.t("catalog_search"))
            entry.configure(fg=MUTED)

    def draw_catalogue_root(self,compact):
        """Job cards on both catalogue categories; existing recipe/ingredient views are untouched."""
        w=self.W;h=self.H;t=self.t;wide=getattr(self,"shell_content_offset",0)>=200
        small=not getattr(self,"shell_content_offset",0)
        left=10 if small else 12;right=w-(10 if small else 12);span=right-left
        active=set()
        gather=self.recipe_category=="gather"
        world_id=self.market.worlds.get(self.farm_world)
        dc=next((k for k,ids in self.market.centers.items() if world_id is not None and world_id in ids),"")
        world=self.farm_world+(" · "+dc if dc else "") if self.farm_world else t("farm_pick_world")
        if small:
            self.dash_text(left,46,"‹ "+t("tab_farm")+" / "+t("recipe_library"),12,TEXT,True,width=span-80)
            self.breadcrumb_boxes.append(("farm_home",left,36,right-72,56))
            self.dash_button(right-66,36,right,59,self.tool_t("home"),"farm_home",active=True,size=11)
            self.dash_text(left,66,world,10,MUTED,width=span)
            self.farm_boxes.append(("world",None,left,57,right,75))
            tabs_y=79;tabs_h=26
        else:
            self.dash_text(left,49,t("tab_farm")+" / "+t("recipe_library"),12,MUTED,width=span-170)
            self.breadcrumb_boxes.append(("farm_home",left,39,left+max(80,self.dash_font(12).measure(t("tab_farm"))),59))
            self.dash_text(right,47,world,12,MUTED,anchor="e",width=160)
            self.farm_boxes.append(("world",None,right-164,35,right,56))
            self.dash_text(left,78,t("recipe_library"),34 if wide else 26,TEXT,True,width=span-190)
            self.dash_text(left,110,t("catalog_intro"),13 if wide else 12,MUTED,width=span)
            self.dash_button(right-162,62,right-84,94,self.tool_t("home"),"farm_home",active=True)
            self.dash_button(right-78,62,right,94,t("back"),"recipe_back")
            tabs_y=137;tabs_h=34
        tab_w=(span-6)/2 if small else min(132,(span-12)/3)
        for i,(category,token) in enumerate((("craft","recipe_catalog"),("gather","recipe_resources"))):
            x=left+i*(tab_w+6)
            self.dash_button(x,tabs_y,x+tab_w,tabs_y+tabs_h,t(token),"recipe_category",category,active=self.recipe_category==category,size=12)
        search_y=tabs_y+tabs_h+7 if small else tabs_y
        search_w=span if small else min(260 if wide else 210,span-2*(tab_w+6)-8)
        search_x=left if small else right-search_w
        search_h=25 if small else tabs_h
        self.surface(search_x,search_y,search_x+search_w,search_y+search_h,CARD,outline=LINE,radius=6)
        self.catalog_search_field(search_x+8,search_y+3,search_w-16,search_h-6,active)
        query="" if getattr(self,"catalog_placeholder",False) else self.tool_get("catalog_search","")
        jobs=catalog_job_matches(self.recipe_category,query,lambda j:t("recipe_job_"+str(j)))
        section_y=search_y+search_h+11 if small else tabs_y+tabs_h+16
        self.dash_text(left,section_y,t("catalog_gather" if gather else "catalog_craft"),10,GOLD,True,width=span-65)
        self.dash_text(right,section_y,t("catalog_count",n=len(jobs)),10,MUTED,anchor="e",width=65)
        cols=4 if wide else 2;gap=10 if wide else 8 if not small else 5
        cw=(span-(cols-1)*gap)/cols
        rh=142 if wide else 86 if not small else 31
        rowtop=section_y+19 if not small else section_y+10
        if not wide and not small:
            # At the smallest medium window all cards must fit above the shared footer.
            rh=min(rh,max(48,(h-40-rowtop-3*gap)/4))
        for i,j in enumerate(jobs):
            xx=left+(i%cols)*(cw+gap);yy=rowtop+(i//cols)*(rh+gap)
            self.surface(xx,yy,xx+cw,yy+rh,CARD,outline=LINE,radius=8 if not small else 5)
            name=t("recipe_job_"+str(j))
            icon=46 if wide else min(38,int(rh-12)) if not small else 20
            ix=xx+14 if not small else xx+5;iy=yy+14 if wide else yy+(rh-icon)/2
            self.surface(ix,iy,ix+icon,iy+icon,SELECTED,radius=7 if not small else 4)
            # Use the same real job-icon cache as the rest of Luciole. No text acronym.
            if not self.image_icon("job",JOB_CODES[j],ix+icon/2,iy+icon/2,icon-4):
                if ("job",JOB_CODES[j]) in self.icons.pending:self.draw_loader(ix+icon/2,iy+icon/2,4 if small else 7)
            label_x=xx+14 if wide else ix+icon+8
            title_y=yy+89 if wide else yy+rh*.36 if not small else yy+rh/2
            self.dash_text(label_x,title_y,name,18 if wide else 14 if not small else 11,TEXT,True,width=xx+cw-label_x-16)
            if not small:
                self.dash_text(label_x,yy+114 if wide else yy+rh*.69,t("catalog_view_resources" if gather else "catalog_view_recipes"),11,MUTED,width=xx+cw-label_x-16)
            self.dash_text(xx+cw-12,yy+rh-27 if wide else yy+rh/2,"›",16 if not small else 12,GOLD,False,"center")
            self.farm_boxes.append(("recipe_job",j,xx,yy,xx+cw,yy+rh))
            self.farm_name_boxes.append((name,xx,yy,xx+cw,yy+rh))
        if not jobs:self.dash_text(left,rowtop+18,t("catalog_empty"),12,MUTED,width=span)
        end=rowtop+((len(jobs)+cols-1)//cols)*(rh+gap)
        if not small and h-56>end:self.dash_text(left,h-54,t("catalog_choose"),12,MUTED,width=span)
        self.hide_tool_fields(active)
        self.draw_footer(small)

    def dash_detail_card(self,x,y,w,h,label,value,color=GOLD,compact=False):
        self.surface(x,y,x+w,y+h,"#20242a",radius=7)
        pad=6 if compact else 13
        self.dash_text(x+pad,y+(10 if compact else 16),label,10 if compact else 12,MUTED,width=w-2*pad)
        font=14 if compact else 24
        while font>10 and self.dash_font(font,True).measure(value)>w-2*pad:font-=1
        self.dash_text(x+pad,y+(h*.67 if compact else h*.57),value,font,color,True,width=w-2*pad)
        self.farm_name_boxes.append((label+" : "+value,x,y,x+w,y+h))

    def dash_detail_chart(self,item,quality,quote,untradeable,top,height,compact=False):
        """Draw real unit sale samples, not the mockup's illustrative SVG."""
        c=self.canvas;left=10 if compact else 12;right=self.W-left;span=right-left;t=self.t
        world=self.farm_world
        visible=getattr(self,"farm_chart_visible",True)
        self.surface(left,top,right,top+height,"#191c20",radius=8)
        title=t("detail_sales_short",q=quality) if compact else t("sales_header",world=world or "—",q=quality)
        self.dash_text(left+10,top+12 if compact else top+18,title,11 if compact else 14,GOLD,True,width=span-(80 if compact else 220))
        toggle=("−" if visible else "+") if compact else t("sales_chart")+(" −" if visible else " +")
        bw=24 if compact else 86
        self.dash_button(right-bw-7,top+4,right-5,top+(23 if compact else 30),toggle,"chart_toggle",size=10 if compact else 11)
        if not visible:return
        samples=getattr(quote,"sales",()) if quote else ()
        if not samples:
            loading=bool(not untradeable and world and quote is None and self.market.status(world,item,quality)=="...")
            message=t("market_untradeable") if untradeable else t("farm_pick_world") if not world else t("sales_loading" if loading else "sales_none" if quote else "sales_unavailable")
            self.dash_text((left+right)/2,top+height*.70,message,10 if compact else 12,MUTED,anchor="center",width=span-16)
            if loading:self.draw_loader((left+right)/2,top+height*.48,5)
            return
        count=t("sales_count",n=len(samples))
        if getattr(quote,"upload_time",0) and time.time()-quote.upload_time/1000>2*86400:count+=" · "+t("sales_stale")
        self.dash_text(right-bw-12,top+(12 if compact else 18),count,9 if compact else 11,MUTED,anchor="e",width=span*.43)
        x1=left+(38 if compact else 58);x2=right-(10 if compact else 18)
        y1=top+(30 if compact else 45);y2=top+height-(20 if compact else 38)
        points,domain=sale_plot(samples,x1,y1,x2,y2)
        if not points:return
        lo,hi=domain
        for frac in (0,.5,1):
            yy=y2-(y2-y1)*frac;v=lo+(hi-lo)*frac
            c.create_line(x1,yy,x2,yy,fill="#30343a")
            self.dash_text(x1-5,yy,self.brief_stat(v),9 if compact else 11,MUTED,anchor="e",width=x1-left-8)
        color=GOLD if quality=="HQ" else "#8bbcf3"
        if len(points)>1:c.create_line(*[v for point in points for v in point[:2]],fill=color,width=2,joinstyle="round",capstyle="round")
        for px,py,*_ in points:
            c.create_oval(px-2,py-2,px+2,py+2,fill=color,outline="")
        self.sale_points.extend(points)
        stamp=lambda v:dt.datetime.fromtimestamp(v).strftime("%d/%m %H:%M")
        self.dash_text(x1,y2+12,stamp(samples[0][0]),9 if compact else 10,MUTED,width=(x2-x1)/2-5)
        self.dash_text(x2,y2+12,stamp(samples[-1][0]),9 if compact else 10,MUTED,anchor="e",width=(x2-x1)/2-5)
        if not compact:self.dash_text(left+14,top+height-12,t("detail_unit")+" · Gils",10,MUTED)

    def draw_market_dashboard(self):
        """Responsive item market, with live quotes and clickable world history."""
        c=self.canvas;w=self.W;h=self.H;t=self.t
        variant=dashboard_variant(w,self._physical_h);wide=variant=="wide";compact=variant=="compact"
        left=10 if compact else (256 if wide else 84);right=w-(10 if compact else 24)
        span=right-left;size=11 if compact else 13
        item,quality,old_name=self.farm_compare
        name=self.farm_item_label(item,re.sub(r"^(?:HQ|NQ|COL\s*\?)\s+","",old_name))
        if not compact:
            self.dash_sidebar(variant,224 if wide else 64)
            self.dash_window_controls()
        else:
            c.create_rectangle(0,0,w,36,fill=BG,outline="")
            self.dash_logo(23,18,24);self.dash_text(42,19,"Luciole",18,GOLD,True)
            self.dash_window_controls();c.addtag_withtag("fixed_header","all")
        wid=self.market.worlds.get(self.farm_world)
        dc=next((n for n,ids in self.market.centers.items() if wid is not None and wid in ids),"")
        world=self.farm_world+(" · "+dc if dc else "") if self.farm_world else t("farm_pick_world")
        trail=self.farm_trail();y=44 if compact else 47;x=left
        # Keep every breadcrumb parent accessible, including recipe/ingredient paths.
        path_right=right-(70 if compact else 150)
        for label,action in trail[:-1]:
            bw=min(max(36,self.dash_font(11).measure(label)+12),max(36,path_right-left))
            if x+bw>path_right and x>left:x=left;y+=22
            self.dash_text(x+4,y,label,11,MUTED,width=bw-8)
            if action:self.breadcrumb_boxes.append((action,x,y-10,x+bw,y+10))
            x+=bw+8;self.dash_text(x-4,y,"›",11,MUTED,anchor="center")
        self.dash_text(x+4,y,name,11,GOLD,width=max(0,path_right-x-4))
        self.dash_button(right-66,y-12,right,y+12,self.tool_t("home"),"farm_home",active=True,size=11) if compact else None
        if not compact:
            self.dash_text(right,y,world,12,MUTED,anchor="e",width=140)
            self.farm_boxes.append(("world",None,right-145,y-12,right,y+12))
        title_y=y+30
        action_width=72 if compact else 172
        icon=24 if compact else 32
        self.image_icon("item",item,left+icon/2,title_y,icon)
        self.dash_text(left+icon+7,title_y,name,16 if compact else 32 if wide else 24,TEXT,True,width=span-icon-12-(0 if compact else action_width))
        self.farm_name_boxes.append((name,left,title_y-13,right-(0 if compact else action_width),title_y+13))
        if not compact:
            self.dash_button(right-162,title_y-16,right-84,title_y+16,self.tool_t("home"),"farm_home",active=True)
            self.dash_button(right-78,title_y-16,right,title_y+16,t("back"),"back")
        meta_y=title_y+22
        if quality in ("NQ","HQ"):
            self.dash_button(left,meta_y-9,left+29,meta_y+9,quality,"chart_quality",active=quality=="HQ",size=10)
        else:self.dash_text(left,meta_y,quality,11,GOLD,True)
        self.dash_text(left+32,meta_y,("· "+world) if compact else "· "+t("market_tax"),11,GOLD,width=span-36-(60 if compact else 0))
        if compact:
            self.farm_boxes.append(("world",None,left+30,meta_y-10,right-65,meta_y+10))
            self.dash_button(right-56,meta_y-10,right,meta_y+10,t("back"),"back",size=10)
        self.market.catalog()
        base=self.market.request(self.farm_world,item,quality)
        worlds=self.market.other_worlds(self.farm_world)
        quotes=[(n,self.market.request(n,item,quality)) for n in worlds]
        quotes.sort(key=lambda z:(z[1].ask if z[1] and z[1].ask is not None else float("inf"),z[0]))
        best=next(((n,q) for n,q in quotes if q and q.ask is not None),None)
        fmt=lambda v:self.farm_num(v) if v is not None else "—"
        money=lambda v:fmt(v)+(" Gils" if v is not None else "")
        def diff(q):return base.mean-q.ask if base and base.mean is not None and q and q.ask is not None else None
        def gap_color(v):return "#e49a96" if v is not None and v<0 else "#9bcfa9" if v is not None and v>0 else MUTED
        def value_card(x,yy,cw,ch,label,value,sub,gold=False,subcolor=MUTED):
            self.surface(x,yy,x+cw,yy+ch,CARD,radius=10)
            self.dash_text(x+12,yy+12,label,10,MUTED,True,width=cw-24)
            font=23 if compact else 25
            while font>12 and self.dash_font(font,True).measure(value)>cw-24:font-=1
            self.dash_text(x+12,yy+ch*.50,value,font,GOLD if gold else TEXT,True,width=cw-24)
            self.dash_text(x+12,yy+ch-10,sub,10,subcolor,width=cw-24)
        top=meta_y+(10 if compact else 14)
        mean=base.mean if base else None
        sale_sub=t("market_sales",n=base.sample) if base else self.market_label(self.farm_world,item,quality)
        if base and base.upload_time and time.time()-base.upload_time/1000>2*86400:sale_sub+=" · "+t("sales_stale")
        best_label=t("market_best")+(" · "+best[0].upper() if best else "")
        best_gap=diff(best[1]) if best else None
        best_sub=t("farm_margin")+" : "+money(best_gap)
        if compact:
            value_card(left,top,span,60,t("market_average"),money(mean),sale_sub,True)
            top+=66
            self.surface(left,top,right,top+44,CARD,radius=9)
            self.dash_text(left+10,top+11,best_label,10,MUTED,width=span-20)
            self.dash_text(left+10,top+29,money(best[1].ask if best else None),15,TEXT,True,width=span*.53-12)
            self.dash_text(right-10,top+29,money(best_gap),12,gap_color(best_gap),True,"e",span*.47-12)
            top+=49
            chart_h=145
        else:
            cw=(span-16)/2
            value_card(left,top,cw,80,t("market_average")+" · "+self.farm_world.upper(),money(mean),sale_sub,True)
            value_card(left+cw+16,top,cw,80,best_label,money(best[1].ask if best else None),best_sub,subcolor=gap_color(best_gap))
            top+=94;chart_h=220 if wide else 140
            # At the smallest desktop height preserve the table header and usable rows.
            chart_h=min(chart_h,max(105,h-top-178))
        chart_top=top+(30 if compact else 0)
        self.market_chart_top=chart_top
        table_top=chart_top+chart_h+14
        if compact:self.dash_button(left,top,right,top+24,t("market_jump",n=len(worlds)),"market_jump",table_top-43,size=12)
        chart_world=getattr(self,"farm_chart_world",None) or self.farm_world
        chart_quote=base if chart_world==self.farm_world else self.market.request(chart_world,item,quality)
        self.surface(left,chart_top,right,chart_top+chart_h,CARD,radius=10)
        self.dash_text(left+14,chart_top+19,t("market_history"),15 if not compact else 13,TEXT,True,width=span*.62-12)
        self.dash_text(right-14,chart_top+19,chart_world+" · "+t("market_period",q=quality),10,MUTED,anchor="e",width=span*.38-10)
        samples=getattr(chart_quote,"sales",()) if chart_quote else ()
        x1=left+54;x2=right-18;y1=chart_top+42;y2=chart_top+chart_h-25
        if samples:
            points,domain=sale_plot(samples,x1,y1,x2,y2)
            if points:
                lo,hi=domain
                for frac in (0,.5,1):
                    yy=y2-(y2-y1)*frac;c.create_line(x1,yy,x2,yy,fill=LINE)
                    self.dash_text(x1-5,yy,self.brief_stat(lo+(hi-lo)*frac),10,MUTED,anchor="e",width=43)
                color=GOLD if quality=="HQ" else "#8bbcf3"
                coords=[v for point in points for v in point[:2]]
                if len(points)>1:
                    c.create_polygon(points[0][0],y2,*coords,points[-1][0],y2,fill="#302a22" if quality=="HQ" else "#222d39",outline="")
                    c.create_line(*coords,fill=color,width=2,joinstyle="round")
                else:
                    px,py=points[0][:2];c.create_oval(px-3,py-3,px+3,py+3,fill=color,outline="")
                self.sale_points.extend(points)
                fmtdate=lambda stamp:dt.datetime.fromtimestamp(stamp).strftime("%d/%m · %H:%M")
                self.dash_text(x1,y2+14,fmtdate(samples[0][0]),9,MUTED,width=(x2-x1)/2-5)
                self.dash_text(x2,y2+14,fmtdate(samples[-1][0]),9,MUTED,anchor="e",width=(x2-x1)/2-5)
        else:
            loading=bool(chart_world and self.market.status(chart_world,item,quality)=="...")
            message=t("market_untradeable") if quality=="COL" else t("sales_loading" if loading else "sales_none" if chart_quote else "sales_unavailable")
            self.dash_text((left+right)/2,(y1+y2)/2,message,11,MUTED,anchor="center",width=span-24)
            if loading:self.draw_loader((left+right)/2,(y1+y2)/2+16,5)
        # World rows select that world's graph while the offset remains relative to the home world.
        step=39 if wide else 25 if not compact else 36
        available=h-41-table_top
        cap=len(quotes) if compact else max(1,int((available-65)/step))
        self.farm_scroll=max(0,min(self.farm_scroll,max(0,len(quotes)-cap)))
        visible=quotes[self.farm_scroll:self.farm_scroll+cap]
        table_bottom=table_top+max(80,65+step*len(visible))
        self.surface(left,table_top,right,table_bottom,CARD,radius=10)
        self.dash_text(left+14,table_top+20,t("market_worlds"),16 if not compact else 13,TEXT,True,width=span*.68-14)
        self.dash_text(right-14,table_top+20,(dc+" · " if dc else "")+t("market_world_count",n=len(worlds)),10,MUTED,anchor="e",width=span*.32-8)
        cols=(left+14,left+span*.43,left+span*.65,right-14)
        widths=(span*.38-14,span*.21-8,span*.22-8,span*.18-8)
        labels=(t("farm_world"),t("farm_buy"),t("farm_sell"),t("farm_margin"))
        if compact:labels=(labels[0],labels[1].split(" ")[0],labels[2],labels[3].split(" ")[0])
        for j,label in enumerate(labels):
            self.dash_text(cols[j],table_top+46,label.upper(),9 if compact else 10,MUTED,True,"w" if j==0 else "e",widths[j])
        for i,(n,q) in enumerate(visible):
            yy=table_top+58+i*step;home=n==self.farm_world;selected=n==chart_world
            if home or selected:self.surface(left+5,yy,right-5,yy+step-2,SELECTED if home else BUTTON,radius=5)
            delta=diff(q);vals=(n,fmt(q.ask) if q else self.market_label(n,item,quality),fmt(q.mean)+(f" ({q.sample})" if q and q.mean is not None else "") if q else "—",fmt(delta))
            for j,val in enumerate(vals):
                color=gap_color(delta) if j==3 else GOLD if home or selected else TEXT if j==0 else MUTED
                self.dash_text(cols[j],yy+step/2,val,10 if compact else 13 if wide else 11,color,j==0,"w" if j==0 else "e",widths[j])
            self.farm_boxes.append(("chart_world",n,left+5,yy,right-5,yy+step-2))
        if not compact:self.draw_scrollbar("farm_scroll",right-7,table_top+58,table_bottom-4,len(quotes),cap)
        if compact:self.draw_footer(True)
        else:
            # Keep the shared sidebar visible all the way down, including Settings.
            offset=left-12;self.shell_content_offset=offset;self.shell_view_width=w-offset
            previous=set(c.find_all());self.W=w-offset
            try:self.draw_footer(False)
            finally:self.W=w
            for ident in set(c.find_all())-previous:c.move(ident,offset,0)
            self.credit_boxes=[(url,x1+offset,y1,x2+offset,y2) for url,x1,y1,x2,y2 in self.credit_boxes]
            if self.preview:self.root.geometry(f"{w}x{self._physical_h}")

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
        show_avatar=self.farm_avatar_visible()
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
            if not rows:
                self.draw_wait_panel(left+8,rowtop+4,right-8,bottom-4,self.waiting_token or "farm_wait",small=compact or not wide)
            else:
                c.create_text((left+right)/2,(rowtop+bottom)/2,text=t("dash_empty"),font=self.dash_font(12),fill=MUTED,anchor="center",width=max(80,right-left-2*margin))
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
