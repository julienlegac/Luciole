# SPDX-License-Identifier: GPL-3.0-only
from .leveling import recommended,JOBS,load,level_cap
from .recipes import Catalog,ResourceCatalog
from .decoder import JOBS as JOB_CODES
from .professions_dashboard import CARD, BUTTON, SELECTED, GOLD, TEXT, MUTED, LINE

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

# Presentation groups preserve every recommendation and every selectable job.
JOB_GROUPS=(("tanks",(19,21,32,37)),("healers",(24,28,33,40)),("melee",(20,22,30,34,39,41)),("ranged",(23,31,38)),("magic",(25,27,35,42,36)),("classes",(1,2,3,4,5,6,7,26,29)))
PROF_GROUPS=(("crafters",tuple(range(8,16))),("gatherers",(16,17,18)))
COMBAT_NAMES_FR=("Gladiateur","Pugiliste","Maraudeur","Maître d'hast","Archer","Élémentaliste","Occultiste")
JOB_FULL_NAMES={
    **dict(zip(range(1,8),zip(COMBAT_NAMES_FR,("Gladiator","Pugilist","Marauder","Lancer","Archer","Conjurer","Thaumaturge")))),
    **dict(zip(range(19,43),zip(
      ("Paladin","Moine","Guerrier","Chevalier dragon","Barde","Mage blanc","Mage noir","Arcaniste","Invocateur","Érudit","Surineur","Ninja","Machiniste","Chevalier noir","Astromancien","Samouraï","Mage rouge","Mage bleu","Pistosabreur","Danseur","Faucheur","Sage","Vipère","Pictomancien"),
      ("Paladin","Monk","Warrior","Dragoon","Bard","White Mage","Black Mage","Arcanist","Summoner","Scholar","Rogue","Ninja","Machinist","Dark Knight","Astrologian","Samurai","Red Mage","Blue Mage","Gunbreaker","Dancer","Reaper","Sage","Viper","Pictomancer")))),
}
for key,fr,en,de,ja in (
    ("title","Votre progression","Your progression","Dein Fortschritt","あなたの進行状況"),
    ("activities","Activités recommandées","Recommended activities","Empfohlene Aktivitäten","おすすめの活動"),
    ("tanks","Tanks","Tanks","Verteidiger","タンク"),
    ("healers","Soigneurs","Healers","Heiler","ヒーラー"),
    ("dps","DPS","DPS","DPS","DPS"),
    ("melee","DPS mêlée","Melee DPS","Nahkampf-DPS","近接DPS"),
    ("ranged","DPS dist. phys.","Physical ranged DPS","Physischer Fern-DPS","物理遠隔DPS"),
    ("magic","DPS magie","Magical ranged DPS","Magischer Fern-DPS","魔法遠隔DPS"),
    ("classes","Classes","Classes","Klassen","クラス"),
    ("all","Tous les jobs","All jobs","Alle Jobs","すべて"),
    ("crafters","Artisanat","Crafting","Handwerk","製作"),
    ("gatherers","Récolte","Gathering","Sammeln","採集"),
    ("tank","Tank","Tank","Verteidiger","タンク"),
    ("healer","Soigneur","Healer","Heiler","ヒーラー"),
    ("pick","Choisir un job","Choose a job","Job wählen","ジョブ選択"),
    ("roulette_group","Missions aléatoires","Duty roulettes","Zufallsinhalte","コンテンツルーレット"),
    ("more_roulette_group","Autres missions aléatoires","Other duty roulettes","Weitere Zufallsinhalte","その他のルーレット"),
    ("dungeon_group","Donjons XP","Leveling dungeons","Stufen-Dungeons","レベリングダンジョン"),
    ("fate_group","Zones d’ALÉA","FATE zones","FATE-Gebiete","FATEエリア"),
    ("hunt_group","Bestiaire","Hunting log","Jagdaufträge","討伐手帳"),
    ("duty_group","Raids et défis","Raids and trials","Raids und Prüfungen","レイド・討滅戦"),
    ("collect_group","Collectionnables","Collectables","Sammlerstücke","収集品"),
    ("recipe_group","Recettes conseillées","Suggested recipes","Empfohlene Rezepte","おすすめレシピ"),
    ("resource_group","Ressources conseillées","Suggested resources","Empfohlene Rohstoffe","おすすめ素材"),
    ("other_group","Autres activités","Other activities","Weitere Aktivitäten","その他の活動"),
    ("fate_range","Niveaux indicatifs","Approximate levels","Ungefähre Stufen","目安レベル"),
    ("roulette_leveling_short","Gain de niveaux","Leveling","Stufensteigerung","レベリング"),
    ("roulette_alliance_short","Alliance","Alliance","Allianz","アライアンス"),
    ("roulette_trial_short","Défis","Trials","Prüfungen","討滅戦"),
    ("roulette_msq_short","Épopée","Main scenario","Hauptszenario","メインクエスト"),
    ("roulette_raid_short","Raids normaux","Normal raids","Normale Raids","ノーマルレイド"),
):add(key,fr,en,de,ja)

