"""Luciole native Canvas views for practical profession tools."""
# SPDX-License-Identifier: GPL-3.0-only
from __future__ import annotations
import threading
import queue
import tkinter as tk
from engine.craft_plan import build_plan
from engine.recipes import Catalog, ResourceCatalog

# Localized base strings; other UI languages fall back to English as usual.
FARM_TOOLS_I18N={}
def _lang(key,fr,en,de,ja):FARM_TOOLS_I18N["tool_"+key]=(fr,en,de,ja)
_lang("home","Suivi","Tracker","Verlauf","記録")
_lang("choose_recipe","Choisir une recette","Choose a recipe","Rezept auswählen","レシピ選択")
_lang("opportunities","Opportunités","Opportunities","Chancen","商機")
_lang("planner","Planifier","Plan craft","Planen","製作計画")
_lang("craftcoach","Coach artisanat","Craft coach","Handwerkscoach","製作コーチ")
_lang("job","Métier","Job","Beruf","ジョブ")
_lang("level","Niv. max","Max level","Max. Stufe","最大Lv")
_lang("minsales","Ventes/sem. min","Min sales/week","Min. Verkäufe/W.","最低週販売")
_lang("search","Analyser","Analyze","Analysieren","分析")
_lang("cancel","Arrêter","Stop","Stopp","停止")
_lang("sample","Échantillon · marge brute hors taxes et temps.","Sample · gross margin before tax/time.","Stichprobe · Marge vor Steuern/Zeit.","サンプル・税/時間除外。")
_lang("op_empty","Lance l'analyse pour comparer les ventes réelles.","Start analysis to compare actual sales.","Analyse für tatsächliche Verkäufe starten.","分析して実際の売上を比較。")
_lang("opp_sample_short","Échantillon","Sample","Stichprobe","標本")
_lang("opp_done","Analyse terminée","Analysis complete","Analyse abgeschlossen","分析完了")
_lang("opp_count","{n} opportunités","{n} opportunities","{n} Chancen","{n}件の機会")
_lang("opp_gross","Marge brute / craft","Gross margin / craft","Bruttomarge / Herstellung","粗利益 / 製作")
_lang("opp_unit","Valeur / unité","Value / unit","Wert / Stück","単価")
_lang("opp_find","Recherche des recettes rentables","Finding profitable recipes","Rentable Rezepte werden gesucht","有益なレシピを検索中")
_lang("opp_finding_gather","Recherche des ressources rentables","Finding profitable resources","Rentable Ressourcen werden gesucht","有益な素材を検索中")
_lang("opp_wait","Les résultats apparaîtront au fil des vérifications.","Results appear as items are checked.","Ergebnisse erscheinen während der Prüfung.","確認しながら結果を表示します。")
_lang("opp_short_progress","{checked}/{shortlisted} vérifiés","{checked}/{shortlisted} checked","{checked}/{shortlisted} geprüft","{checked}/{shortlisted} 確認")
_lang("op_progress","Présélection {screened}/{eligible} · vérifiés {checked}/{shortlisted}","Screened {screened}/{eligible} · checked {checked}/{shortlisted}","Auswahl {screened}/{eligible} · geprüft {checked}/{shortlisted}","候補 {screened}/{eligible} · 確認 {checked}/{shortlisted}")
_lang("op_sales","Ventes 7 j / 7 j précéd. : {now} / {prev}","Sales 7d / prior 7d: {now} / {prev}","Verkäufe 7 T / davor: {now} / {prev}","販売7日/前7日: {now} / {prev}")
_lang("op_margin","Marge brute/craft : {value}","Gross margin/craft: {value}","Marge/Herst.: {value}","製作利益: {value}")
_lang("op_value","Valeur/u : {value}","Value/unit: {value}","Wert/Stk.: {value}","単価: {value}")
_lang("op_done","Analyse terminée · {n} résultats","Analysis complete · {n} results","Analyse fertig · {n} Ergebnisse","分析完了 · {n}件")
_lang("op_errors","{n} cotations indisponibles","{n} unavailable quotes","{n} fehlende Preise","{n} 価格不明")
_lang("op_partial","Partiel","Partial","Teilweise","一部")
_lang("op_none","Aucun résultat vérifié avec ces critères.","No verified result for these criteria.","Keine geprüften Treffer.","条件に合う確認済み結果なし。")
_lang("op_busy","Analyse progressive des ventes…","Checking sales progressively…","Verkäufe werden geprüft…","販売を確認中…")
_lang("op_pre","Présélection des produits…","Screening products…","Produkte werden geprüft…","商品選別中…")
_lang("op_stale","Relance pour appliquer les nouveaux paramètres.","Run again for the new settings.","Mit neuen Einstellungen neu starten.","設定を反映するには再分析。")
_lang("op_paused","Analyse interrompue ; résultats partiels.","Stopped; partial results.","Abgebrochen; Teilergebnisse.","中断・一部結果。")
_lang("invalid","Vérifie les valeurs saisies.","Check the entered values.","Eingaben prüfen.","入力値を確認。")
_lang("unavailable","Catalogue indisponible : relance Setup.","Catalog unavailable: run Setup.","Katalog fehlt: Setup starten.","カタログなし: Setup実行。")
_lang("desired","Qté cible","Target qty","Zielmenge","目標数")
_lang("buyfee","Achat %","Buy %","Kauf %","購入 %")
_lang("sellfee","Vente %","Sell %","Verkauf %","販売 %")
_lang("plan_batch","{crafts} crafts → {produced} produits (+{surplus} surplus)","{crafts} crafts → {produced} items (+{surplus} extra)","{crafts} Herst. → {produced} Stk. (+{surplus})","{crafts}回 → {produced}個 (+{surplus})")
_lang("plan_expense","Dépense prévue","Cash cost","Ausgaben","購入費")
_lang("plan_value","Valeur mat.","Material value","Materialwert","素材価値")
_lang("plan_profit","Marge nette*","Net margin*","Nettomarge*","純利益*")
_lang("plan_cashprofit","Gain de trésorerie*","Cash profit*","Bargewinn*","現金利益*")
_lang("plan_revenue","Recette nette*","Net revenue*","Nettoerlös*","純売上*")
_lang("plan_materials","LISTE DE COURSES · NQ","SHOPPING LIST · NQ","EINKAUFSLISTE · NQ","買い物リスト NQ")
_lang("plan_need","Besoin","Need","Bedarf","必要")
_lang("plan_stock","Stock","Owned","Vorrat","所持")
_lang("plan_buy","À obtenir","To obtain","Beschaffen","入手")
_lang("plan_note","* si tout se vend ; prix unitaires, lots réels et frais variables.","* if all sells; unit prices, actual lots and fees vary.","* bei Komplettverkauf; Preise, Lose und Gebühren variieren.","*全量販売時。価格・ロット・手数料は変動。")
_lang("plan_copy","Copier liste","Copy list","Liste kopieren","リストコピー")
_lang("plan_copy_ok","Liste copiée","List copied","Liste kopiert","コピー済み")
_lang("plan_miss","Prix manquant","Missing price","Preis fehlt","価格不明")
_lang("plan_untradeable","Non négociable","Untradeable","Nicht handelbar","取引不可")
_lang("plan_owned","Stock suffisant","Stock sufficient","Vorrat reicht","在庫十分")
_lang("level_input","Niveau","Level","Stufe","Lv")
_lang("craftsmanship","Habileté","Craftsmanship","Kunstfertigkeit","作業精度")
_lang("control","Contrôle","Control","Kontrolle","加工精度")
_lang("cp","PS","CP","HP","CP")
_lang("initial","Qualité initiale","Initial quality","Startqualität","初期品質")
_lang("manipulation","Manipulation débloquée","Manipulation unlocked","Manipulation erlernt","マニピュレーション習得")
_lang("calc","Calculer rotation","Calculate rotation","Rotation berechnen","回し計算")
_lang("edit","Modifier","Edit","Ändern","変更")
_lang("coach_stats","Progression {progress} · Qualité {quality} · Solidité {durability}","Progress {progress} · Quality {quality} · Durability {durability}","Fortschritt {progress} · Qualität {quality} · Haltbarkeit {durability}","進捗 {progress} · 品質 {quality} · 耐久 {durability}")
_lang("coach_model","Hypothèse : états normaux. Conseils manuels, pas d'exécution.","Assumption: normal conditions. Manual guidance only.","Annahme: Normalzustand. Nur manuelle Tipps.","通常状態の想定。手動用の案内。")
_lang("coach_busy","Recherche d'une rotation…","Searching for a rotation…","Rotation wird gesucht…","回し検索中…")
_lang("coach_no_plan","Pas de rotation sûre trouvée avec ces paramètres.","No safe rotation found for these parameters.","Keine sichere Rotation gefunden.","安全な回しが見つかりません。")
_lang("coach_ready","Synthèse simulée terminée","Simulated synthesis complete","Synthese simuliert abgeschlossen","製作シミュレーション完了")
_lang("coach_zero_final","0 de solidité à la fin : réussite simulée.","0 durability at completion: simulated success.","0 Haltbarkeit am Ende: simuliert erfolgreich.","完成時の耐久度 0：シミュレーション成功")
_lang("coach_durability_rule","0 de solidité avant la fin = échec.","0 durability before completion = failure.","0 Haltbarkeit vor Abschluss = Fehlschlag.","完成前に耐久度 0 で失敗")
_lang("coach_progress","Prog.","Prog.","Fortschr.","進捗")
_lang("coach_quality","Qualité","Quality","Qualität","品質")
_lang("coach_durability","Solid.","Dur.","Haltb.","耐久")
_lang("coach_copy","Copier rotation","Copy rotation","Rotation kopieren","回しコピー")
_lang("coach_copy_ok","Rotation copiée","Rotation copied","Rotation kopiert","コピー済み")
_lang("coach_manual","Vérifie chaque action en jeu ; niveau, quêtes et états peuvent modifier le résultat.","Check each action in game; level, quests and conditions may change the result.","Aktionen im Spiel prüfen; Stufe, Quests und Zustände ändern Ergebnisse.","各アクションを確認。Lv、クエスト、状態で結果が変化。")
_lang("coach_expert","Recette experte : modèle normal non applicable.","Expert recipe: normal-condition model not applicable.","Expertenrezept: Normalmodell nicht anwendbar.","高難度製作: 通常モデル非対応。")
_lang("auto","Auto","Auto","Auto","自動")
_lang("enlarge","Agrandis la fenêtre pour utiliser cet outil.","Enlarge the window to use this tool.","Fenster für dieses Werkzeug vergrößern.","ウィンドウを拡大して使用。")
_lang("craft_stats_live","Stats détectées en jeu","Live stats detected","Live-Werte erkannt","ゲーム内ステータスを検出")
_lang("craft_stats_saved","Stats mémorisées : à vérifier","Saved stats: verify","Gespeicherte Werte prüfen","保存済みステータスを確認")
_lang("craft_stats_edit","Stats saisies manuellement","Manually entered stats","Manuelle Werte","手動入力")
_lang("craft_stats_manual","Stats non reçues : saisir manuellement","Stats not received: enter manually","Werte nicht empfangen: eingeben","未受信：手動入力")
_lang("craft_stats_diag","Paquets reçus : {seen} · décodés : {decoded} · non attrib. : {unassigned}","Packets: {seen} · decoded: {decoded} · unassigned: {unassigned}","Pakete: {seen} · dekodiert: {decoded} · ohne Job: {unassigned}","受信 {seen}・解析 {decoded}・未特定 {unassigned}")
_lang("craft_stats_refresh","Récupérer stats","Use live stats","Live-Werte übernehmen","ステータス取得")
_lang("coach_field_required","{field} : {actual} / {minimum} min.","{field}: {actual} / {minimum} min.","{field}: {actual} / mind. {minimum}.","{field}: {actual} / 最低 {minimum}。")
_lang("coach_field_missing","{field} : à renseigner.","{field}: required.","{field}: fehlt.","{field}: 未入力。")
_lang("coach_requirements","Prérequis non remplis","Requirements not met","Voraussetzungen fehlen","必要条件を満たしていません")
_lang("coach_field_range","{field} : entre {low} et {high}.","{field}: enter {low}–{high}.","{field}: {low}–{high} eingeben.","{field}: {low}〜{high} を入力。")
_lang("coach_trial","Vérifie en synthèse d'essai : états normaux supposés.","Verify in trial synthesis: normal conditions assumed.","Probefertigung prüfen: Normalzustand angenommen.","製作練習で確認。通常状態想定。")
_lang("op_incomplete","Données partielles : les ventes sont des minima.","Partial history: observed sales are lower bounds.","Teilweise Historie: Mindestverkäufe.","一部履歴: 販売数は下限。")
_lang("op_error","Données du marché indisponibles.","Market data unavailable.","Marktdaten fehlen.","市場データ取得不可。")

