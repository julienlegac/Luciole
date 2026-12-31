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
    def test_planner_reference(self):
        r=RecipeStats(83,2600,6200,80,123,107,collectable=True)
        p=plan_rotation(85,2606,2457,507,r)
        self.assertTrue(p.complete); self.assertEqual(p.quality,6200)
        self.assertTrue(simulate_rotation(85,2606,2457,507,r,[s.action for s in p.steps]).complete)
    def test_catalog_when_built(self):
        r=recipe_stats(34718)
        if r is None:self.skipTest('Generate public metadata with scripts/build_craft_coach.py')
        self.assertEqual((r.level,r.difficulty,r.quality,r.durability,r.collectable),(83,2600,6200,80,True))
        p=simulate_rotation(85,2606,2457,507,r,['Muscle Memory'])
        self.assertEqual(p.steps[0].label('fr'),'Mémoire musculaire')

if __name__=='__main__':unittest.main()
