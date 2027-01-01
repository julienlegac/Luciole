"""Foreground title lookalikes must never receive FFXIV window privileges."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call
from engine.focus_return import WindowIdentity
from engine.professions_dashboard import draw_close_glyph

APP=runpy.run_path(str(Path(__file__).resolve().parents[1]/"Luciole.pyw"))


class WindowIdentityTests(unittest.TestCase):
    def setUp(self):
        self.u,self.k=Mock(),Mock();self.now=0
        self.windows={10:("FINAL FANTASY XIV",100,11),20:("FINAL FANTASY XIV - Chrome",200,21),30:("Other app",300,31)}
        self.paths={100:r"C:\Games\ffxiv_dx11.exe",200:r"C:\Chrome\chrome.exe",300:r"C:\Apps\other.exe"}
        self.u.IsWindow.side_effect=lambda h:h in self.windows
        self.u.IsWindowVisible.side_effect=lambda h:h in self.windows
        def title(h,b,n):
            b.value=self.windows[h][0];return len(b.value)
        self.u.GetWindowTextW.side_effect=title
        def proc(h,p):
            _,pid,tid=self.windows[h];p._obj.value=pid;return tid
        self.u.GetWindowThreadProcessId.side_effect=proc
        self.k.OpenProcess.side_effect=lambda access,inherit,pid:pid if pid in self.paths else 0
        def filename(handle,flags,b,n):
            b.value=self.paths[handle];return 1
        self.k.QueryFullProcessImageNameW.side_effect=filename
        self.identity=WindowIdentity(self.u,self.k,clock=lambda:self.now)

    def test_title_lookalike_proof_cached_and_revalidated(self):
        self.assertTrue(self.identity.matches(10))
        self.assertFalse(self.identity.matches(20))
        self.assertFalse(self.identity.matches(30))
        for _ in range(10):
            self.assertTrue(self.identity.matches(10))
            self.assertFalse(self.identity.matches(20))
        self.assertEqual(self.k.OpenProcess.call_count,2)
        self.now=1.1
        self.assertTrue(self.identity.matches(10))
        self.assertEqual(self.k.OpenProcess.call_count,3)
        self.assertEqual(self.k.CloseHandle.call_count,3)
        # Same HWND now belongs to a different process while the TTL is fresh.
        self.windows[10]=("FINAL FANTASY XIV - Chrome",200,22)
        self.assertFalse(self.identity.matches(10))
        self.assertEqual(self.k.OpenProcess.call_count,4)
        del self.windows[10]
        self.assertFalse(self.identity.matches(10))
        self.assertNotIn(10,self.identity.cache)
        # Same native identifiers after a witnessed disappearance are checked anew.
        self.windows[10]=("FINAL FANTASY XIV",100,11)
        self.assertTrue(self.identity.matches(10))
        self.assertEqual(self.k.OpenProcess.call_count,5)

    def test_process_query_race_fails_closed(self):
        def filename(handle,flags,b,n):
            b.value=self.paths[handle];self.windows[10]=("FINAL FANTASY XIV - Chrome",200,21);return 1
        self.k.QueryFullProcessImageNameW.side_effect=filename
        self.assertFalse(self.identity.matches(10))
        self.assertNotIn(10,self.identity.cache)

    def overlay(self):
        o=object.__new__(APP["Overlay"]);o.u=self.u;o.window_return=SimpleNamespace(identity=self.identity)
        o.hwnd=40;o.game_hwnd=None;o.edit=True;o.recipe_editing=False;o.settings_open=False
        o.bindings=dict(APP["DEFAULT_KEYS"]);o.hotkeys={};o.cycle=Mock();o.toggle_minimize=Mock()
        pressed={0x2d};self.u.GetAsyncKeyState.side_effect=lambda key:0x8000 if key in pressed else 0
        o.sync_native_minimize=Mock();o.minimized=o.maximized=False;o.enabled=o.visible=True
        o.W,o.H=400,500;o.offset=o.desktop_pos=(40,40);o.drag=None
        o.monitor_area=lambda work:(0,0,1920,1080);o.apply_geometry=Mock()
        return o,pressed

    def test_only_real_game_is_topmost_and_accepts_shortcuts(self):
        o,pressed=self.overlay()
        self.u.GetForegroundWindow.return_value=20
        o.position();self.assertFalse(o.topmost_requested);self.assertIsNone(o.game_hwnd)
        o.keys();self.u.GetAsyncKeyState.assert_not_called();o.toggle_minimize.assert_not_called()
        self.u.GetForegroundWindow.return_value=10
        o.position();self.assertTrue(o.topmost_requested);self.assertEqual(o.game_hwnd,10)
        pressed.clear();o.keys();pressed.add(0x2d);o.keys();o.toggle_minimize.assert_called_once()
        self.u.GetForegroundWindow.return_value=20
        o.position();self.assertFalse(o.topmost_requested)
        self.u.GetForegroundWindow.return_value=40
        o.position();self.assertTrue(o.topmost_requested)
        del self.windows[10]
        o.position();self.assertFalse(o.topmost_requested);self.assertIsNone(o.game_hwnd)
        # Native overlay controls still work independently of game availability.
        pressed.clear();o.keys();pressed.add(0x2d);o.keys();self.assertEqual(o.toggle_minimize.call_count,2)
        self.u.SetForegroundWindow.assert_not_called()

    def test_close_glyph_equal_centered_diagonals_both_layouts(self):
        c=Mock();draw_close_glyph(c,110,21,"#ffffff")
        self.assertEqual(c.create_line.call_args_list,[
            call(106,17,114,25,fill="#ffffff",width=2,capstyle="round"),
            call(106,25,114,17,fill="#ffffff",width=2,capstyle="round")])
        o=object.__new__(APP["Overlay"]);o.canvas=Mock();o.W=300;o.window_boxes=[];o.maximized=False
        o.dash_window_controls()
        self.assertEqual(o.window_boxes[0],("close",270,7,294,35))
        calls=o.canvas.create_line.call_args_list[:2]
        self.assertEqual([x.args for x in calls],[(278,17,286,25),(278,25,286,17)])
        self.assertEqual(calls[0].kwargs,calls[1].kwargs)
        o.canvas.reset_mock();o.history_open=o.settings_open=False;o.surface=Mock()
        o.draw_window_buttons(300)
        self.assertEqual(o.window_boxes[0],("close",270,7,294,35))
        self.assertEqual([x.args for x in o.canvas.create_line.call_args_list[:2]],[(278,17,286,25),(278,25,286,17)])


if __name__=="__main__":
    unittest.main()