JOBS={8:"CRP",9:"BSM",10:"ARM",11:"GSM",12:"LTW",13:"WVR",14:"ALC",15:"CUL",16:"MIN",17:"BTN",18:"FSH"}

_lang("macro","Macro","Macro","Makro","マクロ")
_lang("macro_title","Macro d'artisanat","Crafting macro","Handwerksmakro","製作マクロ")
_lang("macro_lang","Langue du jeu","Game language","Spielsprache","ゲーム言語")
_lang("macro_ps","PS simulés : {used}/{available}","Simulated CP: {used}/{available}","Simulierte HP: {used}/{available}","試算CP：{used}/{available}")
_lang("macro_caveat","Test en synthèse d'essai • états normaux","Trial synthesis first • normal conditions","Erst Probesynthese • normaler Zustand","製作練習で確認・通常状態")
_lang("macro_lines","{used}/{limit} lignes","{used}/{limit} lines","{used}/{limit} Zeilen","{used}/{limit} 行")
_lang("macro_block","Macro {n}/{total}","Macro {n}/{total}","Makro {n}/{total}","マクロ {n}/{total}")
_lang("macro_copy","Copier cette macro","Copy this macro","Makro kopieren","このマクロをコピー")
_lang("macro_copied","Macro copiée","Macro copied","Makro kopiert","マクロをコピーしました")
_lang("macro_manual","Lancer les blocs dans l'ordre, manuellement.","Run blocks manually in order.","Blöcke manuell der Reihe nach starten.","順番に手動実行してください。")
_lang("macro_needed","{total} macros nécessaires","{total} macros required","{total} Makros erforderlich","{total}個のマクロが必要")
_lang("macro_order","Exécute toutes les macros dans l’ordre.","Run every macro manually in order.","Alle Makros der Reihe nach ausführen.","全マクロを順番に手動実行。")
_lang("macro_paste_separate","Colle chaque bloc dans une macro distincte.","Paste each block into a separate macro.","Jeden Block in ein eigenes Makro einfügen.","各ブロックを別のマクロに貼り付け。")
_lang("macro_copy_number","Copier macro {n}/{total}","Copy macro {n}/{total}","Makro {n}/{total} kopieren","マクロ {n}/{total} をコピー")
_lang("macro_copied_number","Macro {n}/{total} copiée","Macro {n}/{total} copied","Makro {n}/{total} kopiert","マクロ {n}/{total} コピー済み")
_lang("macro_paste_next","Colle-la en jeu avant de copier la suivante.","Paste it in game before copying the next.","Vor dem nächsten Kopieren im Spiel einfügen.","次をコピーする前にゲームへ貼り付け。")
_lang("macro_copy_progress","{copied}/{total} copiées · à lancer en jeu","{copied}/{total} copied · run in game","{copied}/{total} kopiert · im Spiel starten","{copied}/{total} コピー済み・ゲームで実行")
_lang("macro_unavailable","Noms d'actions du jeu indisponibles.","Game action names unavailable.","Spielaktionsnamen nicht verfügbar.","アクション名が利用できません。")
_lang("macro_back","Rotation","Rotation","Rotation","手順")

