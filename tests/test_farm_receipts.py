# SPDX-License-Identifier: GPL-3.0-only
"""Synthetic market purchases must never inflate the professions ledger."""
import runpy
import struct
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

APP = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'Luciole.pyw'))
LAB, GATHER = APP['LAB'], APP['GATHER']
ACTOR = 0x10000001
OPCODE = 0x02E2


class FarmReceiptTests(unittest.TestCase):
    def test_purchase_notifications_are_not_counted_by_live_overlay(self):
        # Public LogMessage sheet: purchases 734/735/1687/6079/6080 are
        # LogKind 57, resource receipts 1049/1050 are 67, synthesis 1158/1159 are 66.
        reader = APP['Reader'](offline=True)
        try:
            decoder = LAB.Decoder({OPCODE: ('gather_receipt', 0)})
            ledger = GATHER.GatheringLedger(enabled=False, cutoff=100)
            overlay = object.__new__(APP['Overlay'])
            overlay.reader, overlay.farm = reader, ledger
            overlay.market = Mock()
            overlay.market.item_name.return_value = None
            overlay.update_job_tab = Mock()
            overlay.mode = 0
            reader.feed(LAB.Identity(100000, ACTOR, 'Synthetic player', 16, True))

            def receipt(time, code, item, category, qty):
                packet = LAB.Packet(ACTOR, ACTOR, time, OPCODE,
                                    struct.pack('<5I', time, code, category, item, qty))
                for event in decoder.decode(packet):
                    reader.feed(event)
                overlay.farm_poll()

            for i, code in enumerate((734, 735, 1687, 6079, 6080)):
                receipt(101000 + i * 1000, code, 42, 2, 3)
            self.assertEqual(ledger.resource_rows(), [])
            receipt(106000, 1049, 42, 1, 0)
            receipt(107000, 1050, 42, 2, 3)
            receipt(107000, 1053, 42, 1, 0)
            receipt(107000, 1054, 42, 2, 3)
            # Buying an already tracked item must not increase the count.
            receipt(108000, 735, 42, 2, 99)
            self.assertEqual({r.item: r.quantity for r in ledger.resource_rows()}, {42: 4})
            reader.feed(LAB.LocalClass(110000, ACTOR, 9, 100))
            receipt(111000, 1158, 43, 1, 0)
            receipt(112000, 1159, 43, 2, 3)
            receipt(112000, 1156, 43, 1, 0)
            receipt(112000, 1157, 43, 2, 3)
            receipt(113000, 734, 43, 2, 99)
            self.assertEqual({r.item: r.quantity for r in ledger.resource_rows()}, {42: 4, 43: 4})
        finally:
            reader.history.close()

    def test_purchase_and_general_acquisition_channels_ignored_in_native_fallback(self):
        def message(prefix):
            # Minimal synthetic SeString: item link ID 42, display name, end link.
            return (b'\x1f\x1f' + prefix.encode('utf-8') +
                    b'\x02\x27\x03\x03\x2b\x03Iron Ore\x02\x27\x02\xcf\x03.')

        def record(kind, prefix):
            return struct.pack('<IHH', 200, kind, 0) + message(prefix)

        entries = [record(0x0039, 'You purchase 2 '),
                   record(0x0839, 'You purchase 2 '),
                   record(0x0839, 'You obtain 2 '),
                   record(0x0839, 'Vous obtenez 2 '),
                   record(0x0843, 'You obtain 3 '),
                   record(0x0842, 'You synthesize 4 ')]
        offset, offsets = 0, []
        for entry in entries:
            offset += len(entry)
            offsets.append(offset)
        raw = (struct.pack('<II', 0, len(entries)) +
               struct.pack('<' + str(len(entries)) + 'I', *offsets) + b''.join(entries))
        with patch.object(GATHER, 'read_native_log', return_value=raw):
            events = list(GATHER.records(Path('synthetic-only.log')))
        self.assertEqual([(i, e.item, e.quantity) for i, _, e in events], [(4, 42, 3), (5, 42, 4)])


if __name__ == '__main__':
    unittest.main()
