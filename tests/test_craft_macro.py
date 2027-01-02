"""Macro generator, localization, and compact dashboard tests."""
import unittest
from unittest.mock import Mock, patch
from engine.craft_coach import RecipeStats, Plan, Step, simulate_rotation, _ACTIONS, _catalog
from engine.craft_macro import build_macro, macro_language, CLIENT_LANGUAGES
from engine.farm_tools_ui import FarmToolsUI
from test_coach_dashboard import Fake


ACTIONS=['Muscle Memory','Waste Not II','Veneration','Innovation','Delicate Synthesis','Delicate Synthesis','Delicate Synthesis','Preparatory Touch',"Master's Mend",'Innovation','Delicate Synthesis','Basic Touch','Great Strides',"Byregot's Blessing",'Groundwork']


def fixture_names():
    return {"names": {lang: {a:a for a in _ACTIONS} for lang in CLIENT_LANGUAGES}}


class CraftMacroTests(unittest.TestCase):
    def test_reference_rotation_cp_and_localized_names(self):
        plan=simulate_rotation(85,2606,2457,507,RecipeStats(83,2600,6200,80,123,107,collectable=True),ACTIONS)
        self.assertTrue(plan.complete)
        names=_catalog().get("names",{})
        if not names:self.skipTest("Generate pinned game catalogs to verify actual client action names")
        examples={"fr":"Mémoire musculaire","en":"Muscle Memory","de":"Motorisches Gedächtnis","ja":"確信"}
        for lang in CLIENT_LANGUAGES:
            self.assertTrue(all(names[lang].get(a) for a in _ACTIONS))
            result=build_macro(plan,lang)
            self.assertEqual((result.cp_used,result.cp_available),(506,507))
            self.assertEqual(len(result.blocks),1)
            lines=result.blocks[0].splitlines()
            self.assertEqual(len(lines),15)
            self.assertEqual(lines[0],f'/ac "{examples[lang]}" <wait.3>')
            self.assertEqual(lines, [f'/ac "{names[lang][a]}" <wait.3>' for a in ACTIONS])

    @patch("engine.craft_macro._catalog",side_effect=fixture_names)
    def test_split_without_losing_actions(self,_):
        p=Plan(tuple(Step("Basic Synthesis",i,0,10,123) for i in range(41)),True,0,41,"Complete",initial_cp=123)
        macro=build_macro(p,"en")
        self.assertEqual([len(x.splitlines()) for x in macro.blocks],[15,15,11])
        self.assertEqual(macro.cp_used,0)
        self.assertEqual("\n".join(macro.blocks).splitlines(),['/ac "Basic Synthesis" <wait.3>']*41)

    @patch("engine.craft_macro._catalog",side_effect=fixture_names)
    def test_native_fifteen_line_capacity(self,_):
        for count,lengths in ((15,[15]),(16,[15,1]),(30,[15,15]),(31,[15,15,1])):
            actions=[ACTIONS[i%len(ACTIONS)] for i in range(count)]
            plan=Plan(tuple(Step(a,i,0,10,20) for i,a in enumerate(actions)),True,0,count,"Complete",initial_cp=20)
            for lang in CLIENT_LANGUAGES:
                blocks=build_macro(plan,lang).blocks
                self.assertEqual([len(x.splitlines()) for x in blocks],lengths)
                self.assertEqual("\n".join(blocks).splitlines(),[f'/ac "{a}" <wait.3>' for a in actions])

    @patch("engine.craft_macro._catalog",return_value={"names":{"en":{"Basic Synthesis":"Basic Synthesis"}}})
    def test_no_macro_for_unsafe_or_unlocalized_plan(self,_):
        p=Plan((Step("Basic Synthesis",20,0,0,0),),True,0,20,"Complete",initial_cp=0)
        self.assertIsNone(build_macro(p,"fr"))
        self.assertIsNone(build_macro(p,"es"))
        self.assertIsNone(build_macro(Plan(p.steps,False,0,20,"Failed",initial_cp=0),"en"))
        self.assertIsNone(build_macro(Plan(p.steps,True,0,20,"No CP record"),"en"))
        self.assertIsNone(build_macro(Plan((Step("Basic Synthesis",20,0,0,1),),True,0,20,"Invalid",initial_cp=0),"en"))
        self.assertEqual(macro_language("es"),"en")

    @patch("engine.craft_macro._catalog",side_effect=fixture_names)
    @patch("engine.craft_coach.recipe_stats",return_value=RecipeStats(83,2600,6200,80,123,107))
    def test_macro_view_compact_and_wide(self,_,__):
        plan=Plan(tuple(Step("Basic Synthesis",i,0,10,20) for i in range(41)),True,0,41,"Complete",initial_cp=20)
        for w,h in ((286,700),(620,500),(1130,900)):
            ui=Fake(w,h);ui.craft_coach_result=plan;ui.craft_coach_view="result"
            ui.draw_coach_dashboard(w<420)
            self.assertIn("tool_macro_open",[b[0] for b in ui.buttons])
            ui.buttons.clear();ui.craft_coach_view="macro";ui.craft_macro_language="fr";ui.craft_macro_block=1
            ui.canvas=Mock();ui.dash_font=Mock()
            ui.draw_coach_dashboard(w<420)
            actions=[b[0] for b in ui.buttons]
            self.assertEqual(actions.count("tool_macro_lang"),4)
            recipe_y=next(y for y,label in ui.labels if label=='Sample recipe')
            language_y=next(y for y,label in ui.labels if label=='macro_lang')
            recipe_icon_radius=9 if w<420 else 16
            self.assertGreaterEqual(language_y,recipe_y+recipe_icon_radius+9)
            self.assertTrue(all(b[2]>language_y for b in ui.buttons if b[0]=='tool_macro_lang'))
            self.assertEqual(actions.count("tool_macro_block"),3)
            self.assertIn("tool_macro_copy",actions)
            self.assertIn("macro_needed",[label for _,label in ui.labels]);self.assertIn("macro_order",[label for _,label in ui.labels])
            self.assertTrue(all(b[-1]<=h-ui.footer_extra()-30 for b in ui.buttons))
            self.assertTrue(ui.canvas.create_text.called)

    @patch("engine.craft_macro._catalog",side_effect=fixture_names)
    def test_clipboard_copies_only_selected_block(self,_):
        ui=Mock();ui.language="en";ui.craft_coach_result=Plan(tuple(Step("Basic Synthesis",i,0,10,20) for i in range(21)),True,0,21,"Complete",initial_cp=20)
        FarmToolsUI.handle_farm_tool_action(ui,"tool_macro_open",None)
        self.assertEqual(ui.craft_coach_view,"macro")
        FarmToolsUI.handle_farm_tool_action(ui,"tool_macro_block",1)
        FarmToolsUI.handle_farm_tool_action(ui,"tool_macro_copy",None)
        ui.root.clipboard_append.assert_called_once_with('\n'.join(['/ac "Basic Synthesis" <wait.3>']*6))


if __name__=="__main__":unittest.main()
