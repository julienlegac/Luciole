"""All tests use synthetic game events and temporary, in-memory state."""
# SPDX-License-Identifier: GPL-3.0-only
import ast
import json
from pathlib import Path
import runpy
import string
import sys
import unittest
import tempfile
from unittest.mock import patch, mock_open

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
APP=runpy.run_path(str(ROOT/"Luciole.pyw"))
LAB=APP["LAB"]
GATHER=APP["GATHER"]

class OfflineTests(unittest.TestCase):
    def test_synthetic_decoder(self):
        LAB.self_test()

    def test_complete_locales(self):
        self.assertEqual(len(APP["LANGUAGES"]),100)
        self.assertEqual(len(APP["I18N"]),182)
        fmt=string.Formatter()
        for lang in APP["LANGUAGES"]:
            country=APP["LOCALE_META"][lang][0]
            self.assertTrue((ROOT/"engine"/"locales"/"flags"/(country+".png")).is_file(),lang)
            for key,source in APP["I18N"].items():
                values={n:(100 if spec else "Example") for _,n,spec,_ in fmt.parse(source[1]) if n is not None}
                self.assertTrue(APP["tr"](lang,key,**values),(lang,key))

    def test_combat_metrics(self):
        reader=APP["Reader"](offline=True)
        try:
            a,b,c,npc=0x10000001,0x10000002,0x10000003,0x40000001
            reader.start_live_session(100)
            for actor,name,job in ((a,"DPS fixture",34),(b,"Tank fixture",32),(c,"Heal fixture",24)):
                reader.feed(LAB.Identity(100000,actor,name,job))
                reader.feed(LAB.Effect(101000,actor,npc,7,actor,"damage",5000,True,True))
                reader.feed(LAB.Effect(111000,actor,npc,7,actor+1,"damage",5000,False,False))
            reader.feed(LAB.Effect(111000,npc,b,7,8,"damage",2000))
            reader.feed(LAB.Effect(111000,c,b,123,9,"heal",5000))
            ranks=reader.current.ranked()
            self.assertEqual(ranks["DPS"][0]["dps"],1000)
            self.assertEqual(ranks["DPS"][0]["crit_pct"],50)
            self.assertEqual(ranks["TANK"][0]["dtps"],200)
            self.assertEqual(ranks["HEAL"][0]["hps"],500)
            self.assertIsNone(ranks["HEAL"][0]["overheal"])
            reader.history.save(reader.current)
            self.assertEqual(reader.history.count(),1)
        finally:
            reader.history.close()

    def test_farm_quality_and_jobs(self):
        ledger=GATHER.GatheringLedger(enabled=False)
        ledger.add(GATHER.Gather(999,"NQ","Fixture",4),16)
        ledger.add(GATHER.Gather(999,"NQ","Fixture",6),17)
        ledger.add(GATHER.Gather(999,"HQ","Fixture",2),8)
        rows={(r.item,r.quality):r.quantity for r in ledger.resource_rows()}
        self.assertEqual(rows,{(999,"NQ"):10,(999,"HQ"):2})

    def test_collector_launch_is_limited_and_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"Deucalion.exe"
            exe.touch()
            with patch.object(APP["subprocess"],"Popen") as launch, patch.object(APP["subprocess"],"CREATE_NO_WINDOW",0,create=True):
                APP["start_collector"](exe,None)
            args=launch.call_args.args[0]
            self.assertIn("-NoProfile",args)
            self.assertIn("-Verb RunAs",args[-1])
            self.assertIn("-ne 1",args[-1])
            self.assertEqual(launch.call_args.kwargs["env"]["LUCIOLE_COLLECTOR_EXE"],str(exe.resolve()))
            self.assertNotIn("Bypass",args[-1])

    def test_python_syntax(self):
        for p in (ROOT/"Luciole.pyw",ROOT/"engine/decoder.py",ROOT/"engine/gathering.py",ROOT/"scripts/build_catalogs.py"):
            ast.parse(p.read_text(encoding="utf-8"))

if __name__=="__main__":
    unittest.main()
