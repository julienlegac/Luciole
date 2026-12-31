import unittest
from engine.planner_dashboard import picker_geometry

class PickerGeometryTests(unittest.TestCase):
    def test_variants(self):
        for width,height,wide,compact,cols in ((1172,900,True,False,4),(716,680,False,False,2),(286,280,False,True,2)):
            cells=picker_geometry(width,height,wide,compact)
            self.assertEqual(len(cells),8)
            self.assertEqual(len(set(x for x,y,w,h in cells)),cols)
            for x,y,w,h in cells:
                self.assertGreater(w,0)
                self.assertLessEqual(x+w,width)
                self.assertLessEqual(y+h,height-29)
