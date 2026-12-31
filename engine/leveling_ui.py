# SPDX-License-Identifier: GPL-3.0-only
from .leveling import recommended,JOBS,load,level_cap
from .recipes import Catalog,ResourceCatalog
from .decoder import JOBS as JOB_CODES

LEVEL_I18N={
"tab_leveling":("Progression","Leveling","Leveln","レベル上げ"),
"mode_LEVELING":("Progression","Leveling","Leveln","レベル上げ"),
"lv_auto":("Auto","Auto","Auto","自動"),
"lv_follow":("Suivre","Follow","Folgen","追従"),
"lv_job":("Job actif","Current job","Aktueller Job","現在のジョブ"),
"lv_level":("Niveau","Level","Stufe","レベル"),
"lv_manual":("Niveau manuel","Manual level","Manuelle Stufe","手動レベル"),
"lv_unknown":("Indique ton job et ton niveau.","Enter your job and level.","Job und Stufe eingeben.","ジョブとレベルを入力"),
"lv_note":("Selon niveau ; accès et équipement à vérifier.","Level-based; verify unlocks and gear.","Zugang und Ausrüstung prüfen.","解放・装備を確認"),
"lv_cap":("Vous avez atteint le niveau maximum !","You have reached the maximum level!","Du hast die Maximalstufe erreicht!","最大レベルに到達しました！"),
"lv_cap_detail":("Niveau {n} · Plus de progression XP pour ce job.","Level {n} · No more XP progression for this job.","Stufe {n} · Keine weiteren EP für diesen Job.","レベル{n}・経験値上限"),
"lv_missing":("Données de combat absentes : relance Setup.","Combat catalog missing: run Setup again.","Kampfkatalog fehlt: Setup starten.","戦闘データなし：Setup"),
"lv_ilvl":("iLvl min. {v}","Min iLvl {v}","Min. iLvl {v}","必要IL {v}"),
"lv_open":("Ouvrir la fiche ›","Open detail ›","Details öffnen ›","詳細を見る ›"),
}
def add(kind,fr,en,de,ja):LEVEL_I18N["lv_"+kind]=(fr,en,de,ja)
add("job_quests","Quêtes épopée / job","MSQ / job quests","Hauptszenario / Jobquests","メイン・ジョブクエスト")
add("roulette_leveling","Mission aléatoire : gain de niveaux","Duty Roulette: Leveling","Zufallsinhalt: Stufensteigerung","コンテンツルーレット：レベリング")
add("roulette_alliance","Mission aléatoire : alliance","Duty Roulette: Alliance Raid","Zufallsinhalt: Allianz-Raid","アライアンスレイド")
add("roulette_trial","Mission aléatoire : défis","Duty Roulette: Trials","Zufallsinhalt: Prüfungen","討伐・討滅戦")
add("roulette_msq","Mission aléatoire : épopée","Duty Roulette: Main Scenario","Zufallsinhalt: Hauptszenario","メインクエスト")
add("roulette_raid","Mission aléatoire : raids normaux","Duty Roulette: Normal Raids","Zufallsinhalt: normale Raids","ノーマルレイド")
add("daily","Bonus quotidien si déverrouillé","Daily bonus if unlocked","Tagesbonus falls freigeschaltet","解放済みなら日次ボーナス")
add("fate_general","ALÉA / objectifs du bestiaire","FATEs / hunting log objectives","FATEs / Jagdaufträge","FATE・討伐手帳")
add("fate_queue","ALÉA pendant l'attente de groupe","FATEs while queued","FATEs während der Wartezeit","待ち時間にFATE")
add("dungeon","Donjon XP","Leveling dungeon","Level-Dungeon","レベリングダンジョン")
add("alliance","Raid alliance","Alliance raid","Allianz-Raid","アライアンスレイド")
add("raid","Raid normal","Normal raid","Normaler Raid","ノーマルレイド")
add("trial","Défi normal","Normal trial","Normale Prüfung","討伐・討滅戦")
add("hunt","Bestiaire · si non réalisé","Hunting log · if incomplete","Jagdauftrag · falls offen","討伐手帳（未達成）")
add("fate_zone","Zone d’ALÉA (niveaux indicatifs)","FATE zone (approx. levels)","FATE-Gebiet","FATEエリア")
add("daily_hunts","Contrats de chasse à ton niveau","Level-appropriate daily hunts","Jagdbretter deiner Stufe","モブハント")
add("fate","ALÉA · disponibilité variable","FATE · availability varies","FATE · Verfügbarkeit variiert","FATE（発生状況次第）")
add("blue","Mage bleu : monstres en extérieur","Blue Mage: overworld enemies","Blaumagier: Gegner in freier Wildbahn","青魔道士：フィールドの敵")
add("supply","Ravitaillement de grande compagnie","Grand Company supply/provisioning","Staatliche Gesellschaft: Nachschub","軍需品・補給品調達")
add("craft_leves","Mandats d'artisanat","Crafting leves","Handwerksfreibriefe","製作リーヴ")
add("gather_leves","Mandats de récolte","Gathering leves","Sammlerfreibriefe","採集リーヴ")
add("custom","Livraisons spéciales · hebdomadaire","Custom deliveries · weekly","Wunschlieferungen · wöchentlich","お得意様取引・週制限")
add("collectables","Rendre les objets collectionnables","Turn in collectables","Sammlerstücke abgeben","収集品納品")
add("gather_collectables","Récolter et rendre les collectionnables","Gather and turn in collectables","Sammlerstücke sammeln und abgeben","収集品採集・納品")
add("ocean","Pêche en mer · si débloquée","Ocean fishing · if unlocked","Hochseefischen · falls freigeschaltet","オーシャンフィッシング")
add("recipe","Recette de ton niveau","Level-appropriate recipe","Passendes Rezept","適正レベルのレシピ")
add("collectable_recipe","Collectionnable · vérifier le comptoir","Collectable · check exchange","Sammlerstück · Abgabe prüfen","収集品・納品確認")
add("resource","Ressource de ton niveau","Level-appropriate resource","Passender Rohstoff","適正レベルの素材")

