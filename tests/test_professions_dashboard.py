"""Responsive layout and filtering invariants; no live game access."""
import unittest
from engine.professions_dashboard import dashboard_variant, filtered_rows
from engine.gathering import Row

class ProfessionsDashboardTests(unittest.TestCase):
    def test_reference_breakpoints(self):
        for size,variant in [((1440,900),"wide"),((800,680),"medium"),((286,280),"compact"),((1400,280),"compact"),((680,500),"medium")]:
            self.assertEqual(dashboard_variant(*size),variant)

    def test_search_and_job_filter_do_not_modify_the_ledger(self):
        rows=[(Row(1,"NQ",16,"Éclat de feu",20),None,"Éclat de feu"),
              (Row(2,"HQ",9,"Fendoir",1),None,"Fendoir")]
        self.assertEqual(len(filtered_rows(rows,"",None)),2)
        self.assertEqual(filtered_rows(rows,"eclat",None),rows[:1])
        self.assertEqual(filtered_rows(rows,"FENDoir",9),rows[1:])
        self.assertEqual(filtered_rows(rows,"eclat",9),[])
        self.assertEqual(len(rows),2)
