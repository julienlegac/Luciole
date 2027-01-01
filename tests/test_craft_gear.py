"""Gear filtering, exact HQ arithmetic, acquisition links and optional catalogue."""
import unittest
from unittest.mock import patch, Mock
from engine.craft_gear import Gear,recommend,lodestone_url,catalogue,book_name
from engine.recipes import Catalog
from engine.farm_tools_ui import FarmToolsUI
from scripts.build_craft_gear import gear_data
from types import SimpleNamespace

class CraftGearTests(unittest.TestCase):
    def test_pinned_item_schema(self):
        item={'#':'47164','Name':"Gold Thumb's Cross-pein Hammer",'EquipSlotCategory':'1','ClassJobCategory':'10','LevelEquip':'100','LevelItem':'750','BaseParam[0]':'70','BaseParamValue[0]':'1517','BaseParam[1]':'71','BaseParamValue[1]':'786','BaseParamSpecial[0]':'70','BaseParamValueSpecial[0]':'203','BaseParamSpecial[1]':'71','BaseParamValueSpecial[1]':'105','CanBeHq':'True','IsGlamorous':'True','ItemSearchCategory':'20'}
        cats=[{'#':'10','BSM':'True'}]
        recipes={'recipes':[[37431,9,100,47164,1,True,[[4,2]]]],'names':{lang:{'47164':'Hammer'} for lang in ('en','fr','de','ja')}}
        rows=gear_data([item],cats,recipes,[{'#':'37431','SecretRecipeBook':'105'}])
        self.assertEqual(rows,[[47164,'main',[9],100,750,[1517,786,0],[1720,891,0],True,[(37431,9,100,105)]]])
        self.assertEqual(gear_data([dict(item,IsUntradable='True')],cats,{'names':recipes['names']}),[])
        self.assertEqual(gear_data([dict(item,EquipSlotCategory='13')],cats,recipes),[])

    def test_recommendations_no_wrong_job_or_level(self):
        def g(i,slot,jobs,level,stats,market=True):return Gear(i,slot,jobs,level,level,stats,None,market,())
        gear=[g(1,'main',(9,),80,(10,10,0)),g(2,'main',(9,),100,(100,100,0)),g(3,'main',(8,),70,(200,200,0)),g(4,'body',tuple(range(8,16)),70,(20,15,0)),g(5,'off',(9,),70,(500,500,0),False),g(6,'head',(9,),50,(0,20,0))]
        self.assertEqual([x.item for x in recommend(9,80,10,10,gear)],[1,6,4])
        self.assertEqual([x.item for x in recommend(9,100,10,0,gear)],[2,4])
        self.assertEqual(recommend(9,100,0,0,gear),())
        self.assertEqual(recommend(32,100,1,1,gear),())

    def test_real_catalogue_reference(self):
        data=catalogue()
        if data is None:self.skipTest('Generate pinned gear catalog')
        self.assertGreater(len(data[0]),1000)
        c=Catalog()
        for job in range(8,16):
            for level in (25,60,100):
                choices=recommend(job,level,500,500)
                self.assertTrue(choices)
                self.assertTrue(all(x.level<=level and job in x.jobs for x in choices))
                self.assertTrue(all(x.market or x.recipes for x in choices))
                self.assertTrue(all(c.name(x.item,'fr')!=f'Item #{x.item}' for x in choices))
                self.assertEqual(len(set(x.slot for x in choices)),len(choices))
        hammer=next(x for x in recommend(9,100,500,500) if x.slot=='main')
        self.assertEqual(hammer.item,47164)
        self.assertEqual(hammer.base,(1517,786,0));self.assertEqual(hammer.hq,(1720,891,0))
        self.assertEqual(book_name(105,'fr'),'Métallurgie experte XII')

    def test_link_encoded_and_no_missing_data_crash(self):
        self.assertEqual(lodestone_url('A & B','fr',True),'https://fr.finalfantasyxiv.com/lodestone/playguide/db/recipe/?q=A%20%26%20B')
        with patch('engine.craft_gear.catalogue',return_value=None):self.assertEqual(recommend(9,100,1,1),())

    def test_user_click_only_opens_verified_gear_link(self):
        ui=Mock();ui.craft_gear_choices=(Gear(47164,'main',(9,),100,750,(1517,786,0),(1720,891,0),True,((37431,9,100,105),)),);ui.language='fr';ui.recipe_catalog.name.return_value='Marteau'
        with patch('webbrowser.open') as browser:
            FarmToolsUI.handle_farm_tool_action(ui,'tool_gear_recipe',47164)
            browser.assert_called_once_with('https://fr.finalfantasyxiv.com/lodestone/playguide/db/recipe/?q=Marteau')
            FarmToolsUI.handle_farm_tool_action(ui,'tool_gear_recipe',123)
            self.assertEqual(browser.call_count,1)

if __name__=='__main__':unittest.main()
