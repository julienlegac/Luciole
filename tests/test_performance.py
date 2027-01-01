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
        self.assertEqual(key,(22,OWN,'Synthetic','DRK',60,'clear','unknown'))
        self.assertEqual([x['id'] for x in rows],['valid1','valid2','a'])
        self.assertEqual(delta(rows[-1]['dps'],rows[-2]['dps']),11)
        self.assertIsNone(delta(None,10))
        self.assertIsNone(context(battle('outdoor',100,zone=15),DUTIES))
        self.assertIsNone(context(battle('active',100,state='active'),DUTIES))
        self.assertIsNone(context({**selected,'duration':5},DUTIES))

    def test_legacy_and_unknown_level_group_only_with_matching_context(self):
        selected=battle('a',100,level=None,state='legacy')
        key,rows=compare(selected,[battle('valid',90,level=None,state='legacy'),battle('known',80,level=60,state='legacy'),battle('clear',70,level=None)],DUTIES)
        self.assertEqual(key[-3:],(None,'legacy','unknown'))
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
                self.assertEqual(store.get(ss.history_id)['comparison'],dict(duty=22,level=60,auto_sync='unknown',mixed=False,state='clear'))
                self.assertEqual([r['id'] for r in store.performance(entries[0])[1]],[ss.history_id,'b','a'])
        finally:store.close()

    def test_manual_mode_separates_auto_synced_unsynced_and_survives_summary_save(self):
        store=APP['HistoryStore'](offline=True)
        try:
            entries=[battle('a',100),battle('b',90),battle('c',80),battle('d',70)]
            for b in entries:store.db.execute('INSERT INTO battles VALUES (?,?,?,?,?,?)',(b['id'],b['started'],b['zone'],b['duration'],1,json.dumps(b)))
            raw=store.db.execute("SELECT data FROM battles WHERE id='a'").fetchone()[0]
            with patch.dict(store.performance.__func__.__globals__,{'duty_catalog':lambda:DUTIES}):
                self.assertEqual(len(store.performance(store.get('a'))[1]),4)
                self.assertTrue(store.set_sync_mode('a','synced'));self.assertTrue(store.set_sync_mode('b','synced'))
                self.assertTrue(store.set_sync_mode('c','unsynced'));self.assertFalse(store.set_sync_mode('missing','synced'))
                self.assertFalse(store.set_sync_mode('a','guessed'))
                self.assertEqual([x['id'] for x in store.performance(store.get('a'))[1]],['b','a'])
                self.assertEqual([x['id'] for x in store.performance(store.get('c'))[1]],['c'])
                self.assertEqual(store.db.execute("SELECT data FROM battles WHERE id='a'").fetchone()[0],raw)
                ss=APP['Session']('11','Test duty',100,local_id=OWN,duty_id=22);ss.history_id='a';ss.full_start=100;ss.full_last=190;ss.hostile=[100,110,120,130,140,150,160,170,180,190];ss.victory=190;ss.history_dirty=True
                ss.jobs[OWN]=32;ss.full_meta[OWN]={'name':'Synthetic','job':'DRK','type':'player','owner':''};ss.full_stats[OWN]['damage']=10000
                ss.comparison_jobs.add(32);ss.comparison_levels.add(60);store.save(ss)
                self.assertEqual(store.get('a')['sync_mode'],'synced')
                self.assertTrue(store.set_sync_mode('a','unknown'));self.assertNotIn('sync_mode',store.get('a'))
                self.assertEqual([x['id'] for x in store.performance(store.get('a'))[1]],['d','a'])
                self.assertTrue(store.set_sync_mode('b','unknown'))
                self.assertEqual([x['id'] for x in store.performance(store.get('a'))[1]],['d','b','a'])
        finally:store.close()

    def test_explicit_sync_message_not_unrestricted_party_or_missing_signal(self):
        import struct
        lab=APP['LAB'];actor=int(OWN,16);reader=APP['Reader'](offline=True)
        decoder=lab.Decoder({0x2e2:('gather_receipt',0)})
        # Use the known local session's mapped duty; no actual game connection.
        try:
            reader.duties={11:22};reader.feed(lab.Zone(100000,actor,11,'init'));reader.feed(lab.Identity(100100,actor,'Synthetic',32,True))
            def send(t,code,count,a=0,b=0,target=actor):
                payload=struct.pack('<5I',1,code,count,a,b)
                for event in decoder.decode(lab.Packet(0,target,t,0x2e2,payload)):reader.feed(event)
            send(100200,4248,1,100);send(100300,4676,0)
            self.assertEqual(reader.current.comparison_auto_sync,'unknown')
            send(100400,618,1,60,target=0x10000002);send(100500,618,2,60)
            self.assertEqual(reader.current.comparison_auto_sync,'unknown')
            send(100600,618,1,60);self.assertEqual(reader.current.comparison_auto_sync,'synced')
            send(100700,619,0);self.assertEqual(reader.current.comparison_auto_sync,'unknown')
            send(100800,11374,2,80,430);self.assertEqual(reader.current.comparison_auto_sync,'synced')
            reader.current.full_start=101;reader.current.victory=102
            send(103000,619,0);self.assertEqual(reader.current.comparison_auto_sync,'synced')
        finally:reader.history.close()

    def test_auto_positive_and_manual_override_precedence(self):
        a=battle('a',100);a['comparison']['auto_sync']='synced'
        self.assertEqual(context(a,DUTIES)[-1],'synced')
        self.assertEqual(context({**a,'sync_mode':'unsynced'},DUTIES)[-1],'unsynced')
        self.assertEqual(context({**a,'sync_mode':'unknown'},DUTIES)[-1],'synced')
        key,rows=compare(a,[battle('unknown',90),{**battle('manual',80),'sync_mode':'synced'}],DUTIES)
        self.assertEqual([x['id'] for x in rows],['manual','a'])

    def test_dashboard_links_chart_and_no_data(self):
        anchor=battle('a',100);context_rows=compare(anchor,[battle('b',90),battle('c',80)],DUTIES)
        for w,h,compact in ((1172,900,False),(620,740,False),(286,740,True)):
            o=test_history_dashboard.HistoryDashboardTests().fixture(w,h,compact);o.canvas=Mock();o.history_id='a';o.reader.history.get.return_value=anchor
            o.draw_history_dashboard(compact);self.assertIn('performance',[x[0] for x in o.history_boxes])
            o.history_performance=True;o.reader.history.performance.return_value=context_rows
            o.draw_history_dashboard(compact)
            self.assertTrue({'back','performance_sync','performance_metric','battle'}<={x[0] for x in o.history_boxes})
            self.assertEqual(o.canvas.create_line.call_count,2)
            self.assertEqual({x[1] for x in o.history_boxes if x[0]=='performance_metric'},{'dps','hps','deaths','dtps'})
            self.assertEqual({x[1] for x in o.history_boxes if x[0]=='performance_sync'},{'unknown','synced','unsynced'})
            o.reader.history.performance.return_value=(None,[]);o.draw_history_dashboard(compact)
            self.assertEqual([x[0] for x in o.history_boxes],['back'])

if __name__=='__main__':unittest.main()