_lang("gear", "Équipements conseillés", "Equipment suggestions", "Ausrüstungsvorschläge", "おすすめ装備")
_lang("gear_intro", "Objets fabricables/échangeables pour ton niveau.", "Craftable/tradeable gear for your level.", "Herstellbare/handelbare Ausrüstung für deine Stufe.", "レベルに合う製作・取引可能装備。")
_lang("gear_warning", "Équipement porté inconnu : pas de gain garanti.", "Worn gear unknown: no guaranteed upgrade.", "Angelegte Ausrüstung unbekannt: kein garantierter Gewinn.", "装備中の品は不明。向上の保証なし。")
_lang("gear_scope", "Hors assignats/quête/marchand non vérifiés.", "Unverified scrip/quest/vendor gear excluded.", "Ungeprüfte Schein-/Quest-/Händlerausrüstung fehlt.", "未確認の取引・クエスト・販売装備は除外。")
_lang("gear_stats", "{kind} : Hab. {c} · Ctrl {q} · PS {cp}", "{kind}: Craft {c} · Control {q} · CP {cp}", "{kind}: Kunstf. {c} · Kontr. {q} · HP {cp}", "{kind}: 作業 {c} · 加工 {q} · CP {cp}")
_lang("gear_level", "Niv. {level} · iLvl {ilvl}", "Lv. {level} · iLvl {ilvl}", "Stufe {level} · iLvl {ilvl}", "Lv. {level} · IL {ilvl}")
_lang("gear_craft", "Fabrication : {job} niv. {level}", "Crafted by: {job} Lv. {level}", "Herstellung: {job} Stufe {level}", "製作：{job} Lv. {level}")
_lang("gear_market", "Hôtel des ventes (si disponible)", "Market board (if available)", "Marktbrett (falls verfügbar)", "マーケット（出品時）")
_lang("gear_no_data", "Catalogue équipement absent : relance Setup.", "Gear catalogue missing: run Setup.", "Ausrüstungskatalog fehlt: Setup starten.", "装備データなし：Setup を実行。")
_lang("gear_no_match", "Aucune suggestion vérifiée pour ces critères.", "No verified candidates for these criteria.", "Keine geprüften Vorschläge für diese Kriterien.", "条件に合う確認済み候補なし。")
_lang("gear_lodestone", "Lodestone", "Lodestone", "Lodestone", "Lodestone")
_lang("gear_recipe", "Recette", "Recipe", "Rezept", "レシピ")
_lang("gear_shared", "Tous artisans", "All crafters", "Alle Handwerker", "全クラフター")
_lang("gear_job_specific", "Métier sélectionné", "Selected crafter", "Gewählter Handwerker", "選択クラス")
_lang("gear_main", "Outil principal", "Main hand", "Hauptwerkzeug", "主道具")
_lang("gear_off", "Outil secondaire", "Off hand", "Nebenwerkzeug", "副道具")
_lang("gear_head", "Tête", "Head", "Kopf", "頭")
_lang("gear_body", "Torse", "Body", "Körper", "胴")
_lang("gear_hands", "Mains", "Hands", "Hände", "手")
_lang("gear_legs", "Jambes", "Legs", "Beine", "脚")
_lang("gear_feet", "Pieds", "Feet", "Füße", "足")
_lang("gear_ears", "Oreilles", "Earrings", "Ohrringe", "耳")
_lang("gear_neck", "Cou", "Necklace", "Halskette", "首")
_lang("gear_wrists", "Poignets", "Bracelet", "Armreif", "腕")
_lang("gear_ring", "Anneau", "Ring", "Ring", "指")

