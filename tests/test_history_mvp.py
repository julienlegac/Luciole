import unittest, tempfile, os
from unittest.mock import patch, Mock
from types import SimpleNamespace
from test_offline import APP, LAB
import test_history_dashboard
from engine.history_mvp import history_rankings

def model(d):return history_rankings(d,APP["mvp_ranking"],APP["role_ranking"],APP["heal_metric"])

class HistoricalMvpTests(unittest.TestCase):
    def test_persistence_next_combat_and_reopen(self):
        a,b,c,npc=0x10000001,0x10000002,0x10000003,0x40000001
        r=APP["Reader"](offline=True)
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{"LOCALAPPDATA":tmp}):
            r.history.close();r.history=APP["HistoryStore"]()
            try:
                for x,name,job in ((a,"Tank",32),(b,"DPS",34),(c,"Heal",24)):r.feed(LAB.Identity(100000,x,name,job,x==a))
                r.feed(LAB.Effect(101000,a,npc,7,1,"damage",200))
                r.feed(LAB.Effect(101100,npc,a,7,2,"damage",100))
                r.feed(LAB.Effect(101200,b,npc,7,3,"damage",1200))
                r.feed(LAB.Effect(101300,c,a,123,4,"heal",300))
                r.feed(LAB.Effect(102000,c,npc,7,5,"damage",300))
                old=r.current.history_id;r.remember(103);saved=r.history.get(old)["mvp_snapshot"]
                self.assertEqual(saved["state"],"closed");self.assertEqual(saved["scope"],"fight")
                ranks=r.current.ranked()
                self.assertEqual([x["name"] for x in saved["tables"]["MVP"]],[x["name"] for x in APP["mvp_ranking"](ranks,limit=None)])
                for category in ("DPS","TANK","HEAL"):
                    self.assertEqual([x["key"] for x in saved["tables"][category]],[x["key"] for x in APP["role_ranking"](ranks,category)])
                r.current.names[LAB.actor_id(b)]="Name resolved later";r.current.history_dirty=True;r.history.save(r.current);self.assertEqual(r.history.get(old)["mvp_snapshot"],saved)
                r.new_combat(140);r.feed(LAB.Effect(140100,a,npc,7,6,"damage",12));r.history.save(r.current)
                self.assertNotEqual(old,r.current.history_id);self.assertEqual(r.history.get(old)["mvp_snapshot"],saved)
            finally:r.history.close()
            h=APP["HistoryStore"]()
            try:self.assertEqual(model(h.get(old)),saved)
            finally:h.close()

    def test_legacy_recomputation_is_explicit_and_unavailable_if_missing(self):
        a=dict(id="1",name="Test",type="player",job="SAM",dps=500,hps=0,heal=0,single=0,deaths=0,aggro_hits=0,tankbuster_hits=0)
        data=dict(actors=[a]);original=dict(a);m=model(data)
        self.assertEqual(m["scope"],"recalculated");self.assertEqual(a,original);self.assertNotIn("mvp_snapshot",data)
        a.pop("aggro_hits");self.assertIsNone(model(data))
        data["mvp_snapshot"]=None;self.assertIsNone(model(data))

    def test_dashboard_entry_and_categories(self):
        O=APP["Overlay"]
        for w,h in ((286,350),(620,500),(1172,900)):
            o=test_history_dashboard.HistoryDashboardTests().fixture(w,h,w<390);o.history_id=1;o.history_mvp_open=False
            data=o.reader.history.get.return_value
            for i,a in enumerate(data["actors"]):a.update(job="SAM",heal=0,single=0,deaths=0,aggro_hits=0,tankbuster_hits=0)
            o.history_mvp_model=model;o.draw_history_dashboard(w<390);self.assertIn("history_mvp",[b[0] for b in o.history_boxes])
            o.edit=True;o.recipe_editing=False;o.minimized=False;o.window_boxes=[];o.settings_open=False;o.main_tab_boxes=[];o.role_tab_boxes=[];o.global_sort_boxes=[];o.history_open=True;o.bar_at=lambda *_:None;o.moogle_click=Mock();o.draw=Mock();o.canvas=Mock()
            def click(b):O.mouse_down(o,SimpleNamespace(x=(b[2]+b[4])/2,y=(b[3]+b[5])/2))
            click(next(b for b in o.history_boxes if b[0]=="history_mvp"));self.assertTrue(o.history_mvp_open)
            o.draw_history_dashboard(w<390)
            self.assertEqual([b[1] for b in o.history_boxes if b[0]=="history_mvp_category"],["MVP","TANK","DPS","HEAL"])
            click(next(b for b in o.history_boxes if b[0]=="history_mvp_category" and b[1]=="DPS"));self.assertEqual(o.history_mvp_category,"DPS");o.history_offset=999;o.draw_history_dashboard(w<390);self.assertLess(o.history_offset,999)
            self.assertTrue(any("Recalculé" in str(c.args) for c in o.dash_text.call_args_list))

if __name__=="__main__":unittest.main()
