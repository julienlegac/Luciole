import runpy
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from engine.player_review import review_player
from test_raid_report import battle

class PlayerReviewTests(unittest.TestCase):
    def test_role_observations(self):
        a={"type":"player","job":"WHM","deaths":0,"hps":100,"ehps":25,"overheal":75,"heal_coverage":100}
        good,review,limits=review_player(a,{},"en")
        self.assertTrue(any("25 HPS" in x for x in good));self.assertTrue(any("75%" in x for x in review))
        a.update(ehps=None,overheal=None,overheal_sample=99,heal_coverage=20)
        good,review,limits=review_player(a,{},"en")
        self.assertFalse(any("99" in x for x in review));self.assertTrue(any("19.8–99.8%" in x and "20% verified" in x for x in limits))
        a=dict(type="player",job="DRK",guard_checked=4,guard_observed=2,deaths=1,taken=10000)
        good,review,limits=review_player(a,{},"fr")
        self.assertTrue(any("2/4" in x for x in good)); self.assertTrue(any("2/4" in x for x in review));self.assertTrue(any("K.O." in x for x in review))
        a={"type":"player","job":"SAM"}
        good,review,limits=review_player(a,{},"en")
        self.assertNotIn("No observed K.O.s.",good); self.assertTrue(any("not recorded" in x for x in limits))
        self.assertEqual(review_player({"type":"monster"},{})[:2],([],[]))

    def test_actual_history_actor_renderer(self):
        O=runpy.run_path(str(Path(__file__).resolve().parents[1]/"Luciole.pyw"),run_name="review_tests")["Overlay"]
        data=battle()
        for w,h in ((286,350),(620,500),(1172,900)):
            for lang in ("fr","en"):
                o=O.__new__(O); o.W=w;o.H=h;o.language=lang;o.history_boxes=[];o.history_id=data["id"];o.history_actor=data["actors"][2]["id"];o.history_offset=0;o.coach_open=False;o.coach_return=False;o.history_review=True
                o.reader=SimpleNamespace(current=None,history=Mock());o.reader.history.get.return_value=data
                o.footer_extra=lambda:8;o.canvas=Mock();o.t=lambda k,**kw:k;o.zone_label=lambda a,b:b;o.actor_label=lambda a,b=None:a;o.fit=lambda text,*a:text;o.text=Mock();o.surface=Mock();o.draw_back_button=Mock();o.dash_text=Mock();o.row_step=lambda n:n;o.coach_wrap=lambda text,width:[text[i:i+max(12,width//8)] for i in range(0,len(text),max(12,width//8))];o.draw_scrollbar=Mock()
                o.draw_history(w<390)
                buttons=[b for b in o.history_boxes if b[0]=="actor_review"];self.assertEqual({b[1] for b in buttons},{False,True})
                self.assertTrue(all(b[3]>=89 and b[5]<=114 for b in buttons))
                self.assertTrue(any(c.args[2] in ("Points forts","Strengths") for c in o.text.call_args_list))
                self.assertTrue(all(c.args[1] < h-38 for c in o.text.call_args_list))
                o.history_offset=10000;o.draw_history(w<390);self.assertLess(o.history_offset,10000)
                o.edit=True;o.recipe_editing=False;o.minimized=False;o.window_boxes=[];o.settings_open=False;o.main_tab_boxes=[];o.role_tab_boxes=[];o.global_sort_boxes=[];o.history_open=True;o.bar_at=lambda *_:None;o.moogle_click=Mock();o.draw=Mock()
                stat=next(b for b in o.history_boxes if b[0]=="actor_review" and b[1] is False)
                O.mouse_down(o,SimpleNamespace(x=(stat[2]+stat[4])/2,y=(stat[3]+stat[5])/2))
                self.assertFalse(o.history_review);self.assertEqual(o.history_offset,0)
                rev=next(b for b in o.history_boxes if b[0]=="actor_review" and b[1] is True)
                O.mouse_down(o,SimpleNamespace(x=(rev[2]+rev[4])/2,y=(rev[3]+rev[5])/2))
                self.assertTrue(o.history_review);self.assertEqual(o.draw.call_count,2)

if __name__=="__main__":unittest.main()
