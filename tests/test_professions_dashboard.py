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

    def test_market_uses_live_quotes_and_compact_jump(self):
        from unittest.mock import Mock
        from engine.professions_dashboard import ProfessionsDashboard
        from engine.gathering import Price
        class Fixture(ProfessionsDashboard):pass
        o=Fixture();o.W=300;o.H=1150;o._physical_h=280;o.preview=False
        o.farm_compare=(1,"HQ","Fendoir");o.farm_world="Moogle";o.farm_scroll=0
        o.farm_chart_world=None;o.farm_boxes=[];o.breadcrumb_boxes=[];o.farm_name_boxes=[];o.sale_points=[]
        o.dash_logo=Mock();o.dash_window_controls=Mock();o.canvas=Mock();o.dash_text=Mock()
        o.surface=Mock();o.draw_footer=Mock();o.image_icon=Mock();o.draw_loader=Mock()
        o.farm_item_label=lambda item,name:name;o.farm_trail=lambda:[("Métiers","farm_home"),("Fendoir",None)]
        o.dash_font=Mock();o.dash_font.return_value.measure.return_value=60
        o.farm_num=lambda k:f"{k:,.0f}";o.brief_stat=str;o.market_label=lambda *a:"—"
        o.t=lambda k,**kw:k;o.tool_t=lambda k:k;o.market=Mock()
        o.market.worlds={"Moogle":1,"Louisoix":2};o.market.centers={"Chaos":[1,2]}
        o.market.other_worlds.return_value=["Moogle","Louisoix"]
        data={"Moogle":Price(100,120,2,2,20,0,((10,90,1),(20,110,1))),"Louisoix":Price(99,80,1,1,10,0,((10,99,1),))}
        o.market.request.side_effect=lambda n,*a:data[n]
        o.draw_market_dashboard()
        self.assertEqual([x[1] for x in o.farm_boxes if x[0]=="chart_world"],["Louisoix","Moogle"])
        self.assertEqual(len(o.sale_points),2)
        self.assertTrue(any(x[0]=="market_jump" for x in o.farm_boxes))
        self.assertTrue(any(x[0]=="chart_quality" for x in o.farm_boxes))
        self.assertTrue(any(c.args[2]=="100 Gils" for c in o.dash_text.call_args_list))

    def test_catalogue_search_preserves_both_job_categories(self):
        from engine.professions_dashboard import catalog_job_matches
        names={8:"Menuisier",9:"Forgeron",10:"Armurier",11:"Orfèvre",12:"Tanneur",13:"Couturier",14:"Alchimiste",15:"Cuisinier",16:"Mineur",17:"Botaniste",18:"Pêcheur"}
        self.assertEqual(catalog_job_matches("craft","",names.get),list(range(8,16)))
        self.assertEqual(catalog_job_matches("gather","",names.get),[16,17,18])
        self.assertEqual(catalog_job_matches("craft","orfevre",names.get),[11])
        self.assertEqual(catalog_job_matches("gather","pecheur",names.get),[18])
        self.assertEqual(catalog_job_matches("craft","BSM",names.get),[9])
        self.assertEqual(catalog_job_matches("gather","forgeron",names.get),[])

    def test_detail_chart_uses_sale_samples_and_handles_empty_history(self):
        from unittest.mock import Mock
        from engine.professions_dashboard import ProfessionsDashboard
        from engine.gathering import Price
        class Fixture(ProfessionsDashboard):pass
        o=Fixture();o.W=800;o.canvas=Mock();o.farm_world="Moogle"
        o.dash_text=Mock();o.surface=Mock();o.dash_button=Mock();o.sale_points=[]
        o.t=lambda k,**kw:k;o.brief_stat=str;o.market=Mock();o.draw_loader=Mock()
        q=Price(50,60,2,1001,100,0,((90,40,1000),(100,70,1)))
        o.dash_detail_chart(42,"HQ",q,False,60,180)
        self.assertEqual([p[3] for p in o.sale_points],[40,70])
        self.assertEqual([p[4] for p in o.sale_points],[1000,1])
        o.market.request.assert_not_called()
        o.sale_points.clear();o.dash_text.reset_mock()
        o.dash_detail_chart(42,"HQ",Price(None,None,0,0,0,0,()),False,60,90)
        self.assertEqual(o.sale_points,[])
        self.assertTrue(any(c.args[2]=="sales_none" for c in o.dash_text.call_args_list))
