import unittest
from unittest.mock import Mock
from engine.nav_icons import ICONS, icon_paths, draw_icon

class NavigationIconTests(unittest.TestCase):
    def test_bundled_icon_geometry(self):
        for target in ICONS:
            paths=icon_paths(target)
            self.assertTrue(paths)
            for points in paths:
                self.assertGreaterEqual(len(points),2)
                self.assertTrue(all(0<=x<=24 and 0<=y<=24 for x,y in points))
            canvas=Mock()
            draw_icon(canvas,target,12,12,18,"#c7aa72")
            self.assertEqual(canvas.create_line.call_count,len(paths))
