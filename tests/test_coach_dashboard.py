"""Layout/interaction smoke tests for responsive craft coach."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from engine.coach_dashboard import CoachDashboard
from engine.craft_coach import RecipeStats, Plan, Step
from engine.farm_tools_ui import FarmToolsUI
import time

class Fake(CoachDashboard):
    language='en';SUCCESS='#66aa66';farm_scroll=0;craft_coach_view='input';craft_coach_busy=False;craft_coach_result=None;craft_coach_manip=False;craft_live_source='manual';tool_notice=''
    def __init__(self,w,h):
        self.W,self.H=w,h;self.fields=[];self.buttons=[];self.labels=[]
        self.reader=SimpleNamespace(avatar=SimpleNamespace(job=9,craft_stats=None));self.recipe_catalog=SimpleNamespace(name=lambda *args:'Sample recipe')
    def footer_extra(self):return 4 if self.H<350 else 8
    def tool_t(self,key,**kwargs):return key
    t=tool_t
    def current_tool_recipe(self):return SimpleNamespace(id=1,result=2,job=9)
    def apply_live_craft_stats(self,r):pass
    def draw_back_button(self,*args):pass
    def dash_text(self,x,y,label,*args,**kwargs):self.labels.append((y,label))
    def image_icon(self,*args):pass
    def surface(self,*args,**kwargs):pass
    def tool_field(self,key,default,x,y,w,active,height=19,**kwargs):self.fields.append((key,x,y,w,height));active.add(key)
    def hide_tool_fields(self,active):self.active=set(active)
    def dash_button(self,x,y,x2,y2,label,action,*args,**kwargs):self.buttons.append((action,x,y,x2,y2))
    def draw_scrollbar(self,*args):self.scroll=args
    def draw_loader(self,*args):pass

class CoachDashboardTests(unittest.TestCase):
    @patch('engine.craft_coach.recipe_stats',return_value=RecipeStats(83,2600,6200,80,123,107))
    def test_input_all_fields_and_calculation_visible(self,_):
        for w,h in [(286,280),(620,500),(1130,900)]:
            ui=Fake(w,h);ui.draw_coach_dashboard(w<420);bottom=h-ui.footer_extra()-30
            self.assertEqual(len(ui.active),5)
            self.assertTrue(all(y+height<=bottom for _,_,y,_,height in ui.fields))
            self.assertTrue(all(y2<=bottom for _,_,_,_,y2 in ui.buttons))
            self.assertTrue(any(a=='tool_craft_calc' for a,*_ in ui.buttons))
            self.assertIn('coach_trial',[label for _,label in ui.labels])
    @patch('engine.craft_coach.recipe_stats',return_value=RecipeStats(83,2600,6200,80,123,107))
    def test_results_scroll_edit_copy(self,_):
        ui=Fake(286,280);ui.craft_coach_view='result';ui.craft_coach_result=Plan(tuple(Step('Basic Synthesis',50*i,6200,20,20) for i in range(10)),True,6200,2600,'Complete')
        ui.draw_coach_dashboard(True)
        self.assertIn('tool_craft_edit',[b[0] for b in ui.buttons]);self.assertIn('tool_craft_copy',[b[0] for b in ui.buttons]);self.assertGreater(ui.scroll[-1],0)

class CraftCalculationTests(unittest.TestCase):
    @patch('engine.craft_coach.recipe_stats',return_value=RecipeStats(81,2000,5200,80,121,105))
    def test_real_calculation_dispatch_and_field_feedback(self,_):
        class Coach(FarmToolsUI):
            def tool_t(self,key,**kwargs):return key+str(kwargs)
            def current_tool_recipe(self):return SimpleNamespace(id=4734,job=9,level=81)
            def draw(self):pass
            def save(self):pass
        ui=Coach();ui.init_farm_tools();ui.farm_tool='craftcoach'
        ui.handle_farm_tool_action('tool_craft_calc',None)
        self.assertIn('level_input',ui.tool_notice)
        self.assertEqual(ui.craft_coach_view,'input')
        for field,value in (('craft_level',85),('craft_craftsmanship',2606),('craft_control',2457),('craft_cp',507)):
            ui.tool_set(field,value)
        ui.handle_farm_tool_action('tool_craft_calc',None)
        self.assertEqual(ui.craft_coach_view,'result')
        self.assertTrue(ui.craft_coach_busy)
        self.assertEqual(ui.tool_notice,'')
        # Real solver, via the same asynchronous path as the GUI.
        deadline=time.monotonic()+15
        while ui.craft_coach_busy and time.monotonic()<deadline:
            time.sleep(.025);ui.poll_farm_tools()
        self.assertFalse(ui.craft_coach_busy)
        self.assertTrue(ui.craft_coach_result.complete)
        self.assertEqual(ui.craft_coach_result.initial_cp,507)

    @patch('engine.craft_coach.recipe_stats',return_value=RecipeStats(100,10040,21200,70,170,150,90,75,required_craftsmanship=5620,required_control=5080))
    def test_high_level_recipe_reports_all_deficits(self,_):
        class Coach(FarmToolsUI):
            def tool_t(self,key,**kwargs):return key+str(kwargs)
            def current_tool_recipe(self):return SimpleNamespace(id=37851,job=9,level=100)
            def draw(self):pass
            def save(self):pass
        ui=Coach();ui.init_farm_tools();ui.farm_tool='craftcoach'
        for field,value in (('craft_level',95),('craft_craftsmanship',3600),('craft_control',3300),('craft_cp',500)):
            ui.tool_set(field,value)
        ui.handle_farm_tool_action('tool_craft_calc',None)
        self.assertTrue(ui.craft_validation_active)
        self.assertFalse(ui.craft_coach_busy)
        from engine.craft_coach import recipe_stats
        _,errors=ui.craft_validation(ui.current_tool_recipe(),recipe_stats(37851))
        self.assertEqual(len(errors),3)
        self.assertTrue(all('coach_field_required' in e for e in errors))
        self.assertIn("'actual': 3600, 'minimum': 5620",errors[1])
        self.assertIn("'actual': 3300, 'minimum': 5080",errors[2])
        ui.handle_farm_tool_action('tool_craft_edit',None)
        self.assertFalse(ui.craft_validation_active)

    @patch('engine.craft_coach.recipe_stats',return_value=RecipeStats(81,2000,5200,80,121,105))
    def test_compact_feedback_in_scroll_extent(self,_):
        ui=Fake(286,240);ui.tool_notice='Invalid level: minimum 81';ui.draw_coach_dashboard(True)
        self.assertIn(ui.tool_notice,[label for _,label in ui.labels])

if __name__=='__main__':unittest.main()
