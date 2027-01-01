"""Deterministic tests for the offline crafting assistant."""
import unittest
from engine.craft_coach import RecipeStats, recipe_stats, simulate_rotation, plan_rotation

class CraftCoachTests(unittest.TestCase):
    def test_level_cap_and_illegal_actions(self):
        r=RecipeStats(1,100,100,40,50,50)
        for action in ['Groundwork','Muscle Memory','Prudent Touch','Rapid Synthesis']:
            self.assertFalse(simulate_rotation(10,100,100,100,r,[action]).complete)
        self.assertFalse(simulate_rotation(10,100,100,100,r,['Basic Touch','Basic Touch','Basic Touch','Basic Touch']).complete)
        self.assertFalse(simulate_rotation(10,100,100,0,r,['Basic Touch']).complete)
        self.assertTrue(simulate_rotation(10,1000,100,0,r,['Basic Synthesis']).complete)
    def test_reject_expert_and_missing(self):
        self.assertFalse(plan_rotation(100,3000,3000,500,RecipeStats(100,100,100,40,100,100,expert=True)).complete)
        self.assertFalse(plan_rotation(50,3000,3000,500,RecipeStats(80,100,100,40,100,100)).complete)
        self.assertFalse(plan_rotation(100,3000,3000,500,None).complete)
    def test_manipulation_requires_unlock(self):
        r=RecipeStats(80,500,500,80,100,100)
        self.assertIn('invalid',simulate_rotation(80,2500,2500,200,r,['Manipulation']).message)
    def test_normal_condition_reference(self):
        # Public pinned recipe #34718. In-game observed progression before finish 2022,
        # quality 6200, initial stats 2606/2457/507 and Normal conditions.
        r=RecipeStats(83,2600,6200,80,123,107,collectable=True)
        actions=['Muscle Memory','Waste Not II','Veneration','Innovation','Delicate Synthesis','Delicate Synthesis','Delicate Synthesis','Preparatory Touch',"Master's Mend",'Innovation','Delicate Synthesis','Basic Touch','Great Strides',"Byregot's Blessing",'Groundwork']
        p=simulate_rotation(85,2606,2457,507,r,actions)
        self.assertTrue(p.complete); self.assertEqual(p.quality,6200);self.assertEqual(p.steps[-2].progress,2022);self.assertEqual(p.steps[-1].cp,1)
        self.assertEqual(p.progress,2600)
        self.assertTrue(all(s.cp>=0 and s.durability>0 for s in p.steps))
    def test_fendoir_final_durability(self):
        # Standard level-81 recipe, 80 durability. A real user-reported plan
        # reaches zero only on the same action that completes the synthesis.
        r=RecipeStats(81,2000,5200,80,121,105)
        actions=['Reflect','Delicate Synthesis','Innovation','Delicate Synthesis',
                 'Delicate Synthesis','Standard Touch','Advanced Touch','Groundwork']
        p=simulate_rotation(90,3796,3447,504,r,actions)
        self.assertTrue(p.complete)
        self.assertEqual([s.durability for s in p.steps],[70,60,60,50,40,30,20,0])
        self.assertEqual((p.progress,p.quality),(2000,5200))
        self.assertEqual(p.steps[-2].progress,945)
        self.assertEqual(plan_rotation(90,3796,3447,504,r).steps[-1].durability,0)
        # With one more progression requirement, the same finishing step fails.
        harder=RecipeStats(81,2100,5200,80,121,105)
        rejected=simulate_rotation(90,3796,3447,504,harder,actions)
        self.assertFalse(rejected.complete)
        self.assertEqual(len(rejected.steps),7)
        self.assertEqual(rejected.steps[-1].durability,20)

    def test_durability_repair_and_manipulation(self):
        r=RecipeStats(1,60,100,20,50,50)
        actions=['Basic Synthesis','Basic Synthesis','Basic Synthesis']
        self.assertFalse(simulate_rotation(10,100,100,100,r,actions).complete)
        p=simulate_rotation(10,100,100,100,r,['Basic Synthesis',"Master's Mend",'Basic Synthesis','Basic Synthesis'])
        self.assertTrue(p.complete)
        self.assertEqual([s.durability for s in p.steps],[10,20,10,0])
        # Manipulation does not revive a failed craft after the last durability is spent.
        p=simulate_rotation(65,100,100,200,RecipeStats(1,500,100,10,50,50),
                            ['Manipulation','Basic Synthesis'],manipulation=True)
        self.assertFalse(p.complete)
        self.assertEqual(len(p.steps),1)

    def test_result_view_explains_zero_durability(self):
        from unittest.mock import Mock, patch
        from types import SimpleNamespace
        from engine.farm_tools_ui import FarmToolsUI, FARM_TOOLS_I18N
        r=RecipeStats(1,20,100,10,50,50)
        plan=simulate_rotation(10,100,100,0,r,['Basic Synthesis'])
        self.assertTrue(plan.complete)
        ui=Mock()
        ui.W=ui.H=400
        ui.footer_extra.return_value=0
        ui.current_tool_recipe.return_value=SimpleNamespace(id=1,result=1)
        ui.recipe_catalog.name.return_value="Fixture"
        ui.fit.side_effect=lambda value,*args:value
        ui.tool_t.side_effect=lambda key,**kwargs:FARM_TOOLS_I18N["tool_"+key][1].format(**kwargs)
        ui.language="en"
        ui.craft_coach_view="result"
        ui.craft_coach_result=plan
        ui.craft_coach_busy=False
        ui.tool_notice=""
        ui.farm_scroll=0
        ui.row_step.side_effect=lambda n:n
        ui.row_pad.return_value=0
        with patch("engine.craft_coach.recipe_stats",return_value=r):
            FarmToolsUI.draw_craft_coach(ui,Mock(),True)
        texts=[c.args[2] for c in ui.text.call_args_list]
        self.assertTrue(any("0 durability at completion" in t for t in texts))
        self.assertTrue(any("Durability 0/10" in t for t in texts))
        self.assertTrue(any("Dur. 10→0" in t for t in texts))

    def test_planner_reference(self):
        r=RecipeStats(83,2600,6200,80,123,107,collectable=True)
        p=plan_rotation(85,2606,2457,507,r)
        self.assertTrue(p.complete); self.assertEqual(p.quality,6200)
        self.assertTrue(simulate_rotation(85,2606,2457,507,r,[s.action for s in p.steps]).complete)
    def test_trained_perfection_is_once_and_only_consumed_by_durability_loss(self):
        r=RecipeStats(100,3000,12000,10,170,150,90,75)
        p=simulate_rotation(100,3796,3447,504,r,['Trained Perfection','Innovation','Preparatory Touch'])
        self.assertEqual([s.durability for s in p.steps],[10,10,10])
        # A subsequent cost-paying Groundwork at 10 durability has reduced potency
        # and cannot safely finish this recipe.
        fail=simulate_rotation(100,3796,3447,504,r,['Trained Perfection','Innovation','Preparatory Touch','Groundwork'])
        self.assertFalse(fail.complete);self.assertEqual(len(fail.steps),3)
        duplicate=simulate_rotation(100,3796,3447,504,r,['Trained Perfection','Trained Perfection'])
        self.assertEqual(len(duplicate.steps),1)
        self.assertEqual(len(simulate_rotation(99,3796,3447,504,RecipeStats(99,3000,12000,80,170,150),['Trained Perfection']).steps),0)

    def test_level_100_collectable_quality_first_regression(self):
        r=RecipeStats(100,6600,12000,80,170,150,90,75,collectable=True)
        p=plan_rotation(100,3796,3447,504,r)
        self.assertTrue(p.complete);self.assertEqual(p.progress,6600)
        self.assertGreater(p.quality,2167)  # legacy complete plan, same normal inputs
        self.assertTrue(all(s.progress<6600 and s.durability>0 and s.cp>=0 for s in p.steps[:-1]))
        self.assertGreaterEqual(p.steps[-1].cp,0)
        self.assertEqual(sum(s.action=='Trained Perfection' for s in p.steps),1)
        self.assertEqual(simulate_rotation(100,3796,3447,504,r,[s.action for s in p.steps]),p)
        richer=plan_rotation(100,5400,5000,690,r)
        self.assertTrue(richer.complete);self.assertGreaterEqual(richer.quality,11000)
        self.assertTrue(all(s.progress<6600 and s.durability>0 for s in richer.steps[:-1]))

    def test_catalog_when_built(self):
        r=recipe_stats(34718)
        if r is None:self.skipTest('Generate public metadata with scripts/build_craft_coach.py')
        self.assertEqual((r.level,r.difficulty,r.quality,r.durability,r.collectable),(83,2600,6200,80,True))
        p=simulate_rotation(85,2606,2457,507,r,['Muscle Memory'])
        self.assertEqual(p.steps[0].label('fr'),'Mémoire musculaire')

if __name__=='__main__':unittest.main()
