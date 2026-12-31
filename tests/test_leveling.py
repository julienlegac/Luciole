import unittest
from engine.leveling import recommended
from engine.recipes import Catalog,Recipe
from types import SimpleNamespace
class LevelingTests(unittest.TestCase):
    def setUp(self):
        self.data={"duties":{"1":["dungeon",15,0],"2":["dungeon",47,0],"3":["dungeon",51,100],"4":["raid",60,170],"5":["alliance",50,50]},"hunts":{},"names":{"en":{"duties":{"1":"Sastasha","2":"Aurum Vale","3":"Dusk Vigil","4":"Alexander","5":"Labyrinth"}}}}
    def test_combat_level_and_content(self):
        rec=recommended(19,50,metadata=self.data)
        self.assertEqual([x.name for x in rec if x.kind=="dungeon"],["Aurum Vale","Sastasha"])
        self.assertTrue(any(x.kind=="alliance" for x in rec))
        self.assertFalse(any(x.kind=="raid" for x in rec))
        self.assertTrue(all(x.level is None or x.level<=50 for x in rec))
    def test_below_dungeon_level(self):
        self.assertFalse(any(x.kind=="dungeon" or x.kind.startswith("roulette") for x in recommended(5,8,metadata=self.data)))
    def test_blue_is_limited(self):
        self.assertFalse(any(x.kind=="dungeon" or x.kind.startswith("roulette") for x in recommended(36,60,metadata=self.data)))
    def test_crafting_only_matching_job_and_level(self):
        c=SimpleNamespace(by_job={9:[Recipe(1,9,83,10,1,False,((20,2),)),Recipe(2,9,86,11,1,True,((20,2),)),Recipe(3,9,85,12,1,True,((20,2),))],10:[Recipe(4,10,85,13,1,True,())]},untradeable={10},name=lambda i,lang:{10:"Rarefied sword",11:"Too high",12:"Hammer",13:"Other job"}[i])
        rec=recommended(9,85,recipes=c)
        self.assertEqual([x.recipe_id for x in rec if x.recipe_id],[1,3])
    def test_gathering_job_filter(self):
        c=SimpleNamespace(by_job={16:[Recipe(1,16,94,10,1,False,()),Recipe(2,16,95,11,1,False,())]},untradeable=set(),name=lambda i,lang:str(i))
        self.assertEqual([x.recipe_id for x in recommended(16,94,resources=c) if x.recipe_id],[1])
    def test_maximum_level(self):
        self.assertEqual(recommended(32,100,metadata=self.data),[])
        self.assertEqual(recommended(9,100),[])
        self.assertEqual(recommended(36,80,metadata=self.data),[])
        self.assertTrue(recommended(36,79,metadata=self.data))
    def test_unknown_level_no_guess(self):
        self.assertEqual(recommended(9,None),[]);self.assertEqual(recommended(0,100),[])

    def test_dashboard_sections_keep_all_suggestions(self):
        from engine.leveling_ui import activity_sections
        rows=recommended(32,60,metadata=self.data)
        grouped=activity_sections(rows)
        flattened=[row for _,items in grouped for row in items]
        self.assertCountEqual(flattened,rows)
        self.assertEqual(grouped[0][0],"roulette_group")
        self.assertEqual(grouped[1][0],"dungeon_group")
        self.assertTrue(any(group=="more_roulette_group" for group,_ in grouped))

    def test_job_selector_keeps_all_jobs(self):
        from engine.leveling_ui import picker_groups,job_group
        from engine.leveling import JOBS
        all_jobs={j for cat in ("combat","farm") for _,ids in picker_groups(cat) for j in ids}
        self.assertEqual(all_jobs,set(JOBS))
        self.assertEqual(job_group(32),"tanks")
        self.assertEqual(job_group(9),"crafters")
        self.assertEqual(picker_groups("combat","tanks"),[("tanks",(19,21,32,37))])
        self.assertEqual(set(picker_groups("combat","classes",large=True)[0][1]),{1,2,3,4,5,6,7,26,29})

    def test_dps_subgroups(self):
        from engine.leveling_ui import picker_groups,job_group
        self.assertEqual(job_group(34),"melee")
        self.assertEqual(job_group(23),"ranged")
        self.assertEqual(job_group(35),"magic")
        groups=picker_groups("combat","all",large=True)
        self.assertEqual([k for k,_ in groups],["tanks","healers","melee","ranged","magic"])
        self.assertEqual(sum(len(ids) for _,ids in picker_groups("combat","dps")),14)