def activity_sections(rows):
    buckets={k:[] for k in ("roulette_group","dungeon_group","fate_group","hunt_group","duty_group","collect_group","recipe_group","resource_group","more_roulette_group","other_group")}
    for row in rows:
        kind=row.kind
        group=("roulette_group" if kind in ("roulette_leveling","roulette_alliance") else "more_roulette_group" if kind.startswith("roulette") else
            "dungeon_group" if kind=="dungeon" else "fate_group" if kind.startswith("fate") else
            "hunt_group" if kind=="hunt" else "duty_group" if kind in ("alliance","raid","trial") else
            "collect_group" if "collectable" in kind else "recipe_group" if kind=="recipe" else
            "resource_group" if kind=="resource" else "other_group")
        buckets[group].append(row)
    return [(group,items) for group,items in buckets.items() if items]

def picker_groups(category,role="all",large=False):
    groups=PROF_GROUPS if category=="farm" else JOB_GROUPS
    if category=="combat" and large and role!="classes":return list(groups[:-1])
    if category=="combat" and role=="dps":return [(k,ids) for k,ids in groups if k in ("melee","ranged","magic")]
    return list(groups) if role=="all" or category=="farm" else [(k,ids) for k,ids in groups if k==role]

def job_group(job):
    return next((k for k,ids in JOB_GROUPS+PROF_GROUPS if job in ids),"all")

