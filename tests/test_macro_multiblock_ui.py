"""Explicit macro ordering and clipboard-only copy-next interactions."""
import unittest
from unittest.mock import Mock, patch
from engine.craft_coach import RecipeStats,Plan,Step,_ACTIONS
from engine.craft_macro import build_macro,CLIENT_LANGUAGES
from engine.farm_tools_ui import FarmToolsUI
from test_coach_dashboard import Fake


def names():return {"names":{lang:{a:a for a in _ACTIONS} for lang in CLIENT_LANGUAGES}}
def plan(n):return Plan(tuple(Step("Basic Synthesis" if i<15 else "Basic Touch",i,0,10,20) for i in range(n)),True,0,n,"Complete",initial_cp=20)

class MultiMacroUI(unittest.TestCase):
    @patch('engine.craft_macro._catalog',side_effect=names)
    def test_15_single_16_two_and_next_requires_explicit_copy(self,_):
        self.assertEqual(len(build_macro(plan(15),'en').blocks),1)
        blocks=build_macro(plan(16),'en').blocks
        self.assertEqual([len(s.splitlines()) for s in blocks],[15,1])
        ui=Mock();ui.language='en';ui.craft_coach_result=plan(16)
        FarmToolsUI.handle_farm_tool_action(ui,'tool_macro_open',None)
        self.assertEqual(ui.craft_macro_copied,set())
        FarmToolsUI.handle_farm_tool_action(ui,'tool_macro_copy_next',None)
        ui.root.clipboard_append.assert_not_called()
        FarmToolsUI.handle_farm_tool_action(ui,'tool_macro_copy',None)
        ui.root.clipboard_append.assert_called_once_with(blocks[0])
        self.assertEqual(ui.craft_macro_copied,{0})
        self.assertEqual(ui.craft_macro_last_copy,0)
        FarmToolsUI.handle_farm_tool_action(ui,'tool_macro_copy_next',None)
        self.assertEqual(ui.root.clipboard_append.call_args.args,(blocks[1],))
        self.assertEqual(ui.craft_macro_copied,{0,1})
        self.assertEqual(ui.craft_macro_block,1)
        FarmToolsUI.handle_farm_tool_action(ui,'tool_macro_copy_next',None)
        self.assertEqual(ui.root.clipboard_append.call_count,2)
        FarmToolsUI.handle_farm_tool_action(ui,'tool_macro_lang','fr')
        self.assertEqual(ui.craft_macro_copied,set());self.assertIsNone(ui.craft_macro_last_copy)

    @patch('engine.craft_macro._catalog',side_effect=names)
    @patch('engine.craft_coach.recipe_stats',return_value=RecipeStats(83,2600,6200,80,123,107))
    def test_prominent_count_numbered_tabs_and_copy_next(self,_,__):
        for w,h in ((286,700),(620,500),(1130,900)):
            ui=Fake(w,h);ui.craft_coach_result=plan(16);ui.craft_coach_view='macro';ui.craft_macro_language='en';ui.craft_macro_block=0
            ui.craft_macro_copied={0};ui.craft_macro_last_copy=0;ui.canvas=Mock();ui.dash_font=Mock()
            ui.draw_coach_dashboard(w<420);labels=dict((s,y) for y,s in ui.labels);actions=[b[0] for b in ui.buttons]
            self.assertLess(labels['macro_needed'],labels['macro_lang'])
            self.assertLess(labels['macro_order'],labels['macro_lang'])
            self.assertEqual(actions.count('tool_macro_block'),2)
            self.assertEqual(actions.count('tool_macro_copy'),1)
            self.assertEqual(actions.count('tool_macro_copy_next'),1)
            self.assertIn('macro_paste_next',labels)
            self.assertIn('macro_lines',labels)
            self.assertLessEqual(max(b[-1] for b in ui.buttons),h-ui.footer_extra()-30)

if __name__=='__main__':unittest.main()