class LevelingUI:
    def init_leveling(self):
        self.lv_job_override=None;self.lv_manual_level=False;self.lv_context=None;self.lv_category=None;self.lv_scroll=0;self.lv_cache_key=None;self.lv_rows=[]
    def lv_t(self,k,**kwargs):return self.t("lv_"+k,**kwargs)
    def lv_button(self,x,y,x2,label,action,value=None):
        bh=30 if self.desktop_type_boost() else 22
        self.surface(x,y,x2,y+bh,self.CARD,radius=5)
        self.text((x+x2)/2,y+bh/2,self.fit(label,x2-x-5,8,True),self.TEXT,8,True,"center")
        self.farm_boxes.append(("lv_"+action,value,x,y,x2,y+bh))
    def lv_current(self):
        a=self.reader.avatar
        observed=a.job if a.job in JOBS and getattr(self.reader,"job_confirmed",False) else None
        return observed
    def lv_action(self,action,value):
        if action=="lv_category":
            self.lv_category=value
        elif action=="lv_job_select":
            if value not in JOBS:return
            if value==self.lv_current():
                self.lv_job_override=None;self.lv_manual_level=False;self.lv_context=None
            else:
                self.lv_job_override=value;self.lv_manual_level=True;self.tool_set("lv_level","")
            self.lv_scroll=0
        elif action=="lv_auto":
            self.lv_job_override=None;self.lv_manual_level=False;self.lv_context=None;self.lv_category=None;self.lv_scroll=0;self.tool_set("lv_level","")
        elif action=="lv_level":
            self.lv_manual_level=not self.lv_manual_level
            self.lv_scroll=0
        elif action=="lv_recipe":
            job,ident=value
            self.mode=6;self.reset_farm_navigation();self.recipe_open=True;self.farm_from_leveling=True
            self.recipe_category="craft" if job<16 else "gather"
            self.recipe_job=job;self.recipe_id=ident;self.recipe_quality="NQ";self.recipe_query="";self.farm_scroll=0
            self.farm_chart_visible=True;self.farm_chart_world=None;self.market.catalog()
        self.draw()
    def draw_leveling(self,compact):
        w=self.W;h=self.H-self.footer_extra();observed=self.lv_current();job=self.lv_job_override or observed
        a=self.reader.avatar;observed_level=getattr(a,"level",None) if observed==job else None
        context=(job,observed)
        if self.lv_context!=context:
            if self.lv_job_override is None:
                self.lv_manual_level=False;self.tool_set("lv_level",observed_level or "")
                self.lv_category="farm" if job in range(8,19) else "combat"
            self.lv_context=context;self.lv_scroll=0
        category=self.lv_category or ("farm" if job in range(8,19) else "combat")
        self.text(12,77,self.fit(self.leveling_job_name(job) if job else self.lv_t("unknown"),w-24,10,True),self.WARM,10,True)
        for i,k in enumerate(("combat","farm")):
            group_width=min(210,(w-24)/2);x1=12+i*group_width;x2=x1+group_width-3
            self.surface(x1,87,x2,110,self.SELECTED if category==k else self.CARD,outline=self.GOLD if category==k else self.LINE,radius=5)
            self.text((x1+x2)/2,98,self.t("tab_"+k),self.WARM if category==k else self.MUTED,9,True,"center")
            self.farm_boxes.append(("lv_category",k,x1,87,x2,110))
        ids=[j for j in JOBS if (j in range(8,19))==(category=="farm")]
        # Keep job icons in recognizable groups; starter classes follow jobs.
        if category=="combat":
            main=[19,21,32,37,24,28,33,40,20,22,30,34,39,41,23,31,38,25,27,35,42,36]
            ids=[j for j in main if j in ids]+[j for j in ids if j not in main]
        dense=h<390;gap=3
        cols=len(ids) if category=="farm" else min(len(ids),max(11,int((w-24+gap)/(25 if dense else 31))))
        cell=min(38,(w-24-(cols-1)*gap)/cols);ih=22 if dense else 28
        for i,j in enumerate(ids):
            x=12+(i%cols)*(cell+gap);y=116+(i//cols)*(ih+3);picked=j==job
            self.surface(x,y,x+cell,y+ih,self.SELECTED if picked else self.CARD,outline=self.GOLD if picked else self.LINE,radius=4)
            code=JOB_CODES[j]
            if not self.image_icon("job",code,x+cell/2,y+ih/2,min(24,ih-4,int(cell-3))):
                self.text(x+cell/2,y+ih/2,code,self.GOLD if picked else self.MUTED,7,True,"center")
            self.farm_boxes.append(("lv_job_select",j,x,y,x+cell,y+ih))
        fields_y=116+((len(ids)+cols-1)//cols)*(ih+3)+6
        self.lv_button(12,fields_y,72,self.lv_t("follow"),"auto")
        level_x=min(164,w/2)
        self.text(80,fields_y+12,self.fit(self.lv_t("level"),level_x-79,10,True),self.WARM,10,True)
        active=set()
        if not self.lv_manual_level and observed_level is not None and not self.tool_editing:self.tool_set("lv_level",observed_level)
        elif not self.lv_manual_level and self.tool_get("lv_level",""):self.lv_manual_level=True
        self.tool_field("lv_level",observed_level or "",level_x,fields_y,64 if self.desktop_type_boost() else 52,active,height=32 if self.desktop_type_boost() else 25,font_size=11)
        self.tool_fields["lv_level"][0].bind("<Button-1>",lambda e:(setattr(self,"lv_manual_level",True),self.tool_focus(e.widget)))
        self.lv_button(level_x+(70 if self.desktop_type_boost() else 57),fields_y,min(w-12,level_x+167),self.lv_t("manual" if self.lv_manual_level or observed_level is None else "auto"),"level")
        self.hide_tool_fields(active)
        note_y=fields_y+(43 if self.desktop_type_boost() else 35);list_top=note_y+14
        # Editing the level itself acts as manual mode; when auto mode is on,
        # override using the adjacent mode button so live observations remain true.
        try:level=self.tool_integer("lv_level",0,1,100)
        except ValueError:level=None
        if list_top>h-48:
            self.text(12,min(note_y,h-38),self.fit(self.tool_t("enlarge"),w-24,8),self.MUTED,8);return
        if job and level is not None and level>=level_cap(job):
            self.surface(12,list_top,w-12,min(h-35,list_top+74),self.OWN_BG,outline=self.OWN_BORDER,radius=8)
            self.text(w/2,list_top+17,self.fit(self.lv_t("cap"),w-42,10,True),self.WARM,10,True,"center")
            self.text(w/2,min(list_top+40,h-43),self.fit(self.lv_t("cap_detail",n=level_cap(job)),w-42,8),self.MUTED,8,False,"center")
            return
        self.text(12,note_y,self.fit(self.lv_t("note"),w-24,8),self.MUTED,8)
        if not job or level is None:
            self.text(12,list_top+8,self.fit(self.lv_t("unknown"),w-24,9),self.TEXT,9);return
        if job in range(8,16) and self.recipe_catalog is None:self.recipe_catalog=Catalog()
        if job in (16,17,18) and self.resource_catalog is None:self.resource_catalog=ResourceCatalog()
        territory=getattr(getattr(self.reader,"model",None),"zone",None)
        try:territory=int(territory)
        except (ValueError,TypeError):territory=None
        cache=(job,level,self.language,territory)
        if cache!=self.lv_cache_key:
            self.lv_rows=recommended(job,level,self.language,territory,recipes=self.recipe_catalog,resources=self.resource_catalog)
            self.lv_cache_key=cache;self.lv_scroll=0
        rows=self.lv_rows
        top=list_top;step=self.row_step(49);cap=max(1,(h-31-top)//step)
        self.lv_scroll=min(self.lv_scroll,max(0,len(rows)-cap))
        for i,r in enumerate(rows[self.lv_scroll:self.lv_scroll+cap]):
            y=top+i*step;pad=self.row_pad()
            if y+step>h-29:break
            self.surface(12,y,w-12,y+step-3-pad//2,self.ROW,radius=6)
            label=self.lv_t(r.kind)
            title=r.name or label
            if r.level is not None:self.text(w-19,y+13+pad,f"Lv {r.level}",self.GOLD,8,True,"e")
            self.text(19,y+13+pad,self.fit(title,w-(92 if r.level is not None else 38),9,True),self.TEXT,9,True)
            if r.kind.startswith("roulette"):detail=self.lv_t("daily")
            elif r.kind in ("dungeon","alliance","raid","trial"):detail=label+(" · "+self.lv_t("ilvl",v=r.detail) if r.detail else "")
            elif r.recipe_id is not None:detail=label+" · "+self.lv_t("open")
            else:detail=(label+" · "+r.detail if r.name and r.detail else label if r.name else self.lv_t("note"))
            self.text(19,y+31+pad,self.fit(detail,w-38,8),self.MUTED,8)
            if r.recipe_id is not None:self.farm_boxes.append(("lv_recipe",(job,r.recipe_id),12,y,w-12,y+step-3))
        self.draw_scrollbar("lv_scroll",w-9,top,h-29,len(rows),cap)
