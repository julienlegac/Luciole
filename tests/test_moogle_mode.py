import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from types import SimpleNamespace
import runpy

from engine.moogle_mode import KONAMI, MoogleMode

APP=runpy.run_path(str(Path(__file__).resolve().parents[1]/"Luciole.pyw"))


class MoogleModeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"moogle.wav"
        self.path.touch()
        self.player=Mock(SND_FILENAME=1,SND_ASYNC=2,SND_NODEFAULT=4)
        self.mode=MoogleMode(self.path,self.player)

    def toggle(self):
        for key in KONAMI[:-1]:
            self.assertFalse(self.mode.feed(key.upper()))
        self.assertTrue(self.mode.feed(KONAMI[-1].upper()))

    def test_exact_code_toggles_and_clicks_only_while_active(self):
        self.mode.click()
        self.player.PlaySound.assert_not_called()
        self.toggle()
        self.assertTrue(self.mode.enabled)
        self.player.PlaySound.assert_called_once_with(str(self.path),7)
        self.mode.click()
        self.assertEqual(self.player.PlaySound.call_count,2)
        self.toggle()
        self.assertFalse(self.mode.enabled)
        self.player.PlaySound.assert_called_with(None,0)
        self.mode.click()
        self.assertEqual(self.player.PlaySound.call_count,3)
        self.assertFalse(MoogleMode(self.path,self.player).enabled)

    def test_random_variants_avoid_consecutive_repeats(self):
        sounds=[self.path]+[self.path.with_name(f"moogle-{n}.wav") for n in range(2,6)]
        for sound in sounds:
            sound.touch()
        with patch("engine.moogle_mode.choice", side_effect=lambda pool: pool[-1]) as pick:
            self.toggle()
            self.assertEqual(pick.call_args.args[0],sounds)
            self.assertEqual(self.mode.last_sound,sounds[-1])
            self.mode.click()
            self.assertNotIn(sounds[-1],pick.call_args.args[0])
            self.assertEqual(self.mode.last_sound,sounds[-2])
        for sound in sounds[:-1]:
            sound.unlink()
        self.mode.click()
        self.mode.click()
        self.assertEqual(self.mode.last_sound,sounds[-1])
        self.assertEqual(self.player.PlaySound.call_args.args[0],str(sounds[-1]))

    def test_wrong_code_and_focus_reset(self):
        for key in KONAMI[:-1]+("x",):
            self.assertFalse(self.mode.feed(key))
        for key in KONAMI[:5]:
            self.mode.feed(key)
        self.mode.reset_keys()
        for key in KONAMI[5:]:
            self.assertFalse(self.mode.feed(key))
        self.assertFalse(self.mode.enabled)

    def test_absent_or_invalid_sound_does_not_break_ui(self):
        self.path.unlink()
        self.toggle()
        self.mode.click()
        self.player.PlaySound.assert_not_called()
        self.path.touch()
        self.player.PlaySound.side_effect=RuntimeError("invalid WAV")
        self.mode.click()
        self.toggle()
        self.assertFalse(self.mode.enabled)

    def test_overlay_key_ignores_text_and_shortcut_capture(self):
        overlay=object.__new__(APP["Overlay"])
        overlay.moogle_mode=self.mode
        overlay.root=object();overlay.canvas=object()
        overlay.recipe_editing=False;overlay.tool_editing=False
        overlay.capture=None
        def enter(widget,state=0):
            for key in KONAMI:
                overlay.moogle_key(SimpleNamespace(widget=widget,keysym=key,state=state))
        enter(object())
        self.assertFalse(self.mode.enabled)
        overlay.capture="test"
        enter(overlay.canvas)
        self.assertFalse(self.mode.enabled)
        overlay.capture=None
        enter(overlay.canvas,4)
        self.assertFalse(self.mode.enabled)
        enter(overlay.canvas)
        self.assertTrue(self.mode.enabled)

    def test_physical_press_repeat_keypad_and_caps_lock(self):
        keys=("KP_Up","KP_Up","KP_Down","KP_Down","KP_Left","KP_Right","KP_Left","KP_Right","B","A")
        codes=(38,38,40,40,37,39,37,39,66,65)
        for key,code in zip(keys,codes):
            self.mode.feed_press(key,code)
            self.mode.feed_press(key,code)  # held-key repeat on Windows
            self.mode.release(code)
        self.assertTrue(self.mode.enabled)
        for key,code in zip(keys,codes):
            self.mode.feed_press(key,code)
            self.mode.release(code)
        self.assertFalse(self.mode.enabled)

    def test_focus_repair_only_on_own_foreground_without_text_input(self):
        o=object.__new__(APP["Overlay"]); o.preview=False; o.closing=False; o.minimized=False
        o.recipe_editing=False; o.tool_editing=False; o.capture=None; o.hwnd=42
        o.root=Mock(); o.canvas=Mock(); o.root.grab_current.return_value=None; o.root.focus_get.return_value=None
        o.u=Mock(); o.u.GetForegroundWindow.return_value=7
        o.ensure_overlay_keyboard_focus(); o.canvas.focus_set.assert_not_called()
        o.u.GetForegroundWindow.return_value=42; o.ensure_overlay_keyboard_focus(); o.canvas.focus_set.assert_called_once()
        o.root.focus_get.return_value=object(); o.ensure_overlay_keyboard_focus(); o.canvas.focus_set.assert_called_once()
        o.root.focus_get.return_value=None; o.recipe_editing=True; o.ensure_overlay_keyboard_focus(); o.canvas.focus_set.assert_called_once()
        o.recipe_editing=False; o.root.grab_current.return_value=object(); o.ensure_overlay_keyboard_focus(); o.canvas.focus_set.assert_called_once()

    def test_native_command_runs_even_if_sound_disabled(self):
        overlay=object.__new__(APP["Overlay"])
        overlay.moogle_mode=self.mode
        callback=Mock(return_value=42)
        self.assertEqual(overlay.moogle_command(callback)(),42)
        callback.assert_called_once()
        self.player.PlaySound.assert_not_called()
        self.toggle()
        overlay.moogle_command(callback)()
        self.assertEqual(self.player.PlaySound.call_count,2)


if __name__=="__main__":
    unittest.main()
