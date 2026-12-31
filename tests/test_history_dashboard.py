"""Offline layout and sorting invariants for the history dashboard."""
import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

from engine.professions_dashboard import ProfessionsDashboard
from engine.history_dashboard import (
    HistoryDashboard, history_columns, ordered_history_actors,
    duration_text, history_date, WIDE_METRICS,
)


class HistoryDashboardTests(unittest.TestCase):
    def test_all_metrics_remain_accessible_at_each_breakpoint(self):
        for width,compact in ((1172,False),(696,False),(576,False),(266,True)):
            pages,name,cw=history_columns(width,compact)
            keys=tuple(k for p in pages for k in p)
            self.assertEqual(len(keys),len(set(keys)))
            self.assertEqual(set(keys),set(WIDE_METRICS))
            self.assertLessEqual(len(pages),10)
            self.assertGreater(name,0)
            self.assertGreater(cw,0)
        self.assertEqual(history_columns(266,True)[0][0],("dps","hps"))
        self.assertEqual(history_columns(1172)[0][0],WIDE_METRICS)

    def test_real_values_and_missing_values_sort_last(self):
        rows=[{"id":1,"dps":0},{"id":2,"dps":30},{"id":3,"dps":None}]
        self.assertEqual([x["id"] for x in ordered_history_actors(rows,"dps",True)],[2,1,3])
        self.assertEqual([x["id"] for x in ordered_history_actors(rows,"dps",False)],[1,2,3])
        self.assertEqual(duration_text(249),"04:09")
        self.assertEqual(history_date(datetime(2026,12,31).timestamp(),"fr"),"31 décembre")

    def fixture(self,w,h,compact):
        o=HistoryDashboard()
        o.W=w;o.H=h;o.language="fr";o.history_offset=0;o.history_col=0
        o.history_id=None;o.history_sort="dps";o.history_desc=True
        o.BG="#111315";o.CARD="#24262a";o.TEXT="#f2f0ea";o.MUTED="#969ba5"
        o.GOLD="#d9bc85";o.OWN_BG="#302a22";o.SUCCESS="#75d9ab";o.DANGER="#ee8991";o.SELECTED="#302a22"
        o.preview=True;o.history_boxes=[];o.footer_extra=lambda:8
        o.t=lambda k,**kw:f"{kw['n']} acteurs" if k=="history_count" else k
        o.draw_back_button=Mock();o.surface=Mock();o.dash_text=Mock()
        o.dash_button=ProfessionsDashboard.dash_button.__get__(o)
        o.dash_font=Mock();o.dash_font.return_value.measure.side_effect=lambda t:len(str(t))*7
        o.image_icon=Mock(return_value=True);o.draw_scrollbar=Mock()
        o.zone_label=lambda zone_id,zone:zone
        o.actor_label=lambda name,npc_id:name
        o.history_metric=lambda v,k:str(v.get(k,"N/D"))
        records=[(i,1798687200,"Lab",22+i,10,1) for i in range(50)]
        actors=[dict(id=str(i),name="Actor "+str(i),type="player",job="DRK",dps=i,hps=0) for i in range(20)]
        data=dict(zone="Lab",duration=249,local_id="2",actors=actors)
        store=Mock(persistent=True)
        store.count.return_value=len(records);store.list.side_effect=lambda x,n:records[x:x+n]
        store.get.return_value=data
        o.reader=SimpleNamespace(history=store,current=None)
        return o

    def test_click_targets_rows_sort_pagination_and_scroll(self):
        for w,h,compact in ((1172,900,False),(716,680,False),(596,500,False),(286,500,True)):
            o=self.fixture(w,h,compact)
            o.draw_history_dashboard(compact)
            actions={b[0] for b in o.history_boxes}
            self.assertTrue({"back","coach","battle"}<=actions)
            start=next(b[1] for b in o.history_boxes if b[0]=="battle")
            o.history_offset=9;o.draw_history_dashboard(compact)
            self.assertGreater(next(b[1] for b in o.history_boxes if b[0]=="battle"),start)
            o.history_id=1;o.history_offset=0
            o.draw_history_dashboard(compact)
            actions={b[0] for b in o.history_boxes}
            self.assertTrue({"back","actor","sort"}<=actions)
            self.assertEqual(next(b[1] for b in o.history_boxes if b[0]=="actor"),"19")
            if w<1000:
                self.assertIn("col",actions)
                o.history_col=9;o.draw_history_dashboard(compact)
                self.assertIn("job" if compact else "type",[b[1] for b in o.history_boxes if b[0]=="sort"])


if __name__=="__main__":
    unittest.main()
