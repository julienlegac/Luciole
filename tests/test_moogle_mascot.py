import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from engine.moogle_mascot import MoogleMascot, mascot_variant, TAG
from engine.moogle_mode import MoogleMode, KONAMI


class MoogleMascotTests(unittest.TestCase):
    def test_sizes_and_squish_timing(self):
        self.assertEqual(mascot_variant(300,300,.03),(48,"squash"))
        self.assertEqual(mascot_variant(800,600,.12),(72,"spring"))
        self.assertEqual(mascot_variant(1400,800,.3),(96,"normal"))

    def test_render_updates_frame_and_squash_and_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/"frames.json").write_text(json.dumps({"durations":[40,60,40]}))
            factory=Mock(return_value="image")
            m=MoogleMascot(p,image_factory=factory)
            canvas=Mock()
            canvas.find_withtag.return_value=()
            m.render(canvas,800,600,10.0)
            canvas.create_image.assert_called_once_with(785,559,image="image",anchor="se",tags=(TAG,))
            self.assertEqual(m.current,(72,"normal",0))
            canvas.find_withtag.return_value=(1,)
            m.render(canvas,800,600,10.05,10.02)
            self.assertEqual(m.current,(72,"squash",1))
            canvas.itemconfigure.assert_called()
            m.render(canvas,800,600,10.13,10.02)
            self.assertEqual(m.current,(72,"spring",2))
            m.stop(canvas)
            canvas.delete.assert_called_with(TAG)
            self.assertIsNone(m.started)

    def test_missing_optional_assets_are_silent(self):
        with tempfile.TemporaryDirectory() as tmp:
            m=MoogleMascot(Path(tmp),image_factory=Mock())
            m.render(Mock(),300,300,0)
            self.assertTrue(m.failed)

    def test_click_sets_squish_time_even_without_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            m=MoogleMode(Path(tmp)/"missing.wav",Mock())
            m.click()
            self.assertIsNone(m.last_click_at)
            for k in KONAMI:m.feed(k)
            self.assertIsNotNone(m.last_click_at)
            for k in KONAMI:m.feed(k)
            self.assertIsNone(m.last_click_at)
