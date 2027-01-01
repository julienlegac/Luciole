# SPDX-License-Identifier: GPL-3.0-only
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace
from engine.performance import context, compare, delta
import test_history_dashboard

APP=runpy.run_path(str(Path(__file__).resolve().parents[1]/'Luciole.pyw'))
OWN='10000001';DUTIES={11:22,12:22,13:23}


def battle(ident,started,zone=11,job='DRK',level=60,state='clear',name='Synthetic',own=OWN,mixed=False):
    row=dict(id=own,type='player',name=name,job=job,dps=started,hps=10,ehps=None,dtps=50,deaths=1)
    data=dict(id=ident,started=started,zone='Test duty',zone_id=str(zone),duration=90,local_id=own,actors=[row])
    if state=='legacy':data['personal']=dict(job=job,rotation=dict(reported_level=level))
    else:data['comparison']=dict(duty=DUTIES.get(zone,0),level=level,state=state,mixed=mixed)
    return data


class PerformanceTests(unittest.TestCase):
    def test_strict_context_and_previous_only(self):
        selected=battle('a',100)
        candidates=[battle('future',110),battle('wrong_duty',99,zone=13),battle('different_job',98,job='SAM'),
                    battle('different_level',97,level=61),battle('unknown_level',96,level=None),
                    battle('other_player',95,own='10000002'),battle('different_name',94,name='Other'),
                    battle('mixed',93,mixed=True),battle('closed',92,state='closed'),battle('active',91,state='active'),
                    battle('legacy',90,state='legacy'),battle('valid2',89,zone=12),battle('valid1',88)]
        key,rows=compare(selected,candidates,DUTIES)
        self.assertEqual(key,(22,OWN,'Synthetic','DRK',60,'clear'))
        self.assertEqual([x['id'] for x in rows],['valid1','valid2','a'])
        self.assertEqual(delta(rows[-1]['dps'],rows[-2]['dps']),11)
        self.assertIsNone(delta(None,10))
        self.assertIsNone(context(battle('outdoor',100,zone=15),DUTIES))
        self.assertIsNone(context(battle('active',100,state='active'),DUTIES))
        self.assertIsNone(context({**selected,'duration':5},DUTIES))

    def test_legacy_and_unknown_level_group_only_with_matching_context(self):
        selected=battle('a',100,level=None,state='legacy')
        key,rows=compare(selected,[battle('valid',90,level=None,state='legacy'),battle('known',80,level=60,state='legacy'),battle('clear',70,level=None)],DUTIES)
        self.assertEqual(key[-2:],(None,'legacy'))
        self.assertEqual([r['id'] for r in rows],['valid','a'])

    def test_store_filters_candidates_and_invalidates_cached_comparison(self):
        store=APP['HistoryStore'](offline=True)
        try:
            entries=[battle('a',100),battle('b',90),battle('c',80,job='SAM'),battle('d',70,zone=13)]
            for b in entries:store.db.execute('INSERT INTO battles VALUES (?,?,?,?,?,?)',(b['id'],b['started'],b['zone'],b['duration'],1,json.dumps(b)))
            with patch.dict(store.performance.__func__.__globals__,{'duty_catalog':lambda:DUTIES}):
                key,rows=store.performance(entries[0]);self.assertEqual([r['id'] for r in rows],['b','a'])
                self.assertIs(store.performance(entries[0])[1],rows)
                ss=APP['Session']('11','Test duty',50,local_id=OWN,duty_id=22);ss.full_start=50;ss.full_last=90;ss.hostile=[50,60,70,80,90];ss.victory=90;ss.history_dirty=True
                ss.jobs[OWN]=32;ss.full_meta[OWN]={'name':'Synthetic','job':'DRK','type':'player','owner':''};ss.full_stats[OWN]['damage']=10000
                ss.comparison_jobs.add(32);ss.comparison_levels.add(60)
                store.save(ss)
                self.assertEqual(store.get(ss.history_id)['comparison'],dict(duty=22,level=60,mixed=False,state='clear'))
                self.assertEqual([r['id'] for r in store.performance(entries[0])[1]],[ss.history_id,'b','a'])
        finally:store.close()

    def test_dashboard_links_chart_and_no_data(self):
        anchor=battle('a',100);context_rows=compare(anchor,[battle('b',90),battle('c',80)],DUTIES)
        for w,h,compact in ((1172,900,False),(620,740,False),(286,740,True)):
            o=test_history_dashboard.HistoryDashboardTests().fixture(w,h,compact);o.canvas=Mock();o.history_id='a';o.reader.history.get.return_value=anchor
            o.draw_history_dashboard(compact);self.assertIn('performance',[x[0] for x in o.history_boxes])
            o.history_performance=True;o.reader.history.performance.return_value=context_rows
            o.draw_history_dashboard(compact)
            self.assertTrue({'back','performance_metric','battle'}<={x[0] for x in o.history_boxes})
            self.assertEqual(o.canvas.create_line.call_count,2)
            self.assertEqual({x[1] for x in o.history_boxes if x[0]=='performance_metric'},{'dps','hps','deaths','dtps'})
            o.reader.history.performance.return_value=(None,[]);o.draw_history_dashboard(compact)
            self.assertEqual([x[0] for x in o.history_boxes],['back'])

if __name__=='__main__':unittest.main()