class LevelingUI:
    def init_leveling(self):
        self.lv_job_override=None;self.lv_manual_level=False;self.lv_context=None;self.lv_category=None;self.lv_scroll=0;self.lv_cache_key=None;self.lv_rows=[];self.lv_role=None;self.lv_picker_open=False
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
            self.lv_category=value;self.lv_role=None
        elif action=="lv_role":
            self.lv_role=value
        elif action=="lv_picker":
            self.lv_picker_open=not self.lv_picker_open;self.page_scroll=0
        elif action=="lv_job_select":
            if value not in JOBS:return
            if value==self.lv_current():
                self.lv_job_override=None;self.lv_manual_level=False;self.lv_context=None
            else:
                self.lv_job_override=value;self.lv_manual_level=True;self.tool_set("lv_level","")
            self.lv_scroll=0;self.page_scroll=0;self.lv_role=job_group(value);self.lv_picker_open=False
        elif action=="lv_auto":
            self.lv_job_override=None;self.lv_manual_level=False;self.lv_context=None;self.lv_category=None;self.lv_role=None;self.lv_scroll=0;self.tool_set("lv_level","")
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
    def lv_full_name(self,job):
        if job in range(8,19):return self.leveling_job_name(job)
        names=JOB_FULL_NAMES.get(job)
        return names[0 if self.language=="fr" else 1] if names and self.language in ("fr","en") else JOB_CODES.get(job,self.lv_t("unknown"))

    def lv_control(self,x,y,x2,y2,label,action,value=None,active=False,size=12):
        self.dash_button(x,y,x2,y2,label,"lv_"+action,value,active=active,size=size)

    def draw_leveling(self,compact):
        w=self.W;h=self.H-self.footer_extra();observed=self.lv_current();job=self.lv_job_override or observed
        a=self.reader.avatar;observed_level=getattr(a,"level",None) if observed==job else None
        context=(job,observed)
        if self.lv_context!=context:
            if self.lv_job_override is None:
                self.lv_manual_level=False;self.tool_set("lv_level",observed_level or "")
                self.lv_category="farm" if job in range(8,19) else "combat"
                self.lv_role=job_group(job)
            self.lv_context=context;self.lv_scroll=0
        category=self.lv_category or ("farm" if job in range(8,19) else "combat")
        wide=getattr(self,"shell_content_offset",0)>=200;small=not getattr(self,"shell_content_offset",0)
        # Shared shell supplies sidebar and window header; only the content is redesigned.
        left=12;right=w-12;span=right-left
        active=set()
        if not self.lv_manual_level and observed_level is not None and not self.tool_editing:self.tool_set("lv_level",observed_level)
        elif not self.lv_manual_level and self.tool_get("lv_level",""):self.lv_manual_level=True
        try:level=self.tool_integer("lv_level",0,1,100)
        except ValueError:level=None
        if not small:
            self.dash_text(left,70,self.lv_t("title"),34 if wide else 26,TEXT,True,width=span-190)
            for i,k in enumerate(("combat","farm")):
                x=right-182+i*94
                self.lv_control(x,55,x+86,85,self.t("tab_"+k),"category",k,category==k)
            card_y=100;card_h=92
        else:card_y=72;card_h=60
        self.surface(left,card_y,right,card_y+card_h,CARD,radius=10)
        icon=32 if small else 64
        icon_x=left+10 if small else left+14;icon_y=card_y+9 if small else card_y+14
        self.surface(icon_x,icon_y,icon_x+icon,icon_y+icon,SELECTED,radius=8)
        code=JOB_CODES.get(job,"?")
        if not job or not self.image_icon("job",code,icon_x+icon/2,icon_y+icon/2,min(44,icon-7)):
            self.dash_text(icon_x+icon/2,icon_y+icon/2,code,12 if small else 18,GOLD,True,"center")
        name=self.lv_full_name(job) if job else self.lv_t("pick")
        role=job_group(job);role_label=self.lv_t("tank" if role=="tanks" else "healer" if role=="healers" else role) if role!="all" else ""
        if small:
            tx=icon_x+icon+7
            self.dash_text(tx,card_y+15,name+" ›",13,GOLD,True,width=right-tx-78)
            self.farm_boxes.append(("lv_picker",None,left,card_y,right-76,card_y+31))
            self.dash_text(tx,card_y+43,self.lv_t("level"),11,MUTED,width=48)
            fx=tx+49;fy=card_y+31;fw=46;fh=23
            self.lv_control(right-68,card_y+13,right-8,card_y+38,self.lv_t("follow"),"auto",active=True,size=11)
        else:
            tx=icon_x+icon+14
            self.dash_text(tx,card_y+29,name,22,TEXT,True,width=span-325)
            self.dash_text(tx,card_y+59,(role_label+" · " if role_label else "")+self.lv_t("level")+" "+(str(level) if level else "—"),13,MUTED,width=span-325)
            self.dash_text(right-220,card_y+33,self.lv_t("level"),12,MUTED,width=57)
            fx=right-164;fy=card_y+17;fw=54;fh=30
            self.lv_control(right-100,fy,right-14,fy+30,self.lv_t("follow"),"auto",active=True)
            self.lv_control(right-220,card_y+54,right-14,card_y+79,self.lv_t("manual" if self.lv_manual_level or observed_level is None else "auto"),"level",active=False,size=11)
        self.tool_field("lv_level",observed_level or "",fx,fy,fw,active,height=fh,font_size=11)
        entry=self.tool_fields["lv_level"][0]
        entry.configure(bg=BUTTON,fg=TEXT,insertbackground=GOLD,font=self.dash_font(13,True))
        entry.bind("<Button-1>",lambda e:(setattr(self,"lv_manual_level",True),self.tool_focus(e.widget)))
        self.hide_tool_fields(active)
        y=card_y+card_h+12
        if not small or self.lv_picker_open:
            # Compact reveals selectors at a tap on the active job; desktop keeps them in view.
            role=self.lv_role or (job_group(job) if category=="combat" and job not in range(8,19) else "all")
            if role in ("melee","ranged","magic"):role="dps"
            if role not in ("tanks","healers","dps","classes","all"):role="all"
            if small:
                for i,k in enumerate(("combat","farm")):
                    bw=(span-6)/2;xx=left+i*(bw+6)
                    self.lv_control(xx,y,xx+bw,y+25,self.t("tab_"+k),"category",k,category==k,11)
                y+=30
            start=y
            groups=picker_groups(category,role,large=wide)
            # Wide shows the three main groups simultaneously, with starter classes accessible.
            if category=="combat" and not wide:
                filters=("tanks","healers","dps","classes","all");bw=(span-12-4*4)/5
                sy=y+8
            elif category=="combat":
                filters=("all","classes");bw=105;sy=y+8
            else:filters=();bw=0;sy=y
            panel_top=y;y+=8+(29 if filters else 0)
            cell=40 if wide else 54 if not small else 39;gap=5
            if wide and category=="combat":
                count=sum(len(ids) for _,ids in groups);cell=min(40,(span-24-6*(len(groups)-1)-count*gap)/count)
                row_h=30;panel_bottom=y+52
                self.surface(left,panel_top,right,panel_bottom,CARD,radius=10)
                # Filters are placed on a narrow header row, separate from the icon strip.
                for i,k in enumerate(filters):
                    xx=right-12-len(filters)*(bw+5)+i*(bw+5)
                    self.lv_control(xx,sy,xx+bw,sy+23,self.lv_t(k),"role",k,(k=="all" and role!="classes") or (k=="classes" and role=="classes"),11)
                xx=left+12
                for group,ids in groups:
                    self.dash_text(xx,y+5,self.lv_t(group).upper(),10,MUTED,True,width=len(ids)*(cell+gap)+2)
                    for j in ids:
                        self._lv_job_tile(j,job,xx,y+17,cell,row_h)
                        xx+=cell+gap
                    xx+=6
                y=panel_bottom+12
            else:
                ids=[j for _,ids in groups for j in ids]
                cols=max(1,int((span-24+gap)/(cell+gap)));cols=min(cols,max(1,len(ids)))
                rows=(len(ids)+cols-1)//cols
                row_h=30;panel_bottom=y+rows*(row_h+gap)+8
                self.surface(left,panel_top,right,panel_bottom,CARD,radius=10)
                for i,k in enumerate(filters):
                    xx=left+6+i*(bw+4)
                    self.lv_control(xx,sy,xx+bw,sy+25,({"healers":"Heal","classes":"Cls","all":"Tous" if self.language=="fr" else "All"}.get(k,self.lv_t(k)) if small else self.lv_t(k)),"role",k,role==k,10 if small else 11)
                for i,j in enumerate(ids):
                    xx=left+12+i%cols*(cell+gap);yy=y+(i//cols)*(row_h+gap)
                    self._lv_job_tile(j,job,xx,yy,cell,row_h)
                y=panel_bottom+12
        self.dash_text(left,y+8,self.lv_t("activities"),17 if not small else 13,TEXT,True,width=span)
        y+=20
        if not small:
            self.dash_text(left,y+7,self.lv_t("note"),11,MUTED,width=span);y+=22
        if job and level is not None and level>=level_cap(job):
            self.surface(left,y,right,y+68,SELECTED,outline=GOLD,radius=9)
            self.dash_text(left+10,y+19,self.lv_t("cap"),13,GOLD,True,width=span-20)
            self.dash_text(left+10,y+43,self.lv_t("cap_detail",n=level_cap(job)),11,MUTED,width=span-20)
            return
        if not job or level is None:
            self.dash_text(left,y+15,self.lv_t("unknown"),12,MUTED,width=span);return
        if job in range(8,16) and self.recipe_catalog is None:self.recipe_catalog=Catalog()
        if job in (16,17,18) and self.resource_catalog is None:self.resource_catalog=ResourceCatalog()
        territory=getattr(getattr(self.reader,"model",None),"zone",None)
        try:territory=int(territory)
        except (ValueError,TypeError):territory=None
        cache=(job,level,self.language,territory)
        if cache!=self.lv_cache_key:
            self.lv_rows=recommended(job,level,self.language,territory,recipes=self.recipe_catalog,resources=self.resource_catalog)
            self.lv_cache_key=cache;self.lv_scroll=0
        entries=[("",r) for r in self.lv_rows] if small else [(group,r) for group,items in activity_sections(self.lv_rows) for r in [None,*items]]
        top=y;rh=48 if wide else 43 if not small else 37;heading=19
        room=max(0,h-31-top)
        heights=[heading if r is None else rh+4 for _,r in entries]
        # At a short height the scrollable recommendation body still has no blank trailing page.
        max_start=len(entries);remaining=room
        while max_start>0 and remaining>=heights[max_start-1]:
            max_start-=1;remaining-=heights[max_start]
        self.lv_scroll=min(max(0,self.lv_scroll),max(0,min(max_start,len(entries)-1)))
        seen=0
        for group,r in entries[self.lv_scroll:]:
            step=heading if r is None else rh+4
            if y+step>h-31:break
            seen+=1
            if r is None:
                self.dash_text(left,y+8,self.lv_t(group).upper(),10,GOLD,True,width=span);y+=step;continue
            self.surface(left,y,right,y+rh,CARD,radius=7)
            label=self.lv_t(r.kind)
            title=r.name or (self.lv_t(r.kind+"_short") if r.kind.startswith("roulette") else label)
            badge=f"Lv {r.level}" if r.level is not None else r.detail.removeprefix("~ Lv ") if r.kind=="fate_zone" and r.detail else ""
            if badge:
                bw=58 if small else 80
                self.surface(right-bw-10,y+7,right-10,y+rh-7,SELECTED,radius=5)
                self.dash_text(right-10-bw/2,y+rh/2,badge,10 if small else 11,GOLD,True,"center",bw-6)
            self.dash_text(left+10,y+(11 if small else 15),title,12 if small else 14 if wide else 12,TEXT,True,width=span-(85 if small else 110) if badge else span-20)
            if r.kind.startswith("roulette"):detail=self.lv_t("daily")
            elif r.kind in ("dungeon","alliance","raid","trial"):detail=self.lv_t("ilvl",v=r.detail) if r.detail else label
            elif r.kind=="fate_zone":detail=self.lv_t("fate_range")
            elif r.recipe_id is not None:detail=label+" · "+self.lv_t("open")
            else:detail=(label+" · "+r.detail if r.name and r.detail else label if r.name else self.lv_t("note"))
            self.dash_text(left+10,y+rh-11,detail,10,MUTED,width=span-(85 if small else 110) if badge else span-20)
            if r.recipe_id is not None:self.farm_boxes.append(("lv_recipe",(job,r.recipe_id),left,y,right,y+rh))
            y+=step
        if not entries:self.dash_text(left,top+14,self.lv_t("unknown"),11,MUTED,width=span)
        self.draw_scrollbar("lv_scroll",w-8,top,h-30,len(entries),seen,maximum=max(0,min(max_start,len(entries)-1)))

    def _lv_job_tile(self,j,job,x,y,cell,row_h):
        code=JOB_CODES[j];picked=j==job
        self.surface(x,y,x+cell,y+row_h,SELECTED if picked else BUTTON,outline=GOLD if picked else "",radius=6)
        icon=min(20,int(cell)-4,row_h-6)
        if cell>=48:
            if self.image_icon("job",code,x+13,y+row_h/2,icon):
                self.dash_text(x+25,y+row_h/2,code,10,GOLD if picked else MUTED,True,width=cell-28)
            else:self.dash_text(x+cell/2,y+row_h/2,code,11,GOLD if picked else MUTED,True,"center")
        elif not self.image_icon("job",code,x+cell/2,y+row_h/2,icon):
            self.dash_text(x+cell/2,y+row_h/2,code,10,GOLD if picked else MUTED,True,"center")
        self.farm_boxes.append(("lv_job_select",j,x,y,x+cell,y+row_h))
