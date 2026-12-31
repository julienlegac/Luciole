import struct
import unittest
import runpy
from pathlib import Path
from types import SimpleNamespace
from engine.decoder import Decoder,Packet,CraftStats,P1,P2
class CraftStatsTests(unittest.TestCase):
    def test_stats_packet(self):
        d=Decoder({0x1B7:("player_stats",0)})
        b=bytearray(224)
        for offset,n in ((40,507),(104,2606),(108,2457)):
            struct.pack_into("<I",b,offset,n)
        self.assertEqual(d.decode(Packet(P1,P1,1000,0x1B7,bytes(b))),[CraftStats(1000,P1,2606,2457,507)])
        self.assertEqual(d.decode(Packet(P2,P1,1000,0x1B7,bytes(b))),[])
        self.assertEqual(d.decode(Packet(P1,P1,1000,0x1B7,bytes(b[:112]))),[])
        self.assertEqual(d.decode(Packet(P1,P1,1000,0x1B7,bytes(b)+bytes(16))),[CraftStats(1000,P1,2606,2457,507)])
        struct.pack_into("<I",b,104,999999)
        self.assertEqual(d.decode(Packet(P1,P1,1000,0x1B7,bytes(b))),[])

    def test_only_confirmed_current_job(self):
        ui=runpy.run_path(str(Path(__file__).resolve().parents[1]/"Luciole.pyw"))
        reader=ui["Reader"](offline=True);lab=ui["LAB"]
        try:
            reader.feed(lab.CraftStats(1000,P1,2606,2457,507))
            self.assertIsNone(reader.avatar.craft_stats)
            reader.feed(lab.LocalClass(1100,P1,9,85))
            reader.feed(lab.CraftStats(1200,P2,1000,1000,400))
            self.assertIsNone(reader.avatar.craft_stats)
            reader.feed(lab.CraftStats(1300,P1,2606,2457,507))
            self.assertEqual(reader.avatar.craft_stats,(9,2606,2457,507,1300))
            reader.feed(lab.LocalClass(1400,P1,16,94))
            self.assertIsNone(reader.avatar.craft_stats)
        finally:reader.history.db.close()
