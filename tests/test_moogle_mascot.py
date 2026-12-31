import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from engine.moogle_mascot import MoogleMascot, MoogleDialogue, mascot_variant, TAG, DIALOGUE_TAG, KUPO_LINES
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

    def test_dialogue_occurs_and_disappears_without_repeat(self):
        with patch("engine.moogle_mascot.uniform",side_effect=lambda a,b:a), patch("engine.moogle_mascot.choice",side_effect=lambda items:items[0]):
            d=MoogleDialogue()
            self.assertIsNone(d.update(0))
            self.assertIsNone(d.update(4))
            first=d.update(5)
            self.assertIn(first,KUPO_LINES)
            self.assertEqual(d.update(6),first)
            self.assertIsNone(d.update(8))
            second=d.update(20)
            self.assertIn(second,KUPO_LINES)
            self.assertNotEqual(first,second)
            d.reset()
            self.assertIsNone(d.update(21))

    def test_dialogue_bubble_draw_and_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/"frames.json").write_text(json.dumps({"durations":[40,60]}))
            m=MoogleMascot(p,image_factory=Mock(return_value="image"))
            canvas=Mock()
            canvas.find_withtag.return_value=()
            canvas.bbox.return_value=(713,460,765,473)
            m.render(canvas,800,600,0)
            m.dialogue.next_at=1
            m.render(canvas,800,600,1)
            canvas.create_text.assert_called_once()
            self.assertIn(canvas.create_text.call_args.kwargs["text"],KUPO_LINES)
            canvas.create_rectangle.assert_called_once()
            canvas.create_polygon.assert_called_once()
            m.render(canvas,800,600,4)
            self.assertIsNone(m.dialogue_key)
            canvas.delete.assert_called_with(DIALOGUE_TAG)
            m.stop(canvas)
            self.assertIsNone(m.dialogue.next_at)
