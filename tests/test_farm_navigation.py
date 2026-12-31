"""Navigation regression tests without opening the game or desktop window."""
import runpy
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from engine.recipes import Recipe

APP=runpy.run_path(str(Path(__file__).resolve().parents[1]/"Luciole.pyw"))

class FarmNavigationTests(unittest.TestCase):
    def make_overlay(self):
        o=object.__new__(APP["Overlay"])
        o.init_farm_tools()
        o.draw=Mock();o.hide_tool_fields=Mock()
        o.recipe_open=False;o.recipe_job=None;o.recipe_id=None
        o.recipe_category="craft";o.recipe_quality="NQ";o.recipe_query=""
        o.recipe_expanded=set();o.recipe_auto_groups=set();o.recipe_group_query=None
        o.recipe_favorites_only=False;o.recipe_high_only=False
        o.recipe_favorites={42}
        o.farm_compare=None;o.farm_ingredient_back=None;o.farm_scroll=0
        o.farm_job=9;o.reader=SimpleNamespace(job_confirmed=True,identity_confirmed=True,avatar=SimpleNamespace(job=9,level=90,craft_stats=None))
        o.recipe_catalog=Mock();o.recipe_catalog.recipes={42:Recipe(42,9,81,123,1,True,())}
        o.resource_catalog=Mock()
        return o

    def test_direct_tools_and_back_to_picker(self):
        for target in ("planner","craftcoach"):
            o=self.make_overlay()
            o.farm_action("farm_nav",target)
            self.assertTrue(o.recipe_open)
            self.assertEqual(o.farm_recipe_purpose,target)
            self.assertEqual(o.recipe_job,9)
            o.recipe_query="fendoir"
            o.farm_action("recipe_detail",42)
            self.assertEqual(o.farm_tool,target)
            self.assertEqual(o.recipe_id,42)
            o.farm_action("tool_back",None)
            self.assertIsNone(o.recipe_id)
            self.assertIsNone(o.farm_tool)
            self.assertEqual(o.recipe_query,"fendoir")
            o.farm_action("farm_home",None)
            self.assertFalse(o.recipe_open);self.assertIsNone(o.farm_recipe_purpose)
            self.assertEqual(o.recipe_favorites,{42})

    def test_opportunities_back_and_catalog(self):
        o=self.make_overlay()
        o.farm_action("farm_nav","opportunities")
        self.assertEqual(o.farm_tool,"opportunities")
        o.farm_action("tool_opp_result",(42,"HQ"))
        self.assertEqual(o.recipe_id,42)
        o.farm_action("tool_open_recipe","planner")
        o.farm_action("tool_back",None)
        self.assertEqual(o.recipe_id,42)
        o.farm_action("recipe_back",None)
        self.assertEqual(o.farm_tool,"opportunities")
        o.farm_action("tool_back",None)
        self.assertFalse(o.recipe_open)
        o.farm_action("farm_nav","catalog")
        self.assertIsNone(o.farm_recipe_purpose)
        o.farm_action("recipe_job",9)
        o.farm_action("recipe_detail",42)
        self.assertIsNone(o.farm_tool)
        self.assertEqual(o.recipe_id,42)

    def test_gatherer_can_select_artisan_for_direct_tool(self):
        o=self.make_overlay();o.farm_job=16
        o.farm_action("farm_nav","craftcoach")
        self.assertIsNone(o.recipe_job)
        self.assertEqual(o.recipe_category,"craft")
        o.farm_action("recipe_job",9)
        o.farm_action("recipe_detail",42)
        self.assertEqual(o.farm_tool,"craftcoach")

    def test_home_buttons_visible_and_catalog_has_two_categories(self):
        o=self.make_overlay()
        o.canvas=Mock();o.language="fr";o.text=Mock();o.fit=lambda label,*args:label
        o.market=Mock();o.market.worlds={};o.market.centers={}
        o.farm_world="Moogle";o.farm_reset_until=0;o.waiting_token="wait_farm";o.draw_wait=Mock()
        o.draw_back_button=Mock();o.image_icon=Mock(return_value=False);o.job_badge=Mock()
        for w in (300,800):
            o.W=w;o.H=500
            o.draw_farm(w<390)
            routes=[b for b in o.farm_boxes if b[0]=="farm_nav"]
            self.assertEqual({b[1] for b in routes},{"catalog","opportunities","planner","craftcoach"})
            self.assertTrue(all(b[2]>=12 and b[4]<=w-12 and b[5]<o.draw_wait.call_args.kwargs["top"] for b in routes))
        o.farm_action("farm_nav","catalog")
        o.draw_farm(False)
        self.assertEqual({b[1] for b in o.farm_boxes if b[0]=="recipe_category"},{"craft","gather"})
        self.assertFalse(any(b[0]=="tool_op_open" for b in o.farm_boxes))
        self.assertTrue(any(b[0]=="farm_home" for b in o.farm_boxes))
