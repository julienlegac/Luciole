"""Synthetic raid report data, privacy, HTML, and role-aware MVP checks."""
import json
import runpy
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from engine.raid_report import build_report,render_html

ROOT=Path(__file__).resolve().parents[1]

def actor(n,job,dps,hps=0,deaths=0,**more):
    row=dict(id=f'1{n:07d}',name=f'Private Name {n} <script>bad</script>',type='player',job=job,dps=dps,hps=hps,deaths=deaths,damage=dps*60,heal=hps*60,aggro_hits=0,tankbuster_hits=0,ehps=None)
    row.update(more);return row

def battle():
    return dict(id='private-battle-id',local_id='10000001',zone='Raid',zone_id=999,started=1800000000,duration=60,comparison={'state':'clear'},actors=[actor(1,'DRK',100,aggro_hits=20),actor(2,'SAM',300),actor(3,'WHM',50,100,ehps=80),actor(4,'RDM',250,deaths=1),dict(actor(5,'DRK',99999),type='monster',name='Private monster'),dict(actor(6,'SMN',12345),type='companion',owner='Private Name 2')])

class RaidReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.ns=runpy.run_path(str(ROOT/'Luciole.pyw'),run_name='raid_report_test');cls.score=staticmethod(cls.ns['mvp_ranking'])
    def test_anonymized_model_mvp_and_observed_contributions(self):
        report=build_report(battle(),'Raid','fr',True,self.score)
        self.assertEqual(len(report['rows']),4);self.assertEqual(report['totals'],{'dps':700,'hps':100,'deaths':1})
        self.assertEqual([x['role'] for x in report['rows']],['TANK','DPS','HEAL','DPS'])
        self.assertTrue(report['mvp']);self.assertTrue(any(x['partial'] for x in report['mvp']))
        self.assertTrue(any('20' in s for s in report['rows'][0]['highlights']))
        self.assertIn('HPS utiles vérifiés · 80',report['rows'][2]['highlights'])
        self.assertNotIn('Aucun K.O. observé',report['rows'][3]['highlights'])
        html=render_html(report);serialized=json.dumps(report,ensure_ascii=False)
        for secret in ('Private Name','private-battle-id','10000001','Private monster','99999','12345','<script>'):
            self.assertNotIn(secret,html);self.assertNotIn(secret,serialized)
        self.assertIn('Joueur 1',html);self.assertIn('MVP historique estimé',html);self.assertIn('UTC',html)
        self.assertNotIn('https://',html);self.assertIn('@media print',html);self.assertIn("default-src 'none'",html)
    def test_names_opt_in_escaped_and_ids_never_exported(self):
        data=battle();data['actors'][0]['name']=data['actors'][0]['id'];data['actors'][1]['name']='Name <img src=x onerror=alert(1)>'
        report=build_report(data,'<svg onload=bad>','en',False,self.score);html=render_html(report)
        self.assertIn('Name &lt;img src=x onerror=alert(1)&gt;',html);self.assertNotIn('<img src=x',html)
        self.assertNotIn('<svg onload=bad>',html);self.assertIn('&lt;svg',html);self.assertNotIn('10000001',html)
        self.assertIn('Real names',html)
    def test_legacy_missing_data_is_not_zero_or_false_mvp(self):
        data=battle();data.pop('comparison');data['actors'][0].pop('aggro_hits');data['actors'][1].pop('dps');data['actors'][1].pop('deaths')
        report=build_report(data,'Raid','en',True,self.score)
        self.assertEqual(report['mvp'],[]);self.assertIsNone(report['totals']['dps']);self.assertIsNone(report['totals']['deaths'])
        self.assertEqual(report['outcome'],'Outcome not recorded');self.assertIn('MVP unavailable',render_html(report));self.assertNotIn('No observed K.O.s',report['rows'][1]['highlights'])
    def test_export_requires_explicit_view_and_save_path(self):
        o=SimpleNamespace(raid_report_open=True,raid_report_dialog=False,raid_report_anonymized=True,reader=SimpleNamespace(history=SimpleNamespace(get=lambda _:battle())),history_id='private-id',language='fr',root=Mock(),raid_report_model=lambda data:build_report(data,'Raid','fr',True,self.score),raid_report_notice='')
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'report.html'
            with patch('tkinter.filedialog.asksaveasfilename',return_value=''):
                self.ns['Overlay'].export_raid_report(o)
                self.assertFalse(path.exists())
            with patch('tkinter.filedialog.asksaveasfilename',return_value=str(path)):
                self.ns['Overlay'].export_raid_report(o)
                self.assertTrue(path.exists());self.assertEqual(o.raid_report_notice,'save_ok');self.assertNotIn('Private Name',path.read_text(encoding='utf8'))
            o.raid_report_open=False
            with patch('tkinter.filedialog.asksaveasfilename') as dialog:
                self.ns['Overlay'].export_raid_report(o);dialog.assert_not_called()
            self.assertFalse(o.raid_report_dialog)

if __name__=='__main__':unittest.main()
