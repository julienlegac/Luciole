"""Responsive layout and filtering invariants; no live game access."""
import unittest
from engine.professions_dashboard import dashboard_variant, filtered_rows
from engine.gathering import Row

class ProfessionsDashboardTests(unittest.TestCase):
    def test_reference_breakpoints(self):
        for size,variant in [((1440,900),"wide"),((800,680),"medium"),((286,280),"compact"),((1400,280),"compact"),((680,500),"medium")]:
            self.assertEqual(dashboard_variant(*size),variant)

    def test_search_and_job_filter_do_not_modify_the_ledger(self):
        rows=[(Row(1,"NQ",16,"Éclat de feu",20),None,"Éclat de feu"),
              (Row(2,"HQ",9,"Fendoir",1),None,"Fendoir")]
        self.assertEqual(len(filtered_rows(rows,"",None)),2)
        self.assertEqual(filtered_rows(rows,"eclat",None),rows[:1])
        self.assertEqual(filtered_rows(rows,"FENDoir",9),rows[1:])
        self.assertEqual(filtered_rows(rows,"eclat",9),[])
        self.assertEqual(len(rows),2)

    def test_shared_shell_translates_body_not_sidebar(self):
        from unittest.mock import Mock
        from engine.professions_dashboard import ProfessionsDashboard
        class Fixture(ProfessionsDashboard):pass
        o=Fixture()
        o.W=1440;o.H=900;o._physical_h=900;o.preview=False
        o.canvas=Mock();o.canvas.find_all.side_effect=[(1,2),(1,2,3)]
        o.dash_sidebar=Mock();o.dash_window_controls=Mock(return_value=1352)
        o.dash_text=Mock();o.t=lambda k:k;o.mode=6;o.history_open=False;o.settings_open=False
        o.window_boxes=[("history",16,785,208,817)]
        o.farm_name_boxes=[];o.tool_fields={};o.recipe_entry=None
        o.waiting_token=None;o.detail_back=None
        def content():
            o.farm_boxes=[("compare",(1,"NQ","Item"),12,70,100,95)]
            o.breadcrumb_boxes=[("farm_home",12,40,65,58)]
            o.sale_points=[(20,40,1,2,3)]
            o.scrollbars=[("farm_scroll",100,70,106,100,74,10,3)]
        o.draw_shared_shell("wide",content)
        self.assertEqual(o.W,1440)
        self.assertEqual(o.shell_content_offset,244)
        self.assertEqual(o.window_boxes,[("history",16,785,208,817)])
        self.assertEqual(o.farm_boxes[0][2:],(256,70,344,95))
        self.assertEqual(o.breadcrumb_boxes[0][1:],(256,40,309,58))
        self.assertEqual(o.sale_points[0][:2],(264,40))
        o.canvas.move.assert_called_once_with(3,244,0)
