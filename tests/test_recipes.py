# SPDX-License-Identifier: GPL-3.0-only
import gzip, json, tempfile, unittest, sys
from pathlib import Path
from engine.recipes import Catalog,Recipe,value,level_groups,accordion_rows
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from build_catalogs import recipe_data,gatherable_data
from engine.gathering import observed_demand,Market,Demand,recent_velocity,estimate
import time
class RecipeTests(unittest.TestCase):
    def test_market_uses_latest_50_sales_without_lot_bias(self):
        now=2000000
        recent=[dict(timestamp=now-i,pricePerUnit=99 if i<3 else 58,
                     quantity=99 if i<3 else 1000,hq=False) for i in range(50)]
        history=recent+[dict(timestamp=now-80,pricePerUnit=500,quantity=99,hq=False),
                        dict(timestamp=now-1,pricePerUnit=1000,quantity=1,hq=True),
                        dict(timestamp=now-8*86400,pricePerUnit=900,quantity=1,hq=False),
                        dict(timestamp=now+1,pricePerUnit=0,quantity=5,hq=False)]
        q=estimate({"recentHistory":list(reversed(history))},now=now)
        self.assertEqual(q.sample,50)
        self.assertEqual(q.units,3*99+47*1000)
        self.assertAlmostEqual(q.mean,(3*99*99+47*1000*58)/q.units)
        self.assertEqual(estimate({"recentHistory":history},hq=True,now=now).mean,1000)
        self.assertIsNone(estimate({"recentHistory":[]},now=now).mean)
    def test_gatherable_levels_and_jobs(self):
        items=[{"#":"1","Item":"42","GatheringItemLevel":"205"}]
        points=[{"GatheringType":"0","Item[0]":"1","GatheringLevel":"80"},{"GatheringType":"2","Item[0]":"1","GatheringLevel":"80"}]
        fish=[{"Item":"43","GatheringItemLevel":"4"}]
        self.assertEqual(gatherable_data(items,points,fish,[],{"205":70,"4":4}),[[16,42,70],[17,42,70],[18,43,4]])
    def test_high_filter_only_returns_verified_14_day_results(self):
        m=Market(enabled=False);now=time.time()
        m.demand_cache["Moogle",2]=(now,Demand(100,10,75,12,1200,100,False,False))
        m.demand_cache["Moogle",3]=(now,Demand(900,90,0,1,900,90,False,False))
        m.demand_cache["Moogle",4]=(now,None)
        m.screen_cache["Moogle",5]=(now,99999)
        self.assertEqual(m.scan_demand("Moogle",[2,3,4,5,5]),({2},2,4,1))
        self.assertEqual(m.scan_demand("Other",[2]),(set(),0,1,0))
        self.assertEqual(recent_velocity({"results":[{"itemId":2,"nq":{"dailySaleVelocity":{"world":{"quantity":5}}},"hq":{"dailySaleVelocity":{"world":{"quantity":2}}}}]}),{2:7})
    def test_stable_demand_not_one_day_spike(self):
        now=2000000;regular=[dict(timestamp=now-d*86400-3600-i,quantity=10) for d in range(10) for i in range(5)]
        v=observed_demand(regular,now);self.assertTrue(v.high);self.assertEqual((v.units24,v.sales24,v.strong_days),(50,5,10))
        spike=observed_demand([dict(timestamp=now-60-i,quantity=99) for i in range(100)],now)
        self.assertFalse(spike.high);self.assertEqual(spike.strong_days,1)
        self.assertFalse(observed_demand(regular,now,last_upload=(now-3*86400)*1000).high)
    def test_accordion_only_displays_open_groups(self):
        rows=[Recipe(i,9,l,i,1,False,()) for i,l in enumerate((1,10,11,20,21,0),1)]
        self.assertEqual([(k,len(v)) for k,v in level_groups(rows)],[(0,1),(1,2),(11,2),(21,1)])
        result=accordion_rows(rows,{11});self.assertEqual([x[1] for x in result if x[0]=="recipe"],[3,4]);self.assertEqual(len(result),6)
        self.assertTrue(all(x[0]=="group" for x in accordion_rows(rows,set())))
    def test_recipe_csv_conversion(self):
        row={"#":"10","CraftType":"1","RecipeLevelTable":"7","ItemResult":"100","AmountResult":"3","CanHq":"True","Ingredient[0]":"50","AmountIngredient[0]":"2","Ingredient[6]":"2","AmountIngredient[6]":"4","Ingredient[1]":"50","AmountIngredient[1]":"1"}
        records=recipe_data([row],{"7":42});self.assertEqual(records,[[10,9,42,100,3,True,[(50,3),(2,4)]]])
    def test_price_yield_and_unknown(self):
        r=Recipe(10,9,42,100,3,True,((50,2),(2,4)))
        quotes={(50,"NQ"):20,(2,"NQ"):5,(100,"NQ"):40,(100,"HQ"):100}
        self.assertEqual(value(r,quotes),(60,120,60));self.assertEqual(value(r,quotes,"HQ"),(60,300,240))
        del quotes[(2,"NQ")];self.assertEqual(value(r,quotes),(None,120,None))
    def test_local_search_by_job_and_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"recipes.json.gz"
            with gzip.open(path,"wt",encoding="utf-8") as f:json.dump({"recipes":[[10,9,42,100,3,True,[[50,2]]],[11,8,12,110,1,False,[[50,1]]]],"names":{"en":{"100":"Iron bar","110":"Wood"},"fr":{"100":"Épée"}},"untradeable":[110]},f)
            c=Catalog(path);self.assertEqual([r.id for r in c.find(9,"fr","epee")],[10]);self.assertEqual(c.find(8,"fr","epee"),[]);self.assertEqual(c.name(110,"fr"),"Wood")
