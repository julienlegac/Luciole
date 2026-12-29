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
    def test_synthetic_decoder(self):
        LAB.self_test()

    def test_complete_locales(self):
        self.assertEqual(len(APP["LANGUAGES"]),100)
        self.assertEqual(len(APP["I18N"]),236)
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
        finally:reader.history.close()

    def test_farm_quality_and_jobs(self):
        ledger=GATHER.GatheringLedger(enabled=False)
        ledger.add(GATHER.Gather(999,"NQ","Fixture",4),16)
        ledger.add(GATHER.Gather(999,"NQ","Fixture",6),17)
        ledger.add(GATHER.Gather(999,"HQ","Fixture",2),8)
        rows={(r.item,r.quality):r.quantity for r in ledger.resource_rows()}
        self.assertEqual(rows,{(999,"NQ"):10,(999,"HQ"):2})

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