class FarmToolsUI:
    def init_farm_tools(self):
        self.farm_tool=None
        self.farm_tool_from_op=False
        self.farm_recipe_purpose=None;self.farm_from_leveling=False
        self.tool_fields={}
        self.tool_values={}
        self.tool_editing=False
        self.tool_notice=""
        self.opp_scanner=None
        self.opp_progress=None
        self.opp_key=None
        self.opp_job=9
        self.opp_quality="AUTO"
        self.plan_quality="NQ"
        self.plan_recipe=None
        self.craft_profiles={}
        self.craft_coach_result=None
        self.craft_coach_token=None
        self.craft_coach_busy=False
        self.craft_coach_queue=queue.Queue()
        self.craft_coach_view="input"
        self.craft_validation_active=False
        self.craft_gear_choices=();self.craft_gear_loaded=False
        self.craft_macro_language=None;self.craft_macro_block=0;self.craft_macro_copied=set();self.craft_macro_last_copy=None
        self.craft_coach_manip=False;self.craft_live_applied=None;self.craft_live_source="manual";self.craft_initial_fields=None
    def tool_t(self,key,**values):return self.t("tool_"+key,**values)
    def tool_focus(self,entry):
        self.tool_editing=True
        if not self.preview:
            self.nofocus()
            if not self.detached:self.u.SetForegroundWindow(self.hwnd)
        entry.focus_force()
    def finish_tool_edit(self,_e=None):
        self.tool_editing=False
        if self.root.focus_get() in [x[0] for x in self.tool_fields.values()]:self.canvas.focus_set()
        if not self.preview:self.nofocus()
        return "break" if getattr(_e,"keysym","")=="Escape" else None
    def tool_set(self,key,value):
        self.tool_values[key]=str(value)
        if key in self.tool_fields:self.tool_fields[key][1].set(str(value))
    def tool_get(self,key,default=""):
        if key in self.tool_fields:return self.tool_fields[key][1].get()
        return self.tool_values.get(key,str(default))
    def tool_integer(self,key,default,low,high):
        raw=self.tool_get(key,default).replace(" ","").replace("\u202f","").strip()
        if not raw.isdigit():raise ValueError(key)
        value=int(raw)
        if not low<=value<=high:raise ValueError(key)
        return value
    def tool_percent(self,key,default):
        value=float(self.tool_get(key,default).strip().replace(",","."))
        if not 0<=value<=100:raise ValueError(key)
        return value/100
    def tool_field(self,key,default,x,y,w,active,height=19,font_size=8):
        if key not in self.tool_fields:
            value=tk.StringVar(master=self.root,value=self.tool_values.get(key,str(default)))
            entry=tk.Entry(self.root,textvariable=value,bg=self.CARD,fg=self.TEXT,insertbackground=self.WARM,
                selectbackground="#57504a",relief="flat",justify="center",font=("Segoe UI",font_size))
            entry.bind("<Button-1>",lambda e,p=entry:self.tool_focus(p))
            entry.bind("<Escape>",self.finish_tool_edit);entry.bind("<Return>",self.finish_tool_edit)
            def lost(_event):
                def check():
                    if self.root.focus_get() not in [x[0] for x in self.tool_fields.values()]:
                        self.tool_editing=False
                        if not self.preview:self.nofocus()
                self.root.after_idle(check)
            entry.bind("<FocusOut>",lost)
            self.tool_fields[key]=(entry,value)
        entry,_=self.tool_fields[key]
        entry.configure(font=("Segoe UI",font_size+self.desktop_type_boost()))
        entry.place(x=int(x),y=int(y),width=max(28,int(w)),height=height);active.add(key)
    def hide_tool_fields(self,active=()):
        for key,(entry,var) in getattr(self,"tool_fields",{}).items():
            if key not in active:
                if self.root.focus_get()==entry:self.finish_tool_edit()
                entry.place_forget()
    def stop_opportunities(self):
        if self.opp_scanner is not None:self.opp_scanner.cancel()
    def reset_farm_navigation(self):
        """Return to the ledger without changing tracked items or favorites."""
        if self.farm_tool=="opportunities":self.stop_opportunities()
        self.farm_tool=None;self.farm_tool_from_op=False;self.farm_recipe_purpose=None;self.farm_from_leveling=False
        self.recipe_open=False;self.recipe_id=None;self.recipe_job=None
        self.farm_compare=None;self.farm_ingredient_back=None;self.farm_scroll=0
        self.craft_coach_token=None
        self.hide_tool_fields()

    def open_farm_destination(self,destination):
        self.reset_farm_navigation()
        if destination=="home":return
        if destination=="opportunities":
            self.handle_farm_tool_action("tool_op_open",None)
            return
        if destination not in ("catalog","planner","craftcoach"):return
        if self.recipe_catalog is None:self.recipe_catalog=Catalog()
        self.recipe_open=True;self.recipe_category="craft";self.recipe_query=""
        self.recipe_favorites_only=False;self.recipe_high_only=False
        self.recipe_expanded.clear();self.recipe_auto_groups=set();self.recipe_group_query=None
        self.farm_recipe_purpose=destination if destination in ("planner","craftcoach") else None
        # Direct tools open the shared job picker; the user explicitly chooses the artisan.
        self.catalog_placeholder=False;self.tool_set("catalog_search","")

    def current_tool_recipe(self):
        return self.recipe_catalog.recipes.get(self.recipe_id) if self.recipe_catalog and self.recipe_id is not None else None
    def open_recipe_tool(self,kind):
        r=self.current_tool_recipe()
        if not r:return
        self.farm_tool=kind;self.farm_scroll=0;self.tool_notice=""
        if kind=="planner":
            if self.plan_recipe!=r.id:
                self.plan_recipe=r.id
                for key in list(self.tool_fields):
                    if key.startswith("own_"):
                        entry,_=self.tool_fields.pop(key);entry.destroy();self.tool_values.pop(key,None)
                self.tool_set("plan_qty",r.quantity)
            self.plan_quality=self.recipe_quality if r.hq else "NQ"
        elif kind=="craftcoach":
            self.craft_coach_view="input";self.craft_coach_result=None;self.craft_coach_token=None;self.craft_validation_active=False;self.craft_gear_choices=()
            profile=self.craft_profiles.get(str(r.job),{})
            level=getattr(self.reader.avatar,"level",None) if self.reader.avatar.job==r.job else None
            self.tool_set("craft_level",level or profile.get("level",""))
            for key in ("craftsmanship","control","cp"):
                self.tool_set("craft_"+key,profile.get(key,""))
            self.tool_set("craft_initial",0)
            self.craft_coach_manip=bool(profile.get("manipulation",False))
            self.craft_live_source="saved" if profile else "manual"
            self.craft_live_applied=None
            self.craft_initial_fields=tuple(self.tool_get("craft_"+k) for k in ("craftsmanship","control","cp"))
            self.apply_live_craft_stats(r)
    def apply_live_craft_stats(self,r,force=False):
        a=self.reader.avatar
        snap=getattr(a,"craft_stats",None)
        if not (getattr(self.reader,"identity_confirmed",False) and getattr(self.reader,"job_confirmed",False) and snap and snap[0]==r.job==a.job):return False
        vals=tuple(self.tool_get("craft_"+k) for k in ("craftsmanship","control","cp"))
        if snap==self.craft_live_applied and not force:
            if vals!=self.craft_initial_fields:self.craft_live_source="edit"
            return True
        if not force and (self.tool_editing or vals!=self.craft_initial_fields):return False
        for key,v in zip(("craftsmanship","control","cp"),snap[1:4]):self.tool_set("craft_"+key,v)
        if getattr(a,"level",None):self.tool_set("craft_level",a.level)
        self.craft_initial_fields=tuple(self.tool_get("craft_"+k) for k in ("craftsmanship","control","cp"))
        self.craft_live_applied=snap;self.craft_live_source="live"
        return True
    def handle_farm_tool_action(self,action,value):
        if not action.startswith("tool_"):return False
        self.tool_notice=""
        if action=="tool_op_open":
            if self.recipe_catalog is None:self.recipe_catalog=Catalog()
            if self.resource_catalog is None:self.resource_catalog=ResourceCatalog()
            self.farm_recipe_purpose=None;self.farm_tool_from_op=False
            self.recipe_open=True;self.farm_tool="opportunities";self.recipe_id=None;self.farm_scroll=0
            if self.farm_job in JOBS:
                self.opp_job=self.farm_job
                if self.opp_job>=16:self.opp_quality="NQ"
                if getattr(self.reader.avatar,"level",None):self.tool_set("opp_level",self.reader.avatar.level)
        elif action=="tool_open_recipe":self.open_recipe_tool(value)
        elif action=="tool_back":
            if self.farm_tool=="opportunities":
                self.reset_farm_navigation()
            else:
                self.farm_tool=None;self.farm_scroll=0;self.hide_tool_fields()
                if self.farm_recipe_purpose:self.recipe_id=None
                self.craft_coach_token=None
        elif action=="tool_opp_jobs":
            self.opp_jobs_open=not getattr(self,"opp_jobs_open",False)
            self.farm_scroll=0
        elif action=="tool_opp_select":
            self.opp_jobs_open=False
            if value not in JOBS or value==self.opp_job:return True
            if self.opp_progress and not self.opp_progress.done:self.stop_opportunities()
            self.opp_job=value;self.farm_scroll=0
            if self.opp_job>=16:self.opp_quality="NQ"
            elif self.opp_quality=="NQ":self.opp_quality="AUTO"
            self.tool_set("opp_level",getattr(self.reader.avatar,"level",None) or 100 if self.reader.avatar.job==self.opp_job else 100)
        elif action=="tool_opp_quality":
            options=("AUTO","HQ","NQ");self.opp_quality=options[(options.index(self.opp_quality)+1)%3] if self.opp_job<16 else "NQ"
        elif action=="tool_opp_start":self.start_opportunities()
        elif action=="tool_opp_stop":self.stop_opportunities()
        elif action=="tool_opp_result":
            self.recipe_category="craft" if self.opp_job<16 else "gather"
            self.recipe_job=self.opp_key[1] if self.opp_key else self.opp_job
            self.recipe_category="craft" if self.recipe_job<16 else "gather"
            self.recipe_id=value[0];self.recipe_quality=value[1]
            self.farm_tool_from_op=True;self.farm_tool=None;self.farm_scroll=0
            self.farm_chart_visible=True;self.farm_chart_world=None
        elif action=="tool_plan_quality":self.plan_quality="HQ" if self.plan_quality=="NQ" else "NQ"
        elif action=="tool_plan_copy":
            if value:self.root.clipboard_clear();self.root.clipboard_append(value);self.tool_notice=self.tool_t("plan_copy_ok")
        elif action=="tool_craft_refresh":
            r=self.current_tool_recipe()
            if r:self.apply_live_craft_stats(r,force=True)
        elif action=="tool_craft_manip":self.craft_coach_manip=not self.craft_coach_manip
        elif action=="tool_craft_calc":self.start_craft_coach()
        elif action=="tool_craft_edit":self.craft_coach_view="input";self.farm_scroll=0;self.craft_validation_active=False
        elif action=="tool_craft_copy":
            if value:self.root.clipboard_clear();self.root.clipboard_append(value);self.tool_notice=self.tool_t("coach_copy_ok")
        elif action=="tool_gear_open":
            from engine.craft_gear import catalogue,recommend
            from engine.craft_coach import recipe_stats
            r=self.current_tool_recipe();stats=recipe_stats(r.id) if r else None
            request=self.craft_gear_request(r,stats) if stats else None
            if request:
                self.craft_gear_loaded=catalogue() is not None
                self.craft_gear_choices=recommend(*request)
                self.craft_coach_view="gear";self.farm_scroll=0
        elif action=="tool_gear_back":
            self.craft_coach_view="input";self.farm_scroll=0
        elif action in ("tool_gear_item","tool_gear_recipe"):
            from engine.craft_gear import lodestone_url,REGIONS
            import webbrowser
            item=next((x for x in self.craft_gear_choices if x.item==value),None)
            if item and (action!="tool_gear_recipe" or item.recipes):
                lang=self.language if self.language in REGIONS else "en"
                webbrowser.open(lodestone_url(self.recipe_catalog.name(item.item,lang),lang,action=="tool_gear_recipe"))
        elif action=="tool_macro_open":
            from engine.craft_macro import build_macro,macro_language
            language=macro_language(self.language)
            if build_macro(self.craft_coach_result,language):
                self.craft_macro_language=language;self.craft_macro_block=0;self.craft_macro_copied=set();self.craft_macro_last_copy=None
                self.craft_coach_view="macro";self.farm_scroll=0
        elif action=="tool_macro_back":
            self.craft_coach_view="result";self.farm_scroll=0
        elif action=="tool_macro_lang":
            from engine.craft_macro import CLIENT_LANGUAGES
            if value in CLIENT_LANGUAGES:
                self.craft_macro_language=value;self.craft_macro_block=0;self.craft_macro_copied=set();self.craft_macro_last_copy=None;self.farm_scroll=0
        elif action=="tool_macro_block":
            from engine.craft_macro import build_macro
            macro=build_macro(self.craft_coach_result,self.craft_macro_language)
            if macro:
                self.craft_macro_block=max(0,min(len(macro.blocks)-1,int(value)));self.farm_scroll=0
        elif action in ("tool_macro_copy","tool_macro_copy_next"):
            from engine.craft_macro import build_macro
            macro=build_macro(self.craft_coach_result,self.craft_macro_language)
            if macro:
                idx=self.craft_macro_block
                if action=="tool_macro_copy_next":
                    if idx not in self.craft_macro_copied:return True
                    idx+=1
                if 0<=idx<len(macro.blocks):
                    self.root.clipboard_clear()
                    self.root.clipboard_append(macro.blocks[idx])
                    self.craft_macro_block=idx;self.craft_macro_copied.add(idx);self.craft_macro_last_copy=idx
                    self.farm_scroll=0
                    self.tool_notice=self.tool_t("macro_copied_number",n=idx+1,total=len(macro.blocks))
        self.draw()
        if action=="tool_craft_calc" and getattr(self,"craft_validation_active",False) and getattr(self,"page_max",0):
            # Keep validation and the clicked control in view even with a small physical window.
            self.page_scroll=self.page_max;self.draw()
        return True
    def start_opportunities(self):
        if self.opp_scanner and self.opp_progress and not self.opp_progress.done:return
        try:
            from engine.opportunities import OpportunityScanner
            level=self.tool_integer("opp_level",getattr(self.reader.avatar,"level",None) or 100,1,100)
            minimum=self.tool_integer("opp_min",5,1,100)
            if not self.farm_world:raise ValueError("world")
            catalog=self.recipe_catalog if self.opp_job<16 else self.resource_catalog
            if self.opp_scanner is None:self.opp_scanner=OpportunityScanner()
            quality=self.opp_quality if self.opp_job<16 else "NQ"
            self.opp_key=(self.farm_world,self.opp_job,level,minimum,quality)
            if not self.opp_scanner.start(self.farm_world,self.opp_job,level,catalog,min_sales=minimum,quality=quality):raise ValueError("scan")
            self.opp_progress=self.opp_scanner.poll()
            self.farm_scroll=0
        except (ValueError,TypeError,ImportError,RuntimeError) as e:
            self.tool_notice=self.tool_t("invalid") if isinstance(e,(ValueError,TypeError)) else self.tool_t("unavailable")
    def craft_gear_request(self,r,stats):
        if r is None or stats is None:return None
        try:
            level=self.tool_integer("craft_level","",1,100)
            craftsmanship=self.tool_integer("craft_craftsmanship","",0,10000)
            control=self.tool_integer("craft_control","",0,10000)
        except (ValueError,TypeError):return None
        missing_craftsmanship=max(0,stats.required_craftsmanship-craftsmanship)
        missing_control=max(0,stats.required_control-control)
        return (r.job,level,missing_craftsmanship,missing_control) if missing_craftsmanship or missing_control else None
    def craft_validation(self,r,stats):
        fields=(("craft_level","level_input","",max(1,r.level),100),
                ("craft_craftsmanship","craftsmanship","",max(1,stats.required_craftsmanship),10000),
                ("craft_control","control","",stats.required_control,10000),
                ("craft_cp","cp","",0,2000),
                ("craft_initial","initial",0,0,stats.quality))
        values=[];errors=[]
        for key,label,default,low,high in fields:
            raw=self.tool_get(key,default).replace(" ","").replace("\u202f","").strip()
            field=self.tool_t(label)
            if not raw:
                errors.append(self.tool_t("coach_field_missing",field=field));continue
            try:value=int(raw) if raw.isdigit() else None
            except (ValueError,TypeError):value=None
            if value is not None and value<low and key in ("craft_level","craft_craftsmanship","craft_control"):
                errors.append(self.tool_t("coach_field_required",field=field,actual=value,minimum=low))
            elif value is None or not low<=value<=high:
                errors.append(self.tool_t("coach_field_range",field=field,low=low,high=high))
            else:values.append(value)
        return values,errors
    def start_craft_coach(self):
        if self.craft_coach_busy:
            self.tool_notice=self.tool_t("coach_busy");return
        self.craft_validation_active=False
        try:
            from engine.craft_coach import recipe_stats,plan_rotation
            r=self.current_tool_recipe()
            if not r:raise ValueError()
            stats=recipe_stats(r.id)
            if stats is None:self.tool_notice=self.tool_t("unavailable");return
            if stats.expert or stats.adjustable:self.tool_notice=self.tool_t("coach_expert");return
            values,errors=self.craft_validation(r,stats)
            if errors:
                self.craft_validation_active=True;self.tool_notice=errors[0];return
            level,craftsmanship,control,cp,initial=values
        except (ImportError,ValueError,TypeError,AttributeError):
            self.tool_notice=self.tool_t("invalid");return
        self.craft_profiles[str(r.job)]={"level":level,"craftsmanship":craftsmanship,"control":control,"cp":cp,"manipulation":self.craft_coach_manip}
        self.save()
        token=object();self.craft_coach_token=token;self.craft_coach_busy=True
        self.craft_coach_result=None;self.craft_coach_view="result";self.farm_scroll=0
        manipulation=self.craft_coach_manip
        def calculate():
            try:result=plan_rotation(level,craftsmanship,control,cp,stats,initial_quality=initial,manipulation=manipulation)
            except Exception:result=None
            self.craft_coach_queue.put((token,result))
        threading.Thread(target=calculate,daemon=True).start()
    def poll_farm_tools(self):
        changed=False
        if self.opp_scanner is not None:
            current=self.opp_scanner.poll()
            if current!=self.opp_progress:self.opp_progress=current;changed=True
        while True:
            try:token,result=self.craft_coach_queue.get_nowait()
            except queue.Empty:break
            self.craft_coach_busy=False
            if token is self.craft_coach_token:self.craft_coach_result=result;changed=True
        if changed and self.farm_tool:self.nextdraw=0
    def tool_cell(self,text,x1,x2,y,color=None,bold=False,anchor="w",size=8):
        x=x1+4 if anchor=="w" else x2-4 if anchor=="e" else (x1+x2)/2
        self.text(x,y,self.fit(str(text),max(10,x2-x1-8),size,bold),color or self.TEXT,size,bold,anchor)
    def tool_money(self,x):
        return self.t("unavailable") if x is None else self.farm_num(x)+" Gils"
    def draw_farm_tool(self,button,compact):
        active=set()
        button(self.W*.58,70,self.W-12,self.t("back"),"tool_back")
        if self.H-self.footer_extra()<310:
            self.text(12,120,self.fit(self.tool_t("enlarge"),self.W-24,9),self.MUTED,9)
            self.hide_tool_fields();return
        if self.farm_tool=="opportunities":self.draw_opportunities(button,active)
        elif self.farm_tool=="planner":self.draw_craft_plan(button,active)
        elif self.farm_tool=="craftcoach":self.draw_craft_coach(button,active)
        self.hide_tool_fields(active)
    def draw_opportunities_dashboard(self,compact):
        """Dedicated responsive view with the application's shared shell."""
        self.farm_boxes=[];self.farm_name_boxes=[]
        active=set()
        self.draw_opportunities(None,active,compact=compact)
        self.hide_tool_fields(active)
    def draw_opportunities(self,button,active,compact=None):
        w=self.W;h=self.H-self.footer_extra()
        small=bool(compact) if compact is not None else (w<420 or h<470)
        wide=w>=900 and not small
        left=8 if small else 12;right=w-left
        width=right-left
        c=self.canvas
        pad=6 if small else 12
        # The same palette and text primitives as the other Figma-based screens.
        card="#20242a";status_card=self.PANEL
        button_h=24 if small else 34
        top=40 if small else 50
        title_y=top+12 if small else top+24
        back_w=58 if small else 80
        back_x=right-back_w
        self.dash_button(back_x,top,right,top+button_h,self.t("back"),"tool_back",size=10 if small else 12)
        self.dash_text(left,title_y,self.tool_t("opportunities"),17 if small else 30,self.TEXT,True,width=width-back_w-8)
        wid=self.market.worlds.get(self.farm_world)
        dc=next((name for name,ids in self.market.centers.items() if wid is not None and wid in ids),"")
        world=(self.farm_world+(" · "+dc if dc else "")) if self.farm_world else self.t("farm_pick_world")
        if small:
            world_y=top+29
            self.dash_text(right,world_y,world,10,self.MUTED,False,"e",width)
            self.farm_boxes.append(("world",None,left,world_y-8,right,world_y+8))
            y=world_y+11
        else:
            world_right=back_x-12
            world_left=left+min(width*.5,300)
            self.dash_text(world_right,title_y,world,13,self.MUTED,False,"e",max(30,world_right-world_left))
            self.farm_boxes.append(("world",None,world_left,top,world_right,top+button_h+12))
            y=top+58
        icon_open=not small or getattr(self,"opp_jobs_open",False)
        if icon_open:
            gap=4 if small else 5
            size=min(48 if not small else 28,(width-10*gap)/(11 if small else 12))
            ih=26 if small else 34
            for i,(job,code) in enumerate(JOBS.items()):
                x=left+i*(size+gap);selected=job==self.opp_job
                self.surface(x,y,x+size,y+ih,self.SELECTED if selected else self.CARD,
                             outline=self.GOLD if selected else "",radius=6)
                if not self.image_icon("job",code,x+size/2,y+ih/2,min(26,int(size-4),ih-5)):
                    self.dash_text(x+size/2,y+ih/2,code,9 if small else 11,self.GOLD if selected else self.MUTED,True,"center",size-3)
                self.farm_boxes.append(("tool_opp_select",job,x,y,x+size,y+ih))
                self.farm_name_boxes.append((self.t("recipe_job_"+str(job)),x,y,x+size,y+ih))
            if not small:
                x=left+11*(size+gap)
                self.dash_button(x,y,min(right,x+max(55,size+10)),y+ih,self.tool_t("home"),"farm_home",size=11)
            y+=ih+(5 if small else 18)
        # Three values in one defined card; the level and min sales remain editable.
        field_h=34 if small else 76
        col=(width-2*pad)/3
        self.surface(left,y,right,y+field_h,card,radius=8)
        label_size=9 if small else 12
        field_label_y=y+(9 if small else 20)
        value_y=y+(25 if small else 44)
        label=self.t("recipe_job_"+str(self.opp_job))
        for i,k in enumerate(("job","level","minsales")):
            x=left+pad+i*col
            self.dash_text(x,field_label_y,self.tool_t(k),label_size,self.MUTED,width=col-4)
        ix=left+pad+(8 if small else 11)
        icon=15 if small else 22
        has_icon=self.image_icon("job",JOBS[self.opp_job],ix,value_y,icon)
        job_x=ix+icon/2+4 if has_icon else left+pad
        self.dash_text(job_x,value_y,label+(" ▾" if small else ""),12 if small else 18,self.TEXT,True,width=max(20,left+pad+col-job_x-4))
        if small:self.farm_boxes.append(("tool_opp_jobs",None,left,y,left+pad+col,y+field_h))
        default_level=(getattr(self.reader.avatar,"level",None) or 100) if self.reader.avatar.job==self.opp_job else 100
        for i,key,default in ((1,"opp_level",default_level),(2,"opp_min",5)):
            self.tool_field(key,default,left+pad+i*col,value_y-(9 if small else 14),col-8,active,height=17 if small else 28,font_size=9 if small else 14)
            entry,_=self.tool_fields[key]
            entry.configure(bg=card,fg=self.TEXT,insertbackground=self.TEXT,justify="left",font=self.dash_font(12 if small else 18,True))
        y+=field_h+(5 if small else 14)
        p=self.opp_progress
        busy=p is not None and not p.done
        quality=self.tool_t("auto") if self.opp_quality=="AUTO" else self.opp_quality
        qwidth=55 if small else 100
        self.dash_button(left,y,left+qwidth,y+button_h,quality,"tool_opp_quality",size=11)
        self.dash_button(left+qwidth+6,y,min(right,left+qwidth+6+(100 if small else 160)),y+button_h,self.tool_t("cancel" if busy else "search"),"tool_opp_stop" if busy else "tool_opp_start",size=11)
        if small and width>=186:
            self.dash_text(right,y+button_h/2,self.tool_t("opp_sample_short"),9,self.MUTED,False,"e",max(12,width-qwidth-112))
        y+=button_h+(4 if small else 22)
        try:key=(self.farm_world,self.opp_job,self.tool_integer("opp_level",100,1,100),self.tool_integer("opp_min",5,1,100),self.opp_quality if self.opp_job<16 else "NQ")
        except ValueError:key=None
        stale=p is not None and key!=self.opp_key
        notice=self.tool_notice or self.tool_t("sample")
        if p and not stale and any(row.partial for row in p.rows):notice=self.tool_t("sample")+" · "+self.tool_t("op_incomplete")
        if not small:
            self.dash_text(left,y,notice,12,self.MUTED,width=width)
            y+=17
        # Always expose the sample disclosure, including in the compact viewport.
        status_h=45 if small else 100
        self.surface(left,y,right,y+status_h,status_card,radius=8)
        self.farm_name_boxes.append((notice,left,y,right,y+status_h))
        if p is None or stale:
            status=self.tool_t("op_stale" if stale else "op_empty")
            self.dash_text(left+pad,y+status_h/2,status,12 if small else 16,self.GOLD if stale else self.TEXT,True,width=width-2*pad)
            return
        phase=p.phase
        title=self.tool_t("op_busy" if busy else "op_error" if phase=="error" else "op_paused" if phase=="cancelled" else "opp_done")
        title_color=self.GOLD if busy or phase=="cancelled" else self.DANGER if phase=="error" else self.SUCCESS
        self.dash_text(left+pad,y+(12 if small else 22),title,12 if small else 17,title_color,True,width=width-2*pad)
        progress=self.tool_t("opp_short_progress",checked=p.checked,shortlisted=p.shortlisted) if small and p.shortlisted else self.tool_t("op_progress",screened=p.screened,eligible=p.eligible,checked=p.checked,shortlisted=p.shortlisted)
        if p.failed:progress+=" · "+self.tool_t("op_errors",n=p.failed)
        self.dash_text(left+pad,y+(27 if small else 47),progress,9 if small else 12,self.MUTED,width=width-2*pad)
        if busy:
            frac=(p.checked/max(1,p.shortlisted)) if p.shortlisted else p.screened/max(1,p.eligible)
            track_y=y+(36 if small else 67);th=4 if small else 8
            self.surface(left+pad,track_y,right-pad,track_y+th,self.TRACK,radius=th/2)
            if frac>0:self.surface(left+pad,track_y,left+pad+max(3,(width-2*pad)*min(1,frac)),track_y+th,self.GOLD,radius=th/2)
        rows=p.rows
        y+=status_h+(5 if small else 14)
        if not rows:
            if not small:
                center_y=min(y+65,h-56)
                self.dash_text(w/2,center_y,self.tool_t(("opp_find" if self.opp_job<16 else "opp_finding_gather") if busy else "op_none"),18,self.TEXT,True,"center",width)
                if busy:self.dash_text(w/2,center_y+26,self.tool_t("opp_wait"),13,self.MUTED,False,"center",width)
            elif p.done:self.dash_text(left,y+8,self.tool_t("op_none"),10,self.MUTED,width=width)
            return
        self.dash_text(left,y+(6 if small else 9),self.tool_t("opp_count",n=len(rows)),11 if small else 15,self.TEXT,True,width=width)
        top=y+(15 if small else 25);rh=40 if small else 78;gap=5 if small else 14
        step=rh+gap
        cap=max(1,int((h-30-top+gap)//step))
        self.farm_scroll=min(self.farm_scroll,max(0,len(rows)-cap))
        catalog=self.recipe_catalog if self.opp_job<16 else self.resource_catalog
        for i,row in enumerate(rows[self.farm_scroll:self.farm_scroll+cap]):
            yy=top+i*step
            if yy+rh>h-27:break
            self.surface(left,yy,right,yy+rh,card,radius=7)
            ico=20 if small else 32
            ix=left+pad+ico/2
            icon_found=self.image_icon("item",row.item,ix,yy+rh/2,ico)
            name_x=ix+ico/2+4 if icon_found else left+pad
            margin_x=left+width*(.50 if small else .48)
            quality_x=left+width*(.79 if small else .82)
            name=catalog.name(row.item,self.language)
            self.dash_text(name_x,yy+(11 if small else 25),name,10 if small else 15,self.TEXT,True,width=max(10,margin_x-name_x-6))
            sale_num=lambda n:str(n)+("+" if row.partial else "")
            sales=(sale_num(row.sales_week)+" / "+sale_num(row.previous_week)) if small else self.tool_t("op_sales",now=sale_num(row.sales_week),prev=sale_num(row.previous_week))
            self.dash_text(name_x,yy+(27 if small else 45),sales,9 if small else 12,self.MUTED,width=max(10,margin_x-name_x-6))
            self.dash_text(margin_x,yy+(11 if small else 24),self.tool_t("opp_gross" if self.opp_job<16 else "opp_unit"),8 if small else 12,self.MUTED,width=quality_x-margin_x-4)
            self.dash_text(margin_x,yy+(27 if small else 51),self.tool_money(row.margin if self.opp_job<16 else row.unit_price),12 if small else 22,self.SUCCESS,True,width=quality_x-margin_x-4)
            self.dash_text(quality_x,yy+(11 if small else 25),row.quality,11 if small else 14,self.GOLD if row.quality=="HQ" else self.MUTED,True)
            self.dash_text(quality_x,yy+(27 if small else 45),f"Lv {row.level}",10 if small else 12,self.MUTED)
            self.farm_boxes.append(("tool_opp_result",(row.recipe_id,row.quality),left,yy,right,yy+rh))
            self.farm_name_boxes.append((name+" · "+self.tool_t("op_sales",now=sale_num(row.sales_week),prev=sale_num(row.previous_week))+" · "+self.tool_money(row.margin if self.opp_job<16 else row.unit_price),left,yy,right,yy+rh))
        self.draw_scrollbar("farm_scroll",w-6,top,h-29,len(rows),cap)
    def draw_craft_plan(self,button,active):
        w=self.W;h=self.H-self.footer_extra();r=self.current_tool_recipe()
        if not r:return
        self.text(12,102,self.fit(self.recipe_catalog.name(r.result,self.language),w-112,10,True),self.WARM,10,True)
        if r.hq:button(w-64,91,w-12,self.plan_quality,"tool_plan_quality")
        self.tool_cell(self.tool_t("desired"),12,w*.19,126,self.MUTED)
        self.tool_field("plan_qty",r.quantity,w*.20,116,w*.14,active)
        self.tool_cell(self.tool_t("buyfee"),w*.35,w*.52,126,self.MUTED)
        self.tool_field("plan_buy",5,w*.53,116,w*.12,active)
        self.tool_cell(self.tool_t("sellfee"),w*.66,w*.83,126,self.MUTED)
        self.tool_field("plan_sell",5,w*.84,116,w*.12,active)
        try:
            qty=self.tool_integer("plan_qty",r.quantity,1,99999)
            buyer=self.tool_percent("plan_buy",5);seller=self.tool_percent("plan_sell",5)
            prices={};owned={}
            for item,_ in r.ingredients:
                q=None if item in self.recipe_catalog.untradeable else self.market.request(self.farm_world,item,"NQ")
                prices[item,"NQ"]=q.ask if q else None
                try:owned[item]=self.tool_integer("own_"+str(item),0,0,999999)
                except ValueError:owned[item]=0
            result=None if r.result in self.recipe_catalog.untradeable else self.market.request(self.farm_world,r.result,self.plan_quality)
            prices[r.result,self.plan_quality]=result.mean if result else None
            plan=build_plan(r,self.recipe_catalog,prices,qty,owned=owned,result_quality=self.plan_quality,buyer_fee=buyer,seller_fee=seller)
        except (ValueError,TypeError,OverflowError):
            self.text(12,148,self.fit(self.tool_t("invalid"),w-24,9),self.GOLD,9);return
        self.text(12,144,self.fit(self.tool_t("plan_batch",crafts=plan.crafts,produced=plan.produced,surplus=plan.surplus),w-24,8,True),self.WARM,8,True)
        cw=(w-32)/3
        metrics=((self.tool_t("plan_expense"),plan.cash_cost,self.TEXT),(self.tool_t("plan_revenue"),plan.net_revenue,self.WARM),(self.tool_t("plan_profit"),plan.economic_margin,self.SUCCESS if plan.economic_margin is not None and plan.economic_margin>=0 else self.DANGER))
        for i,(label,n,color) in enumerate(metrics):self.metric_card(12+i*(cw+4),154,cw,33,label,self.tool_money(n),color)
        self.text(12,194,self.fit(self.tool_t("plan_cashprofit")+" : "+self.tool_money(plan.cash_margin),w-24,8),self.MUTED,8)
        top=220
        if h>=375:
            self.text(12,207,self.fit(self.tool_notice or self.tool_t("plan_note"),w-24,7),self.MUTED,7)
            top=236
        self.text(12,top-12,self.fit(self.tool_t("plan_materials"),w-132,8,True),self.WARM,8,True)
        copy="\n".join(f"{line.to_buy} x {self.recipe_catalog.name(line.item,self.language)}" for line in plan.lines if line.to_buy)
        if copy:button(w-105,top-24,w-12,self.tool_t("plan_copy"),"tool_plan_copy",copy)
        self.surface(12,top,w-12,top+21,self.CARD,radius=4)
        xs=[12,w*.45,w*.60,w*.76,w-12]
        for j,label in enumerate((self.t("farm_resource"),self.tool_t("plan_need"),self.tool_t("plan_stock"),self.tool_t("plan_buy"))):self.tool_cell(label,xs[j],xs[j+1],top+10,self.MUTED,True,"w" if j==0 else "center")
        row_top=top+24;step=self.row_step(34);cap=max(1,(h-31-row_top)//step)
        self.farm_scroll=min(self.farm_scroll,max(0,len(plan.lines)-cap))
        for i,line in enumerate(plan.lines[self.farm_scroll:self.farm_scroll+cap]):
            y=row_top+i*step
            if y+step>h-29:break
            self.surface(12,y,w-12,y+step-2,self.ROW,radius=4)
            name=self.recipe_catalog.name(line.item,self.language)
            self.tool_cell(name,xs[0],xs[1],y+9+self.row_pad(),self.TEXT,True)
            status=self.tool_t("plan_"+("miss" if line.status=="unpriced" else line.status)) if line.status!="priced" else self.tool_money(line.estimated_cost)
            self.tool_cell(status,xs[0],xs[1],y+23+self.row_pad(),self.MUTED)
            self.tool_cell(line.required,xs[1],xs[2],y+16+self.row_pad(),self.TEXT,False,"center")
            self.tool_field("own_"+str(line.item),0,xs[2]+3,y+6+self.row_pad(),xs[3]-xs[2]-6,active)
            self.tool_cell(line.to_buy,xs[3],xs[4],y+16+self.row_pad(),self.GOLD,True,"center")
            self.farm_name_boxes.append((name+" · "+status,12,y,xs[1],y+step-2))
        self.draw_scrollbar("farm_scroll",w-9,row_top,h-30,len(plan.lines),cap)
    def draw_craft_coach(self,button,active):
        w=self.W;h=self.H-self.footer_extra();r=self.current_tool_recipe()
        if not r:return
        self.text(12,103,self.fit(self.recipe_catalog.name(r.result,self.language),w-110,10,True),self.WARM,10,True)
        try:
            from engine.craft_coach import recipe_stats
            stats=recipe_stats(r.id)
        except (ImportError,ValueError):stats=None
        if stats is None:self.text(12,125,self.tool_t("unavailable"),self.MUTED,9);return
        if stats.expert or stats.adjustable:self.text(12,125,self.fit(self.tool_t("coach_expert"),w-24,9),self.GOLD,9);return
        if self.craft_coach_view=="input":
            self.apply_live_craft_stats(r)
            self.text(12,119,self.fit(self.tool_t("coach_stats",progress=stats.difficulty,quality=stats.quality,durability=stats.durability),w-24,8),self.MUTED,8)
            col=(w-32)/2
            fields=(("craft_level","level_input",""),("craft_craftsmanship","craftsmanship",""),("craft_control","control",""),("craft_cp","cp",""),("craft_initial","initial","0"))
            for i,(key,label,default) in enumerate(fields):
                x=12+(i%2)*(col+8);y=132+(i//2)*25
                self.tool_cell(self.tool_t(label),x,x+col*.57,y+10,self.MUTED)
                self.tool_field(key,default,x+col*.58,y,col*.42,active)
            button(12+col+8,182,w-12,("✓ " if self.craft_coach_manip else "")+self.tool_t("manipulation"),"tool_craft_manip")
            button(12,208,w-12,self.tool_t("calc"),"tool_craft_calc")
            snap=getattr(self.reader.avatar,"craft_stats",None)
            live=bool(snap and snap[0]==r.job==self.reader.avatar.job)
            token="craft_stats_live" if live and self.craft_live_source=="live" else "craft_stats_edit" if self.craft_live_source=="edit" else "craft_stats_saved" if self.craft_live_source in ("saved","live") else "craft_stats_manual"
            self.text(12,240,self.fit(self.tool_notice or self.tool_t(token),w-(140 if live else 24),8),self.GOLD if live else self.MUTED,8)
            if live:button(w-124,230,w-12,self.tool_t("craft_stats_refresh"),"tool_craft_refresh")
            self.text(12,261,self.fit(self.tool_t("coach_trial"),w-24,8),self.MUTED,8)
            if not live and h>=320:
                decoder=getattr(getattr(self.reader,"live",None),"decoder",None)
                diag=getattr(decoder,"craft_diagnostics",{})
                self.text(12,279,self.fit(self.tool_t("craft_stats_diag",seen=diag.get("received",0),decoded=diag.get("decoded",0),unassigned=diag.get("unattributed",0)),w-24,7),self.MUTED,7)
            return
        button(w-96,91,w-12,self.tool_t("edit"),"tool_craft_edit")
        result=self.craft_coach_result
        if self.craft_coach_busy:
            self.draw_loader(19,125,6);self.text(32,125,self.fit(self.tool_t("coach_busy"),w-44,9),self.WARM,9);return
        if result is None:self.text(12,125,self.fit(self.tool_t("coach_no_plan"),w-24,9),self.MUTED,9);return
        label=self.tool_t("coach_ready" if result.complete else "coach_no_plan")
        self.text(12,120,self.fit(label,w-24,9,True),self.SUCCESS if result.complete else self.GOLD,9,True)
        final_durability=result.steps[-1].durability if result.steps else stats.durability
        zero_final=result.complete and final_durability==0
        self.text(12,136,self.fit(self.tool_t("coach_stats",progress=f"{result.progress}/{stats.difficulty}",quality=f"{result.quality}/{stats.quality}",durability=f"{final_durability}/{stats.durability}"),w-24,8),self.TEXT,8)
        lang=self.language
        copy="\n".join(f"{i+1}. {step.label(lang)}" for i,step in enumerate(result.steps))
        if copy and result.complete:button(w-125,146,w-12,self.tool_t("coach_copy"),"tool_craft_copy",copy)
        self.text(12,176,self.fit(self.tool_notice or self.tool_t("coach_trial"),w-24,7),self.MUTED,7)
        rule=self.tool_t("coach_zero_final" if zero_final else "coach_durability_rule")
        self.text(12,191,self.fit(rule,w-24,8,True),self.SUCCESS if zero_final else self.MUTED,8,True)
        top=205;step_h=self.row_step(31);cap=max(1,(h-32-top)//step_h)
        self.farm_scroll=min(self.farm_scroll,max(0,len(result.steps)-cap))
        for i,step in enumerate(result.steps[self.farm_scroll:self.farm_scroll+cap]):
            y=top+i*step_h
            if y+step_h>h-30:break
            self.surface(12,y,w-12,y+step_h-2,self.ROW,radius=4)
            self.text(19,y+9+self.row_pad(),self.fit(f"{self.farm_scroll+i+1}. {step.label(lang)}",w-38,9,True),self.WARM,9,True)
            index=self.farm_scroll+i
            previous=result.steps[index-1].durability if index else stats.durability
            line=f"{self.tool_t('coach_progress')} {step.progress} | {self.tool_t('coach_quality')} {step.quality} | {self.tool_t('coach_durability')} {previous}→{step.durability} | {self.tool_t('cp')} {step.cp}"
            color=self.SUCCESS if zero_final and index==len(result.steps)-1 else self.MUTED
            self.text(19,y+22+self.row_pad(),self.fit(line,w-38,8),color,8)
        self.draw_scrollbar("farm_scroll",w-9,top,h-30,len(result.steps),cap)
