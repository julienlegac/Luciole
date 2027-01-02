import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from engine.duty_duration import DutyDuration
from test_offline import APP, LAB
import test_history_dashboard
from engine.duty_duration import duty_duration_label

class DutyDurationTests(unittest.TestCase):
    def test_confirmed_entry_internal_zones_downtime_victory_exit(self):
        r=APP["Reader"](offline=True);a=0x10000001;npc=0x40000001;r.duties={1110:38,1111:38}
        try:
            r.feed(LAB.Zone(100000,a,507,"init"));r.feed(LAB.Identity(100100,a,"Local",34,True))
            r.feed(LAB.Zone(110000,a,1110));r.feed(LAB.Zone(112000,a,1110,"init"));r.feed(LAB.Identity(112100,a,"Local",34,True))
            original=r.current;self.assertTrue(original.duty_clock.entered);self.assertEqual(original.duty_clock.started,112)
            r.feed(LAB.Effect(120000,a,npc,7,1,"damage",500));r.feed(LAB.Effect(125000,a,npc,7,2,"damage",500));r.feed(LAB.Death(125100,npc))
            r.feed(LAB.Zone(150000,a,1111));r.feed(LAB.Zone(152000,a,1111,"init"));self.assertIs(r.current,original)
            r.feed(LAB.Effect(160000,a,npc,7,3,"damage",500));r.feed(LAB.Effect(165000,a,npc,7,4,"damage",500))
            before=original.duration();dps=original.ranked()["DPS"][0]["dps"]
            self.assertLess(before,53);self.assertEqual(original.duty_clock.snapshot(167)["seconds"],55)
            r.feed(LAB.Victory(170000));self.assertTrue(original.duty_clock.snapshot(190)["complete"]);self.assertEqual(original.duty_clock.snapshot(190)["seconds"],58)
            r.feed(LAB.Zone(185000,a,507));stored=r.history.get(original.history_id)
            self.assertEqual(stored["duration"],before);self.assertEqual(original.ranked()["DPS"][0]["dps"],dps)
            self.assertEqual(stored["duty_duration"]["seconds"],58);self.assertEqual(stored["duty_duration"]["end"],"victory")
            row=r.history.list(0,1)[0];self.assertEqual(json.loads(row[7])["seconds"],58)
        finally:r.history.close()
    def test_mid_instance_reconnect_and_observed_exit(self):
        r=APP["Reader"](offline=True);a=0x10000001;npc=0x40000001;r.duties={1110:38}
        try:
            r.feed(LAB.Zone(100000,a,1110,"init"));r.feed(LAB.Identity(100100,a,"Local",34,True));r.feed(LAB.Effect(105000,a,npc,7,1,"damage",500));first=r.current
            self.assertFalse(first.duty_clock.entered);r.reset_model();m=r.history.get(first.history_id)["duty_duration"];self.assertFalse(m["complete"]);self.assertEqual(m["end"],"interrupted");self.assertEqual(m["seconds"],5)
            r.feed(LAB.Zone(110000,a,1110,"init"));r.feed(LAB.Identity(110100,a,"Local",34,True));r.feed(LAB.Effect(115000,a,npc,7,1,"damage",500));second=r.current
            r.feed(LAB.Zone(130000,a,507));m=r.history.get(second.history_id)["duty_duration"];self.assertFalse(m["complete"]);self.assertEqual(m["end"],"exit");self.assertEqual(m["seconds"],20)
            self.assertIn("partial",duty_duration_label(m,"en"));self.assertIn("N/D",duty_duration_label(None,"fr"))
        finally:r.history.close()
    def test_victory_followed_by_hostile_phase_reopens_clock(self):
        r=APP["Reader"](offline=True);a=0x10000001;npc=0x40000001;r.duties={1110:38}
        try:
            r.feed(LAB.Zone(100000,a,507,"init"));r.feed(LAB.Zone(110000,a,1110,"init"));r.feed(LAB.Identity(111000,a,"Local",34,True));r.feed(LAB.Effect(120000,a,npc,7,1,"damage",500));r.feed(LAB.Victory(125000));r.feed(LAB.Effect(130000,a,npc,7,2,"damage",500));self.assertEqual(r.current.duty_clock.snapshot(135)["end"],"active");r.feed(LAB.Zone(140000,a,507));self.assertEqual(r.last_combat.duty_clock.snapshot()["seconds"],30);self.assertTrue(r.last_combat.duty_clock.snapshot()["complete"])
        finally:r.history.close()
    def test_current_wait_panel_displays_live_elapsed(self):
        O=APP["Overlay"];o=O.__new__(O);o.W=286;o.H=350;o.language="en";o.mode=0;o.waiting_token="wait_battle";o.reader=SimpleNamespace(status="live",current=SimpleNamespace(duty_clock=DutyDuration(100,entered=True,last=105)));o.footer_extra=lambda:8;o.combat_initialization_needed=lambda:False;o.dash_text=Mock();o.draw_wait_panel=Mock()
        with patch("time.time",return_value=150):O.draw_wait(o,66)
        self.assertIn("Duty: 00:50 (ongoing)",[c.args[2] for c in o.dash_text.call_args_list]);self.assertEqual(o.draw_wait_panel.call_args.args[1],85)
        o.reader.status="unavailable";o.dash_text.reset_mock();O.draw_wait(o,66);o.dash_text.assert_not_called()

    def test_history_render_both_times(self):
        for w,h in ((286,350),(620,500),(1172,900)):
            o=test_history_dashboard.HistoryDashboardTests().fixture(w,h,w<390);o.history_id=1;d=o.reader.history.get.return_value;d["comparison"]={"duty":38};d["duty_duration"]={"seconds":610,"entry_observed":True,"end":"victory","complete":True}
            o.draw_history_dashboard(w<390);texts=[c.args[2] for c in o.dash_text.call_args_list];self.assertIn("Combat 04:09",texts);self.assertIn("Instance : 10:10",texts)
            d.pop("duty_duration");o.draw_history_dashboard(w<390);self.assertIn("Instance : N/D",[c.args[2] for c in o.dash_text.call_args_list])
            o.history_id=None;o.reader.history.list.side_effect=None;o.reader.history.list.return_value=[(1,1798687200,"Lab",249,10,1,38,json.dumps({"seconds":610,"complete":True}))];o.draw_history_dashboard(w<390);self.assertIn("Instance : 10:10",[c.args[2] for c in o.dash_text.call_args_list])

if __name__=="__main__":unittest.main()
