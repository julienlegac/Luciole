"""All tests use synthetic game events and temporary, in-memory state."""
# SPDX-License-Identifier: GPL-3.0-only
import ast
import json
from pathlib import Path
import runpy
import string
import sys
import unittest
import tempfile
from unittest.mock import patch, mock_open, Mock

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
APP=runpy.run_path(str(ROOT/"Luciole.pyw"))
LAB=APP["LAB"]
GATHER=APP["GATHER"]

class OfflineTests(unittest.TestCase):
    def test_visible_catalog_rows_show_unit_price(self):
        from engine.recipes import Recipe
        from types import SimpleNamespace
        o=object.__new__(APP["Overlay"])
        o.canvas=Mock();o.W=400;o.H=330;o.language="en"
        o.recipe_job=9;o.recipe_id=None;o.recipe_query="";o.recipe_favorites_only=False
        o.recipe_high_only=False;o.recipe_expanded={41};o.recipe_auto_groups={41}
        o.farm_world="Moogle";o.recipe_group_query=("",False,False,"Moogle",9)
        o.farm_scroll=0;o.recipe_favorites=set();o.farm_boxes=[];o.farm_name_boxes=[]
        o.render_recipe_search=Mock();o.draw_scrollbar=Mock();o.image_icon=Mock(return_value=True)
        o.text=Mock();o.fit=lambda label,*args:label
        rows=[Recipe(i,9,42,100+i,3,True,()) for i in range(1,5)]
        catalog=Mock();catalog.recipes={r.id:r for r in rows};catalog.find.return_value=rows
        catalog.untradeable={103};catalog.name.side_effect=lambda item,lang:f"Item {item}"
        o.recipe_catalog=o.resource_catalog=catalog
        o.market=Mock();o.market.demand.return_value=None;o.market.demand_pending=set()
        o.market.request.side_effect=lambda world,item,quality:SimpleNamespace(mean=1234) if item==101 else None
        o.market.status.return_value="..."
        for category in ("craft","gather"):
            o.recipe_category=category;o.market.request.reset_mock();o.text.reset_mock()
            o.draw_recipes(Mock())
            labels=[c.args[2] for c in o.text.call_args_list]
            self.assertIn("Lv. 42 | "+("NQ " if category=="craft" else "")+"1 234 G/u",labels)
            self.assertIn("Lv. 42 | ...",labels)
            self.assertIn("Lv. 42 | Untradeable",labels)
            self.assertEqual([c.args for c in o.market.request.call_args_list],
                             [("Moogle",101,"NQ"),("Moogle",102,"NQ")])
    def test_role_tab_order_and_preference_recovery(self):
        normalize=APP["normalize_role_tabs"];reorder=APP["reordered_role_tabs"]
        default=[0,2,1,3,4,5]
        self.assertEqual(normalize(None),default)
        self.assertEqual(normalize([5,True,5,"2",-1,3]),[5,3,0,2,1,4])
        self.assertEqual(reorder(default,1,0),[1,0,2,3,4,5])
        self.assertEqual(reorder(default,0,5),[2,1,3,4,5,0])
        self.assertEqual(reorder(default,0,None),default)
        self.assertEqual(reorder([0,5,2,1,3,4],4,0,False),[4,5,0,2,1,3])
        self.assertEqual(reorder(default,5,0,False),default)

    def test_role_tab_click_drag_cancel_and_keyboard(self):
        from types import SimpleNamespace
        o=object.__new__(APP["Overlay"])
        o.canvas=Mock();o.W=400;o.mode=0;o.role_drag=None;o.role_tab_order=[0,2,1,3,4,5]
        o.display=dict(APP["DISPLAY_DEFAULTS"]);o.display["show_mvp"]=True
        o.edit=True;o.recipe_editing=False;o.minimized=False;o.settings_open=False;o.history_open=False
        o.window_boxes=[];o.main_tab_boxes=[];o.scrollbars=[];o.credit_boxes=[]
        o.detail_key="old";o.detail_session=object();o.farm_previous_mode=0
        o.language="en";o.text=Mock();o.fit=lambda label,*args:label;o.rule=Mock();o.save=Mock()
        o.draw=o.draw_role_tabs
        o.draw()
        def point(i,y=78):
            box=o.role_tab_boxes[i]
            return SimpleNamespace(x=(box[1]+box[3])/2,y=y)
        o.mouse_down(point(2));o.mouse_up(point(2))
        self.assertEqual(o.mode,1);self.assertIsNone(o.detail_key);o.save.assert_not_called()
        o.mouse_down(point(5));o.mouse_move(point(0))
        self.assertEqual([box[0] for box in o.role_tab_boxes],[5,0,2,1,3,4])
        self.assertEqual(o.role_tab_order,[0,2,1,3,4,5])
        o.mouse_up(point(0))
        self.assertEqual(o.mode,1);self.assertEqual(o.role_tab_order,[5,0,2,1,3,4]);o.save.assert_called_once()
        o.mouse_down(point(0));o.mouse_move(point(4));o.mouse_up(point(4,170))
        self.assertEqual(o.role_tab_order,[5,0,2,1,3,4]);o.save.assert_called_once()
        o.cycle(1);self.assertEqual(o.mode,3)
        o.cycle(-1);self.assertEqual(o.mode,1)
        o.display["show_mvp"]=False;o.draw()
        self.assertEqual([box[0] for box in o.role_tab_boxes],[0,2,1,3,4])
        o.mouse_down(point(4));o.mouse_move(point(0));o.mouse_up(point(0))
        self.assertEqual(o.role_tab_order,[5,4,0,2,1,3])
        o.display["show_mvp"]=True;o.draw()
        self.assertEqual([box[0] for box in o.role_tab_boxes],o.role_tab_order)

    def test_rank_highlight_identity_and_rendering(self):
        from types import SimpleNamespace
        Session=APP["Session"]
        own="10000001";other="10000002"
        ss=Session("1","Zone",100,local_id=own,names={own:"Same name",other:"Same name"},jobs={own:32,other:34},party={own,other})
        ss.hostile=[100,110];ss.events=[(101,own,"damage",500),(102,own,"single",1),(103,other,"damage",700)]
        rows=ss.ranked()
        self.assertEqual([v["key"] for v in APP["all_players"](rows) if v["is_local"]],[own])
        for kind in ("DPS","TANK","HEAL"):
            self.assertEqual([v["key"] for v in APP["role_ranking"](rows,kind) if v["is_local"]],[own])
        self.assertEqual([v["key"] for v in APP["mvp_ranking"](rows) if v["is_local"]],[own])
        ss.local_id=""
        self.assertFalse(any(v["is_local"] for v in APP["all_players"](ss.ranked())))
        ss.local_id=own
        o=object.__new__(APP["Overlay"])
        o.canvas=Mock();o.W=400;o.H=600;o.language="en";o.reader=SimpleNamespace(selected=ss)
        o.display=dict(APP["DISPLAY_DEFAULTS"]);o.rank_scroll={};o.mvp_scroll=0;o.rank_regions=[];o.global_sort_boxes=[];o.row_boxes=[]
        o.global_sort="dps";o.global_desc=True;o.job_badge=Mock();o.text=Mock();o.fit=lambda label,*args:label
        o.draw_scrollbar=Mock();o.rule=Mock();o.root=None
        has_highlight=lambda:sum(call.kwargs.get("fill")==o.OWN_BG for call in o.canvas.create_rectangle.call_args_list)
        o.draw_global(rows,145,False);self.assertEqual(has_highlight(),1)
        o.canvas.reset_mock();o.draw_mvp(ss,rows,145,False);self.assertEqual(has_highlight(),1)
        # Each role leaderboard uses the exact same local actor marker.
        with patch("tkinter.font.Font") as font:
            font.return_value.measure.return_value=50
            for kind in ("DPS","TANK","HEAL"):
                o.canvas.reset_mock()
                o.section(kind,APP["role_ranking"](rows,kind),2,12,145,376,60,24,False)
                self.assertEqual(has_highlight(),1)

    def test_role_tab_persistence(self):
        from types import SimpleNamespace
        o=object.__new__(APP["Overlay"])
        o.preview=False;o.smoke=False;o.maximized=False;o.W=400;o.H=600
        o.offset=None;o.detached=False;o.desktop_pos=None;o.bindings=dict(APP["DEFAULT_KEYS"])
        o.opacity=.94;o.language="fr";o.show_avatar=True;o.avatar_gender="m";o.display=dict(APP["DISPLAY_DEFAULTS"])
        o.farm_world="Moogle";o.coach_identity=None;o.recipe_favorites=set();o.role_tab_order=[5,1,0,2,3,4]
        with tempfile.TemporaryDirectory() as d:
            o.SETTINGS=Path(d)/"settings.json";o.save()
            settings=json.loads(o.SETTINGS.read_text(encoding="utf-8"))
            self.assertEqual(APP["normalize_role_tabs"](settings["role_tab_order"]),o.role_tab_order)
            self.assertEqual(settings["farm_world"],"Moogle")

    def test_synthetic_decoder(self):
        LAB.self_test()

    def test_luciole_version_status_independent_of_deucalion(self):
        checker=APP["ReleaseCheck"]("1.4.1",APP["LUCIOLE_RELEASE_API"])
        with patch("urllib.request.urlopen",mock_open(read_data=b'{"tag_name":"v1.5.0","draft":false,"prerelease":false}')) as call:
            checker.check()
        self.assertEqual(checker.state,"newer")
        self.assertEqual(checker.latest,"1.5.0")
        self.assertEqual(call.call_args.args[0].full_url,APP["LUCIOLE_RELEASE_API"])
        self.assertEqual(APP["ReleaseCheck"]().installed,APP["DEUCALION_INSTALLED"])

    def test_update_panel_fits_minimum_window(self):
        o=object.__new__(APP["Overlay"])
        o.canvas=Mock();o.W=300;o.H=250;o.language="fr";o.settings_tab="updates"
        o.text=Mock();o.fit=lambda label,*args:label
        o.release=APP["ReleaseCheck"]();o.release.latest="1.5.1";o.release.state="current"
        o.luciole_release=APP["ReleaseCheck"]("1.4.1",APP["LUCIOLE_RELEASE_API"])
        o.luciole_release.latest="1.5.0";o.luciole_release.state="newer"
        o.draw_settings()
        labels=[x.args[2] for x in o.text.call_args_list]
        self.assertIn("LUCIOLE",labels);self.assertIn("DEUCALION",labels)
        self.assertTrue(any("1.5.0" in str(x) for x in labels))
        self.assertTrue(any("Luciole.exe" in str(x) for x in labels))
        self.assertLess(max(x.args[1] for x in o.text.call_args_list),o.H)

    def test_complete_locales(self):
        self.assertEqual(len(APP["LANGUAGES"]),100)
        self.assertEqual(len(APP["I18N"]),239)
        fmt=string.Formatter()
        for lang in APP["LANGUAGES"]:
            country=APP["LOCALE_META"][lang][0]
            self.assertTrue((ROOT/"engine"/"locales"/"flags"/(country+".png")).is_file(),lang)
            for key,source in APP["I18N"].items():
                values={n:(100 if spec else "Example") for _,n,spec,_ in fmt.parse(source[1]) if n is not None}
                self.assertTrue(APP["tr"](lang,key,**values),(lang,key))

    def test_personal_review_uses_only_own_observed_actions(self):
        Session=APP["Session"];key="10000001";other="10000002"
        ss=Session("1110","Fixture",100,local_id=key,party={key,other},jobs={key:32,other:24})
        ss.official=[(100,140),(200,230)]
        ss.skill_events=[(101,key,123,"damage",100,0),(101,key,123,"damage",200,0),
                         (103,key,124,"heal",300,0),(111,key,125,"damage",1,0),
                         (115,key,7,"damage",9,0),(135,other,123,"damage",900,0),
                         (201,key,123,"damage",100,0),(204,key,124,"heal",100,0)]
        ss.events=[(112,key,"deaths",1),(113,other,"deaths",1)]
        v=ss.personal_summary()
        self.assertEqual(v["count"],5)
        self.assertAlmostEqual(v["rate"],5*60/70)
        self.assertEqual(v["longest"],8)
        self.assertEqual(v["gaps"],1)
        self.assertEqual(v["deaths"],1)
        ss.local_id="";self.assertIsNone(ss.personal_summary())

    def test_coach_filters_jobs_and_unavailable_records(self):
        store=APP["HistoryStore"](offline=True)
        try:
            for i,(job,rate,ko) in enumerate((("DRK",20,0),("SAM",60,1),("DRK",None,1),("DRK",30,0))):
                summary=dict(job=job,rate=rate,longest=8,deaths=ko)
                data=dict(local_id="10000001",personal=summary,zone_id="1110")
                store.db.execute("INSERT INTO battles VALUES (?,?,?,?,?,?)",(str(i),i,"Fixture",60,1,json.dumps(data)))
            store.db.execute("INSERT INTO battles VALUES (?,?,?,?,?,?)",("legacy",10,"Fixture",60,1,"{}"))
            total,records=store.coach_records();self.assertEqual(total,5);self.assertEqual(len(records),4)
            rows,stats=APP["coach_job_stats"](records,"DRK")
            self.assertEqual(len(rows),3);self.assertEqual(stats["without_ko"],2)
            self.assertEqual(stats["rate"],25);self.assertEqual(stats["samples"],2)
            self.assertEqual(APP["coach_job_stats"](records,"SAM")[1]["rate"],60)
        finally:store.close()

    def test_coach_recovers_only_matching_legacy_player(self):
        store=APP["HistoryStore"](offline=True)
        try:
            local=dict(id="10000001",name="Local fixture",job="DRK",type="player",deaths=1,single=8)
            other=dict(id="10000002",name="Other fixture",job="SAM",type="player",deaths=0)
            wrong=dict(local,name="Different fixture")
            for i,actors in enumerate(([local,other],[wrong,other])):
                store.db.execute("INSERT INTO battles VALUES (?,?,?,?,?,?)",(str(i),i,"Fixture",60,2,json.dumps(dict(actors=actors))))
            self.assertEqual(len(store.coach_records()[1]),0)
            self.assertIn(("10000001","Local fixture",1),store.coach_candidates())
            total,rows=store.coach_records([("10000001","Local fixture")])
            self.assertEqual(total,2);self.assertEqual(len(rows),1);v=rows[0]["summary"]
            self.assertEqual(v["job"],"DRK");self.assertEqual(v["deaths"],1);self.assertIsNone(v["rate"]);self.assertTrue(v["legacy"])
        finally:store.close()

    def test_native_taskbar_icons(self):
        u=Mock();u.GetSystemMetrics.return_value=32;u.LoadImageW.side_effect=[123,456]
        icons=APP["load_window_icons"](u,ROOT/"collector"/"Luciole-blue.ico")
        self.assertEqual(icons,{0:123,1:456})
        APP["apply_window_icons"](u,99,icons)
        self.assertEqual([x.args for x in u.SendMessageW.call_args_list],[(99,0x0080,0,123),(99,0x0080,1,456)])

    def test_detached_geometry_with_negative_monitor_coordinates(self):
        clamp=APP["clamp_desktop"]
        self.assertEqual(clamp(-1800,40,400,600,(-1920,0,0,1040)),(-1800,40))
        self.assertEqual(clamp(-2050,990,400,600,(-1920,0,0,1040)),(-1920,440))
        self.assertEqual(clamp(2200,90,400,500,(1920,0,3840,1040)),(2200,90))
        self.assertEqual(clamp(3900,-50,400,500,(1920,0,3840,1040)),(3440,0))

    def test_detached_maximize_restore_and_reattach(self):
        o=object.__new__(APP["Overlay"])
        o.detached=False;o.desktop_pos=None;o.last_geom=(840,100,400,600)
        o.W,o.H=400,600;o.offset=(840,100);o.normal_layout=None
        o.minimized=False;o.maximized=False;o.preview=False;o.visible=True;o.enabled=True;o.edit=True;o.hwnd=10
        o.drag=o.scroll_drag=None;o.opacity_drag=False;o.game_hwnd=None;o.game_bounds=(0,0,1920,1080)
        o.u=Mock();o.u.GetForegroundWindow.return_value=7
        o.draw=Mock();o.save=Mock();o.apply_geometry=Mock()
        o.monitor_area=lambda work=True:(-1920,0,0,1040 if work else 1080)
        o.toggle_detached()
        self.assertTrue(o.detached)
        # Dragging to a left monitor preserves signed absolute coordinates.
        o.desktop_pos=(-1600,200);o.position()
        o.apply_geometry.assert_called_with(-1600,200,400,600)
        o.toggle_maximize()
        self.assertEqual((o.W,o.H),(1920,1080))
        o.apply_geometry.assert_called_with(-1920,0,1920,1080)
        o.toggle_maximize()
        self.assertEqual((o.W,o.H),(400,600))
        o.apply_geometry.assert_called_with(-1600,200,400,600)
        o.toggle_detached()
        self.assertFalse(o.detached)
        self.assertEqual(o.desktop_pos,(-1600,200))
        self.assertEqual(o.offset,(840,100))

    def test_combat_metrics(self):
        reader=APP["Reader"](offline=True)
        try:
            a,b,c,npc=0x10000001,0x10000002,0x10000003,0x40000001
            reader.start_live_session(100)
            for actor,name,job in ((a,"DPS fixture",34),(b,"Tank fixture",32),(c,"Heal fixture",24)):
                reader.feed(LAB.Identity(100000,actor,name,job))
                reader.feed(LAB.Effect(101000,actor,npc,7,actor,"damage",5000,True,True))
                reader.feed(LAB.Effect(111000,actor,npc,7,actor+1,"damage",5000,False,False))
            reader.feed(LAB.Effect(111000,npc,b,7,8,"damage",2000))
            reader.feed(LAB.Effect(111000,c,b,123,9,"heal",5000))
            ranks=reader.current.ranked()
            self.assertEqual(ranks["DPS"][0]["dps"],1000)
            self.assertEqual(ranks["DPS"][0]["crit_pct"],50)
            self.assertEqual(ranks["TANK"][0]["dtps"],200)
            self.assertEqual(ranks["HEAL"][0]["hps"],500)
            self.assertIsNone(ranks["HEAL"][0]["overheal"])
            reader.history.save(reader.current)
            self.assertEqual(reader.history.count(),1)
        finally:
            reader.history.close()

    def test_dungeon_keeps_session_and_fresh_names(self):
        reader=APP["Reader"](offline=True)
        a,b,npc=0x10000001,0x10000002,0x40000001
        # Aetherochemical Research Facility, paired prepare/init and internal same-duty transitions.
        reader.duties={1110:38,1111:38,510:101}
        try:
            reader.feed(LAB.Zone(100000,a,1110))
            reader.feed(LAB.Zone(100100,a,1110,"init"))
            reader.feed(LAB.Identity(100200,a,"Local fixture",34,True))
            reader.feed(LAB.Identity(100300,b,"Tank fixture",32))
            reader.feed(LAB.NpcIdentity(100400,npc,123))
            reader.feed(LAB.Effect(101000,a,npc,7,1,"damage",500))
            reader.feed(LAB.Effect(105000,b,npc,7,2,"damage",250))
            reader.feed(LAB.Death(105100,npc))
            original=reader.current
            reader.model.names[0x10000003]="Restored fixture"
            reader.model.cached.add(0x10000003)
            reader.feed(LAB.Zone(135000,a,1110))
            reader.feed(LAB.Zone(135100,a,1110,"init"))
            self.assertIs(reader.current,original)
            self.assertEqual(reader.model.names[a],"Local fixture")
            self.assertEqual(reader.model.names[b],"Tank fixture")
            self.assertNotIn(npc,reader.model.names)
            self.assertNotIn(0x10000003,reader.model.names)
            reader.feed(LAB.Effect(136000,a,npc,7,1,"damage",750))
            reader.feed(LAB.Effect(137000,b,npc,7,2,"damage",350))
            reader.feed(LAB.Death(137100,npc))
            reader.feed(LAB.Effect(170000,a,npc,7,3,"damage",250))
            self.assertIs(reader.current,original)
            reader.feed(LAB.Zone(180000,a,1111))
            reader.feed(LAB.Zone(180100,a,1111,"init"))
            self.assertIs(reader.current,original)
            self.assertEqual(original.ranked()["DPS"][0]["damage"],1500)
            self.assertEqual(original.ranked()["TANK"][0]["damage"],600)
            self.assertEqual(original.ranked()["DPS"][0]["name"],"Local fixture")
            reader.feed(LAB.Zone(190000,a,507))
            self.assertIsNot(reader.current,original)
            self.assertEqual(reader.current.duty_id,0)
            self.assertNotIn(b,reader.model.names)
            self.assertEqual(reader.history.count(),1)
            reader.feed(LAB.Identity(190100,a,"Local fixture",34,True))
            reader.feed(LAB.Effect(191000,a,npc,7,1,"damage",90))
            outdoor=reader.current
            reader.feed(LAB.Death(192000,npc))
            reader.feed(LAB.Effect(225000,a,npc,7,2,"damage",100))
            self.assertIsNot(reader.current,outdoor)
            self.assertEqual(reader.current.ranked()["DPS"][0]["damage"],100)
        finally:reader.history.close()

    def test_role_rankings_and_global_mvp(self):
        rows=[dict(key=str(i),name=n,job=j,role=r,dps=d,hps=h,heal=h,ehps=e,single=t,deaths=k)
              for i,(n,j,r,d,h,e,t,k) in enumerate((
              ("DPS A","SAM","DPS",100,0,None,0,0),
              ("DPS B","RDM","DPS",50,15,12,0,1),
              ("Tank","DRK","TANK",25,0,None,20,0),
              ("Heal","WHM","HEAL",20,200,40,0,0)))]
        ranks={r:[v for v in rows if v["role"]==r] for r in ("DPS","TANK","HEAL")}
        ranks["COMP"]=[]
        for r,first in (("DPS","DPS A"),("TANK","Tank"),("HEAL","Heal")):
            result=APP["role_ranking"](ranks,r)
            self.assertEqual(len(result),4)
            self.assertEqual(result[0]["name"],first)
        self.assertEqual(APP["heal_metric"](rows),"ehps")
        top=APP["mvp_ranking"](ranks)
        self.assertLessEqual(len(top),4)
        self.assertEqual(top[0]["name"],"DPS A")
        self.assertAlmostEqual(top[0]["mvp_score"],100*(4/3)**.5)
        self.assertEqual(top[1]["role"],"TANK")
        self.assertTrue(all(v["mvp_score"]>0 for v in top))
        rows[-1]["ehps"]=None
        self.assertEqual(APP["heal_metric"](rows),"hps")

    def test_mvp_role_baselines_and_support_damage(self):
        def row(name,job,role,dps,hps,single,deaths=0):
            return dict(name=name,job=job,role=role,dps=dps,hps=hps,heal=hps,ehps=None,single=single,deaths=deaths)
        # 2 tanks (main/off), 2 healers and four DPS with comparable output.
        ranks={"TANK":[row("Main","DRK","TANK",270,70,15),row("Off","PLD","TANK",500,150,1)],
               "HEAL":[row("Heal A","WHM","HEAL",275,780,2),row("Heal B","AST","HEAL",150,325,2)],
               "DPS":[row("DPS A","VPR","DPS",750,30,2),row("DPS B","SAM","DPS",640,0,2),
                      row("DPS C","MCH","DPS",615,0,2),row("DPS D","DRG","DPS",540,8,0)],"COMP":[]}
        result=APP["mvp_ranking"](ranks)
        by_name={v["name"]:v["mvp_score"] for v in result}
        self.assertIn("DPS A",by_name)
        self.assertLess(max(by_name.values())-by_name["DPS A"],20)
        self.assertGreater(by_name["DPS A"],100)
        self.assertTrue(all(0<v<=150 for v in by_name.values()))
        # Identical role DPS should remain 100 no matter how much damage the
        # support jobs contribute. Death penalty applies to all roles.
        ranks["DPS"]=[row("Equal A","SAM","DPS",500,0,0),row("Equal B","VPR","DPS",500,0,0,1)]
        ranks["TANK"]=[row("Tank","DRK","TANK",9999,0,10)]
        ranks["HEAL"]=[row("Heal","WHM","HEAL",9999,500,0)]
        result=APP["mvp_ranking"](ranks);by_name={v["name"]:v["mvp_score"] for v in result}
        self.assertAlmostEqual(by_name["Equal A"],100)
        self.assertAlmostEqual(by_name["Equal B"],100/1.1)

    def test_heal_result_only_when_unambiguous(self):
        reader=APP["Reader"](offline=True)
        a,b,npc=0x10000001,0x10000002,0x40000001
        try:
            reader.feed(LAB.Identity(100000,a,"Healer fixture",24,True))
            reader.feed(LAB.Identity(100000,b,"Tank fixture",32))
            reader.feed(LAB.Effect(100000,b,npc,7,1,"damage",200))
            # 300 missing HP, raw 500 heal: useful 300, 40% overheal.
            reader.feed(LAB.State(101000,b,700,1000,None,None))
            reader.feed(LAB.Effect(101100,a,b,123,2,"heal",500))
            reader.feed(LAB.State(101200,b,1000,1000,None,None,sequence=2))
            row=reader.current.ranked()["HEAL"][0]
            self.assertAlmostEqual(row["overheal"],40)
            self.assertAlmostEqual(row["ehps"],300/reader.current.duration())
            # At full HP, a confirmed heal is 100% overheal.
            reader.feed(LAB.Effect(101300,a,b,123,3,"heal",500))
            reader.feed(LAB.State(101400,b,1000,1000,None,None,sequence=3))
            self.assertAlmostEqual(reader.current.ranked()["HEAL"][0]["overheal"],70)
            # Competing damage before the result means calculation is unknown.
            reader.feed(LAB.Effect(101500,a,b,123,4,"heal",500))
            reader.feed(LAB.Effect(101550,npc,b,7,5,"damage",100))
            reader.feed(LAB.State(101600,b,1000,1000,None,None,sequence=4))
            row=reader.current.ranked()["HEAL"][0]
            self.assertIsNone(row["overheal"])
            self.assertIsNone(row["ehps"])
            self.assertAlmostEqual(row["overheal_sample"],70)
            self.assertAlmostEqual(row["heal_coverage"],100*1000/1500)
            reader.history.save(reader.current)
            saved=reader.history.db.execute("SELECT data FROM battles").fetchone()
            actor=next(v for v in json.loads(saved[0])["actors"] if v["id"]==LAB.actor_id(a))
            self.assertAlmostEqual(actor["overheal_sample"],70)
            self.assertIsNone(actor["ehps"])
        finally:reader.history.close()

    def test_matched_full_result_below_cap_without_prior_snapshot(self):
        reader=APP["Reader"](offline=True)
        a,b,npc=0x10000001,0x10000002,0x40000001
        try:
            reader.feed(LAB.Identity(100000,a,"Fixture healer",24,True))
            reader.feed(LAB.Identity(100000,b,"Fixture tank",32))
            reader.feed(LAB.Effect(100000,b,npc,7,1,"damage",200))
            reader.feed(LAB.Effect(101000,a,b,123,2,"heal",200))
            reader.feed(LAB.State(101100,b,800,1000,None,None,sequence=2))
            row=reader.current.ranked()["HEAL"][0]
            self.assertEqual(row["overheal"],0)
            # If no recent before-HP and the result is capped, overheal
            # stays unknown for that effect instead of guessing.
            reader.feed(LAB.Effect(104000,a,b,123,3,"heal",300))
            reader.feed(LAB.State(104100,b,1000,1000,None,None,sequence=3))
            row=reader.current.ranked()["HEAL"][0]
            self.assertIsNone(row["overheal"]);self.assertEqual(row["heal_coverage"],40)
            self.assertEqual(row["overheal_sample"],0)
        finally:reader.history.close()

    def test_intermediate_hp_snapshot_preserves_heal_confirmation(self):
        reader=APP["Reader"](offline=True)
        a,b,npc=0x10000001,0x10000002,0x40000001
        try:
            reader.feed(LAB.Identity(100000,a,"Fixture healer",24,True))
            reader.feed(LAB.Identity(100000,b,"Fixture tank",32))
            reader.feed(LAB.Effect(100000,b,npc,7,1,"damage",200))
            reader.feed(LAB.State(101000,b,700,1000,None,None))
            reader.feed(LAB.Effect(101100,a,b,123,2,"heal",500))
            reader.feed(LAB.State(101150,b,1000,1000,None,None))
            reader.feed(LAB.State(101200,b,1000,1000,None,None,sequence=2))
            row=reader.current.ranked()["HEAL"][0]
            self.assertAlmostEqual(row["overheal"],40)
            self.assertEqual(row["heal_coverage"],100)
            # A different snapshot cannot prove an isolated heal.
            reader.feed(LAB.Effect(101300,a,b,123,3,"heal",500))
            reader.feed(LAB.State(101350,b,800,1000,None,None))
            reader.feed(LAB.State(101400,b,1000,1000,None,None,sequence=3))
            row=reader.current.ranked()["HEAL"][0]
            self.assertIsNone(row["overheal"]);self.assertEqual(row["heal_coverage"],50)
        finally:reader.history.close()

    def test_farm_tab_switches_back_for_log_combat_sentinel(self):
        from types import SimpleNamespace
        o=object.__new__(APP["Overlay"])
        o.reader=SimpleNamespace(avatar=SimpleNamespace(job=32))
        o.farm=SimpleNamespace(last_job=(0,0),cutoff=10)
        o.farm_last_avatar=0;o.farm_live_seen=0;o.farm_job=0
        o.mode=3;o.farm_previous_mode=0;o.tab_manual=False
        o.display={"show_mvp":True};o.detail_key=o.detail_session=None
        with patch("time.time",return_value=100):
            o.update_job_tab()
            self.assertEqual(o.mode,3)
        o.farm.last_job=(101,16)
        with patch("time.time",return_value=102):
            o.update_job_tab()
            self.assertEqual(o.mode,6)
        o.tab_manual=True;o.recipe_open=True;o.farm_compare=123
        o.farm.last_job=(103,GATHER.COMBAT_JOB)
        with patch("time.time",return_value=104):
            o.update_job_tab(new_harvest=True)
            self.assertEqual(o.mode,3)
            self.assertFalse(o.tab_manual)
        # A fresh confirmed live switch beats older log state.
        o.reader.avatar.job=8
        with patch("time.time",return_value=105):
            o.update_job_tab()
            self.assertEqual(o.mode,6)
        o.reader.avatar.job=34
        with patch("time.time",return_value=106):
            o.update_job_tab()
            self.assertEqual(o.mode,3)

    def test_farm_quality_and_jobs(self):
        ledger=GATHER.GatheringLedger(enabled=False)
        ledger.add(GATHER.Gather(999,"NQ","Fixture",4),16)
        ledger.add(GATHER.Gather(999,"NQ","Fixture",6),17)
        ledger.add(GATHER.Gather(999,"HQ","Fixture",2),8)
        rows={(r.item,r.quality):r.quantity for r in ledger.resource_rows()}
        self.assertEqual(rows,{(999,"NQ"):10,(999,"HQ"):2})

    def test_pet_spawn_uses_typed_unique_player_link(self):
        import struct
        d=LAB.Decoder({0x12c:("spawn_npc",0)})
        a,b,pet=0x10000001,0x10000002,0x40000001
        def spawn(subtype,spawner,parent,nid=1398):
            body=bytearray(656)
            struct.pack_into("<II",body,64,1000,nid)
            struct.pack_into("<II",body,84,spawner,parent)
            body[122]=subtype
            return d.decode(LAB.Packet(pet,a,100000,0x12c,bytes(body)))[0]
        self.assertEqual(spawn(2,a,0).owner,a)
        self.assertEqual(spawn(2,0,a).owner,a)
        self.assertEqual(spawn(2,a,a).owner,a)
        self.assertEqual(spawn(2,a,b).owner,0)
        self.assertEqual(spawn(5,0,a).owner,0)
        self.assertEqual(spawn(2,0,0x40000002).owner,0)
        self.assertEqual(spawn(2,a,0,0).owner,a)
        self.assertEqual(spawn(5,0,0,0).owner,0)

    def test_job_summon_totals_and_effective_heal(self):
        reader=APP["Reader"](offline=True)
        a,b,c,m,shadow,npc,fairy,chocobo=0x10000001,0x10000002,0x10000003,0x10000004,0x10000005,0x40000001,0x40000002,0x40000003
        smnpet,mchpet,drkpet=0x40000004,0x40000005,0x40000006
        try:
            for actor,job in ((a,28),(b,19),(c,27),(m,31),(shadow,32)):
                reader.feed(LAB.Identity(100000,actor,"Fixture"+str(actor),job,actor==a))
            reader.feed(LAB.NpcIdentity(100000,fairy,1398,1000,a,"Fairy"))
            reader.feed(LAB.NpcIdentity(100000,chocobo,0,952,b,"Chocobo"))
            for pet,owner,nid in ((smnpet,c,6566),(mchpet,m,8230),(drkpet,shadow,8229)):
                reader.feed(LAB.NpcIdentity(100000,pet,nid,1000,owner,"Summon"))
            reader.feed(LAB.Effect(100000,b,npc,7,1,"damage",500))
            reader.feed(LAB.State(101000,b,700,1000,None,None))
            reader.feed(LAB.Effect(101100,fairy,b,123,2,"heal",500))
            reader.feed(LAB.State(101200,b,1000,1000,None,None,sequence=2))
            reader.feed(LAB.State(102000,b,800,1000,None,None))
            reader.feed(LAB.Effect(102100,a,b,124,3,"heal",200))
            reader.feed(LAB.State(102200,b,1000,1000,None,None,sequence=3))
            for pet,seq,n in ((smnpet,4,1500),(mchpet,5,800),(drkpet,6,900),(chocobo,7,400)):
                reader.feed(LAB.Effect(103000,pet,npc,125,seq,"damage",n))
            reader.feed(LAB.Effect(104000,c,npc,126,8,"damage",200))
            reader.feed(LAB.Death(105000,smnpet))
            ss=reader.current
            rows={v["key"]:v for v in APP["all_players"](ss.ranked())}
            self.assertEqual(rows[LAB.actor_id(a)]["heal"],700)
            self.assertAlmostEqual(rows[LAB.actor_id(a)]["overheal"],100*200/700)
            self.assertEqual(rows[LAB.actor_id(c)]["damage"],1700)
            self.assertEqual(rows[LAB.actor_id(m)]["damage"],800)
            self.assertEqual(rows[LAB.actor_id(shadow)]["damage"],900)
            self.assertEqual(rows[LAB.actor_id(b)]["damage"],500)
            self.assertEqual(rows[LAB.actor_id(c)]["deaths"],0)
            self.assertEqual(ss.personal_summary()["count"],1)
            details,_,_=ss.player_details(LAB.actor_id(a))
            self.assertEqual(details[123]["heal"],500)
            self.assertEqual(ss.full_stats[LAB.actor_id(a)]["heal"],700)
            self.assertEqual(ss.full_stats[LAB.actor_id(c)]["damage"],1700)
            self.assertEqual(ss.full_stats[LAB.actor_id(smnpet)]["damage"],0)
            self.assertEqual(sum(r["damage"] for r in ss.ranked()["COMP"]),3600)
            # An ambiguous/unowned reused handle must not credit the old owner.
            reader.feed(LAB.NpcIdentity(106000,smnpet,999,1000,0,"Monster"))
            self.assertNotIn(LAB.actor_id(smnpet),ss.owners)
            reader.feed(LAB.Effect(107000,smnpet,b,7,9,"damage",100))
            row=next(v for v in ss.ranked()["DPS"] if v["key"]==LAB.actor_id(c))
            self.assertEqual(row["damage"],1700)
            # New summon can use the recycled handle, but not inherit old statistics.
            reader.feed(LAB.NpcIdentity(108000,smnpet,8230,1000,m,"Queen"))
            reader.feed(LAB.Effect(109000,smnpet,npc,126,10,"damage",300))
            rows={v["key"]:v for v in APP["all_players"](ss.ranked())}
            self.assertEqual(rows[LAB.actor_id(m)]["damage"],1100)
            self.assertEqual(rows[LAB.actor_id(c)]["damage"],1700)
        finally:reader.history.close()

    def test_solo_healer_mvp_not_artificially_capped(self):
        def row(name,job,role,dps,hps,single,deaths=0):
            return dict(name=name,job=job,role=role,dps=dps,hps=hps,heal=hps,ehps=None,single=single,deaths=deaths)
        ranks={"TANK":[row("Tank","PLD","TANK",500,100,98)],
               "HEAL":[row("Healer","SCH","HEAL",200,1100,0)],
               "DPS":[row("DPS A","SAM","DPS",1000,0,0),row("DPS B","VPR","DPS",950,0,0)]}
        scores={r["name"]:r["mvp_score"] for r in APP["mvp_ranking"](ranks)}
        self.assertGreater(scores["Healer"],100)
        self.assertGreater(scores["Healer"],scores["DPS A"])
        self.assertGreater(scores["Tank"],100)

    def test_game_version_uses_running_installation(self):
        check=APP["version_matches"]
        expected="2026.11.25.0000.0000"
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for install in (root/"Steam Library"/"steamapps"/"common"/"FFXIV"/"game",
                            root/"Custom Install"/"game"):
                install.mkdir(parents=True)
                exe=install/"ffxiv_dx11.exe"
                exe.touch()
                self.assertFalse(check(exe,expected))
                ver=install/"ffxivgame.ver"
                ver.write_text(expected+"\n",encoding="utf-8-sig")
                self.assertTrue(check(exe,expected))
                self.assertFalse(check(install/"other.exe",expected))
                ver.write_text("other-version",encoding="utf-8")
                self.assertFalse(check(exe,expected))

    def test_reader_refuses_unverified_running_game(self):
        reader=APP["Reader"](offline=True)
        globals_=reader.connect.__globals__
        try:
            with patch.dict(globals_,{"running_client":lambda:None}):
                reader.connect()
                self.assertEqual(reader.status,"connecting")
            with patch.dict(globals_,{"running_client":lambda:(1,Path("bad/ffxiv_dx11.exe")),
                                     "version_matches":lambda path,version:False}):
                with patch.object(LAB,"find_live_pipe") as pipe:
                    reader.connect()
                    self.assertEqual(reader.status,"version")
                    pipe.assert_not_called()
        finally:reader.history.close()

    def test_collector_launch_is_limited_and_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"Deucalion.exe"
            exe.touch()
            with patch.object(APP["subprocess"],"Popen") as launch, patch.object(APP["subprocess"],"CREATE_NO_WINDOW",0,create=True):
                APP["start_collector"](exe,None)
            args=launch.call_args.args[0]
            self.assertIn("-NoProfile",args)
            self.assertIn("-Verb RunAs",args[-1])
            self.assertIn("-ne 1",args[-1])
            self.assertEqual(launch.call_args.kwargs["env"]["LUCIOLE_COLLECTOR_EXE"],str(exe.resolve()))
            self.assertNotIn("Bypass",args[-1])

    def test_python_syntax(self):
        for p in (ROOT/"Luciole.pyw",ROOT/"engine/decoder.py",ROOT/"engine/game_version.py",ROOT/"engine/gathering.py",ROOT/"scripts/build_catalogs.py"):
            ast.parse(p.read_text(encoding="utf-8"))

if __name__=="__main__":
    unittest.main()
