"""Layout/interaction smoke tests for responsive craft coach."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from engine.coach_dashboard import CoachDashboard
from engine.craft_coach import RecipeStats, Plan, Step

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

if __name__=='__main__':unittest.main()
