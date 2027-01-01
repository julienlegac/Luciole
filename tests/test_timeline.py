# SPDX-License-Identifier: GPL-3.0-only
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch
from engine.timeline import TimelineCapture,timeline_rows,time_label
import test_history_dashboard

APP=runpy.run_path(str(Path(__file__).resolve().parents[1]/"Luciole.pyw"));LAB=APP["LAB"]
A=0x10000001;B=0x10000002;C=0x10000003;NPC=0x40000001

class TimelineTests(unittest.TestCase):
    def test_only_same_window_job_segment_and_not_across_own_ko(self):
        c=TimelineCapture()
        for t,seg,job,i in ((101,0,32,1),(107,0,32,2),(114,0,32,3),(120,1,32,4),(126,1,34,5),(132,1,34,6),(160,1,34,7)):
            c.action(t,seg,job,3600+i,i)
        c.ko(110,0,"10000001")
        c.ko(128,1,"10000002")
        # Utility action outside the encounter and auto/duplicate not kept.
        c.action(145,1,34,3700,9)
        self.assertFalse(c.action(132,1,34,3606,6));self.assertFalse(c.action(132,1,34,7,10))
        data=c.snapshot(100,[(100,134),(155,162)])
        rows=timeline_rows(data,"10000001")
        self.assertEqual([(x[0],x[2]) for x in rows if x[1]=="gap"],[(7000,6000),(32000,6000)])
        self.assertEqual(len(timeline_rows(data,"10000001","ko")),2)
        self.assertEqual(len(timeline_rows(data,"10000001","action")),7)
        self.assertEqual(time_label(125432),"02:05.4")

    def test_reader_records_local_confirmations_and_known_player_kos(self):
        reader=APP["Reader"](offline=True)
        try:
            reader.feed(LAB.Zone(100000,A,437,"init"));reader.feed(LAB.Identity(100000,A,"Local synthetic",32,True));reader.feed(LAB.Identity(100000,B,"Peer synthetic",34))
            reader.feed(LAB.Effect(101000,A,NPC,3617,1,"damage",500));reader.feed(LAB.ActionUse(101000,A,3617,1));reader.feed(LAB.ActionUse(101000,A,3617,1))
            reader.feed(LAB.Effect(103000,B,NPC,7400,2,"damage",500));reader.feed(LAB.ActionUse(103000,B,7400,2));reader.feed(LAB.Death(104000,C))
            reader.feed(LAB.Death(105000,B));reader.feed(LAB.ActionUse(106000,A,3625,3));reader.feed(LAB.Death(107000,A))
            reader.feed(LAB.Effect(112000,A,NPC,3623,4,"damage",500));reader.feed(LAB.ActionUse(112000,A,3623,4))
            ss=reader.current;reader.history.save(ss)
            data=reader.history.get_timeline(ss.history_id);rows=timeline_rows(data,"10000001")
            self.assertEqual([x[2] for x in rows if x[1]=="action"],[3617,3625,3623])
            self.assertEqual([x[2] for x in rows if x[1]=="ko"],["10000002","10000001"])
            self.assertEqual(len([x for x in rows if x[1]=="gap"]),1)
            self.assertNotIn("Local synthetic",json.dumps(data));self.assertNotIn("sequence",json.dumps(data))
            saved=reader.history.get(ss.history_id);self.assertNotIn("timeline",saved);self.assertEqual(saved["local_id"],"10000001")
        finally:reader.history.close()

    def test_retention_and_history_summary_independent(self):
        store=APP["HistoryStore"](offline=True)
        try:
            store.db.execute("INSERT INTO battles VALUES (?,?,?,?,?,?)",("legacy",1,"Old",10,1,"{}"));store.db.commit()
            self.assertIsNone(store.get_timeline("legacy"))
            with patch.dict(store.save.__func__.__globals__,{"TIMELINE_MAX_BATTLES":2}):
                for i in range(3):
                    ss=APP["Session"]("1","Synthetic",100+i,local_id="10000001");ss.history_id=str(i);ss.full_start=100+i;ss.full_last=101+i;ss.hostile=[100+i,101+i];ss.history_dirty=True
                    ss.full_stats["10000001"]["damage"]=100;ss.timeline.action(100+i,0,32,3617,1);store.save(ss)
            self.assertEqual(store.count(),4);self.assertIsNone(store.get_timeline("0"));self.assertIsNotNone(store.get_timeline("2"));self.assertIsNotNone(store.get("0"))
            self.assertEqual(store.db.execute("SELECT count(*) FROM battle_timeline").fetchone()[0],2)
        finally:store.close()

    def test_cap_and_filter(self):
        c=TimelineCapture()
        with patch("engine.timeline.MAX_EVENTS",3):
            for i in range(8):c.action(100+i,0,32,3617,i)
        data=c.snapshot(100,[(100,108)])
        self.assertEqual(len(data["events"]),3);self.assertEqual(data["omitted"],5)

    def test_dashboard_controls_old_and_current(self):
        for w,h,compact in ((1172,900,False),(716,680,False),(596,500,False),(286,500,True)):
            o=test_history_dashboard.HistoryDashboardTests().fixture(w,h,compact);o.history_id=1;o.history_timeline=False
            o.draw_history_dashboard(compact);self.assertIn("timeline",[x[0] for x in o.history_boxes])
            o.history_timeline=True;o.timeline_filter="all";o.skill_label=lambda i:f"Action {i}";o.leveling_job_name=lambda i:"DRK"
            o.reader.history.get_timeline.return_value=None;o.draw_history_dashboard(compact)
            self.assertTrue(any("Chronologie non enregistrée" in str(c.args) for c in o.dash_text.call_args_list))
            o.reader.history.get_timeline.return_value={"version":1,"events":[[0,0,0,"action",3617,32],[6500,0,0,"action",3623,32],[7000,0,0,"ko","2",0]],"omitted":0}
            o.draw_history_dashboard(compact)
            self.assertEqual([x[1] for x in o.history_boxes if x[0]=="timeline_filter"],["all","action","gap","ko"])
            self.assertTrue(all(x[5]<h for x in o.history_boxes));self.assertTrue(any("6.5 s" in str(c.args) for c in o.dash_text.call_args_list))
            o.timeline_filter="ko";o.dash_text.reset_mock();o.draw_history_dashboard(compact)
            self.assertTrue(any("K.O. observé" in str(c.args) for c in o.dash_text.call_args_list));self.assertFalse(any("Action 3617" in str(c.args) for c in o.dash_text.call_args_list))
