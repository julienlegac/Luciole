# SPDX-License-Identifier: GPL-3.0-only
import ctypes
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from engine import diagnostics

APP = runpy.run_path(str(Path(__file__).resolve().parents[1] / "Luciole.pyw"))


class OverlayLifecycleTests(unittest.TestCase):
    def overlay(self):
        return object.__new__(APP["Overlay"])

    def test_old_quit_binding_is_discarded(self):
        config = {"previous": [0x24, 1], "next": [0x22, 0], "toggle": [0x2d, 0], "quit": [0x23, 0]}
        self.assertEqual(APP["load_keybinds"](config), {"previous": (0x24, 1), "next": (0x22, 0), "toggle": (0x2d, 0)})
        config["quit"] = [0x2d, 0]
        self.assertEqual(APP["load_keybinds"](config)["toggle"], (0x2d, 0))
        self.assertNotIn("quit", APP["ACTION_NAMES"])
        self.assertFalse(self.overlay().assign("quit", 0x23, 0))

    def test_end_cannot_close_even_if_legacy_binding_remains(self):
        o = self.overlay()
        pressed = {0x23}
        o.u = SimpleNamespace(GetForegroundWindow=lambda: 1,
            GetWindowTextW=lambda w,b,n: setattr(b,"value","FINAL FANTASY XIV"),
            GetAsyncKeyState=lambda k: 0x8000 if k in pressed else 0)
        o.window_return=SimpleNamespace(identity=Mock(matches=Mock(return_value=True)))
        o.recipe_editing = False; o.edit=True; o.hwnd=2; o.settings_open=False
        o.bindings = dict(APP["DEFAULT_KEYS"], quit=(0x23,0)); o.hotkeys={}
        o.quit_app=Mock(); o.toggle_minimize=Mock()
        self.assertTrue(o.keys()); o.quit_app.assert_not_called()
        o.settings_open=True; o.capture=None
        self.assertTrue(o.keys()); o.quit_app.assert_not_called()
        pressed.clear(); o.keys(); pressed.add(0x2d)
        self.assertTrue(o.keys()); o.toggle_minimize.assert_called_once()

    def test_cross_alt_f4_close_even_when_saving_fails(self):
        for method in (lambda o:o.window_action("close"), lambda o:o.close_shortcut()):
            o=self.overlay(); o.root=Mock(); o.farm=Mock(); o.farm_poll=Mock(side_effect=RuntimeError("private payload")); o.save=Mock()
            method(o); self.assertTrue(o.closing); o.root.destroy.assert_called_once(); o.save.assert_called_once(); o.farm.save.assert_called_once()
            method(o); o.root.destroy.assert_called_once()

    def test_tick_recovers_after_poll_and_animation_failures(self):
        o=self.overlay(); o.root=Mock(); o.preview=False; o.closing=False
        o.keys=Mock(); o.reader=Mock(); o.farm_poll=Mock(side_effect=[RuntimeError("private"),None]); o.icons=Mock(); o.icons.poll.return_value=False
        o.mode=6; o.waiting_token=None; o.nextread=0; o.nextdraw=0; o.minimized=False
        o.drag=o.opacity_drag=o.scroll_drag=o.role_drag=False
        o.draw=Mock(); o.animate_tick=Mock(side_effect=[ValueError("private"),None]); o.position=Mock()
        o.tick(); o.position.assert_called_once(); o.draw.assert_called_once(); o.root.after.assert_called_once_with(65,o.tick)
        o.nextread=o.nextdraw=0; o.tick(); self.assertEqual(o.farm_poll.call_count,2); self.assertEqual(o.position.call_count,2); self.assertEqual(o.root.after.call_count,2)
        o.closing=True; o.tick(); self.assertEqual(o.root.after.call_count,2)

    def test_local_diagnostics_omit_messages_and_bound_size(self):
        with tempfile.TemporaryDirectory() as td, patch.object(diagnostics,"_path",Path(td)/"Luciole.overlay.log"), patch.object(diagnostics,"_last_error",{}), patch.object(diagnostics,"MAX_BYTES",512):
            try: raise ValueError("private player name and game payload")
            except ValueError as exc:
                diagnostics.error("draw",type(exc),exc.__traceback__)
                diagnostics.error("draw",type(exc),exc.__traceback__)
            log=diagnostics._path.read_text(encoding="utf-8")
            self.assertIn("error draw ValueError",log); self.assertNotIn("private",log); self.assertEqual(log.count("error draw"),1)
            for i in range(80):diagnostics.event("lifecycle test "+str(i))
            self.assertLessEqual(diagnostics._path.stat().st_size,512)
            self.assertLessEqual(diagnostics._path.with_suffix(".log.1").stat().st_size,512)


if __name__ == "__main__": unittest.main()
