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

    def test_history_instance_header_real_tk_bounds(self):
        import tkinter as tk
        from engine.professions_dashboard import ProfessionsDashboard
        try:root=tk.Tk();root.withdraw()
        except tk.TclError:self.skipTest("No Tk display")
        try:
            for w,h in ((286,350),(390,500),(620,500),(680,500),(1172,900),(1880,980)):
                for lang in ("fr","en"):
                    for duration in (None,{"seconds":59999,"entry_observed":False,"end":"interrupted","complete":False},{"seconds":7200,"complete":True}):
                        o=test_history_dashboard.HistoryDashboardTests().fixture(w,h,w<390);o.root=root;o.canvas=tk.Canvas(root,width=w,height=h);o.language=lang;o.history_id=1
                        for fn in ("dash_text","dash_font","dash_fit"):
                            setattr(o,fn,getattr(ProfessionsDashboard,fn).__get__(o))
                        data=o.reader.history.get.return_value;data["zone"]="Long name of a duty with many words / Donjon très long au nom très long";data["comparison"]={"duty":38};data["duty_duration"]=duration
                        o.draw_history_dashboard(w<390);root.update_idletasks()
                        label=duty_duration_label(duration,lang);match=[i for i in o.canvas.find_all() if o.canvas.type(i)=="text" and o.canvas.itemcget(i,"text")==label];self.assertEqual(len(match),1,(w,lang,label))
                        bounds=o.canvas.bbox(match[0]);self.assertGreaterEqual(bounds[0],0);self.assertLessEqual(bounds[2],w)
                        buttons=[b for b in o.history_boxes if b[0] in ("performance","timeline","raid_report","history_mvp")];self.assertEqual(len(buttons),4)
                        for b in buttons:self.assertLess(bounds[3]+3,b[3],(w,lang,b,bounds))
                        # All four buttons have mutually exclusive hitboxes and actual rendered text inside them.
                        for j,b in enumerate(buttons):
                            self.assertTrue(0<=b[2]<b[4]<=w and b[3]<b[5]<h)
                            if j:self.assertLess(buttons[j-1][4],b[2])
                            texts=[i for i in o.canvas.find_all() if o.canvas.type(i)=="text" and b[2]<o.canvas.coords(i)[0]<b[4] and b[3]<o.canvas.coords(i)[1]<b[5]]
                            self.assertEqual(len(texts),1)
                            bb=o.canvas.bbox(texts[0]);self.assertTrue(b[2]<=bb[0] and bb[2]<=b[4] and b[3]<=bb[1] and bb[3]<=b[5],(w,lang,b,bb))
                        # Exercise the actual overlay click dispatcher at the center of each hitbox.
                        o.edit=True;o.recipe_editing=False;o.minimized=False;o.window_boxes=[];o.settings_open=False;o.main_tab_boxes=[];o.role_tab_boxes=[];o.global_sort_boxes=[];o.history_open=True;o.bar_at=lambda *_:None;o.moogle_click=Mock();o.draw=Mock()
                        flags={"performance":"history_performance","timeline":"history_timeline","raid_report":"raid_report_open","history_mvp":"history_mvp_open"}
                        for b in buttons:
                            for f in flags.values():setattr(o,f,False)
                            APP["Overlay"].mouse_down(o,SimpleNamespace(x=(b[2]+b[4])/2,y=(b[3]+b[5])/2))
                            self.assertTrue(getattr(o,flags[b[0]]),(w,lang,b[0]))
                        o.canvas.destroy()
        finally:root.destroy()

    def test_history_render_both_times(self):
        for w,h in ((286,350),(620,500),(1172,900)):
            o=test_history_dashboard.HistoryDashboardTests().fixture(w,h,w<390);o.history_id=1;d=o.reader.history.get.return_value;d["comparison"]={"duty":38};d["duty_duration"]={"seconds":610,"entry_observed":True,"end":"victory","complete":True}
            o.draw_history_dashboard(w<390);texts=[c.args[2] for c in o.dash_text.call_args_list];self.assertIn("Combat 04:09",texts);self.assertIn("Instance : 10:10",texts)
            d.pop("duty_duration");o.draw_history_dashboard(w<390);self.assertIn("Instance : N/D",[c.args[2] for c in o.dash_text.call_args_list])
            o.history_id=None;o.reader.history.list.side_effect=None;o.reader.history.list.return_value=[(1,1798687200,"Lab",249,10,1,38,json.dumps({"seconds":610,"complete":True}))];o.draw_history_dashboard(w<390);self.assertIn("Instance : 10:10",[c.args[2] for c in o.dash_text.call_args_list])

if __name__=="__main__":unittest.main()
