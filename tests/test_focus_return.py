# SPDX-License-Identifier: GPL-3.0-only
import ctypes
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from engine.focus_return import LeftStick, WindowReturn, movement_key, is_ffxiv_window, focus_options, focus_allowed, unique_ffxiv_window, FOCUS_SETTINGS_VERSION


APP = runpy.run_path(str(Path(__file__).resolve().parents[1] / "Luciole.pyw"))


class FocusReturnTests(unittest.TestCase):
    def test_both_keyboard_layouts_and_exclusions(self):
        for key in "zqsdwasdZQSDWASD":
            self.assertTrue(movement_key(key))
        for key in ("End", "Return", "Up", "f", ""):
            self.assertFalse(movement_key(key))
        self.assertFalse(movement_key("z", 4))
        self.assertFalse(movement_key("w", 0x20000))
        self.assertFalse(movement_key("a", bindings=[(65, 0)]))

    def test_old_preferences_and_saved_options(self):
        self.assertEqual(focus_options({"keybinds": {"quit": [35, 0]}}), (True, True))
        self.assertEqual(focus_options({}), (True, True))
        self.assertEqual(focus_options({"return_keyboard": True, "return_controller": False}), (True, True))
        self.assertEqual(focus_options({"return_keyboard": False, "return_controller": False}), (True, True))
        marked = {"focus_settings_version": FOCUS_SETTINGS_VERSION}
        self.assertEqual(focus_options(dict(marked, return_keyboard=False, return_controller=True)), (False, True))
        self.assertEqual(focus_options(dict(marked, return_keyboard=True, return_controller=False)), (True, False))
        self.assertEqual(focus_options(dict(marked, return_keyboard=False, return_controller=False)), (False, False))
        self.assertEqual(focus_options(dict(marked, return_keyboard=0, return_controller="yes")), (True, True))

    def test_only_root_or_canvas_and_no_edit_capture_drag(self):
        root, canvas, entry, dialog = object(), object(), object(), object()
        self.assertTrue(focus_allowed(root, root, canvas))
        self.assertTrue(focus_allowed(canvas, root, canvas))
        for widget in (entry, dialog, None):
            self.assertFalse(focus_allowed(widget, root, canvas))
        for reason in ("editing", "capture", "dragging"):
            self.assertFalse(focus_allowed(canvas, root, canvas, **{reason: True}))

    def test_controller_neutral_edge_and_inactive_no_poll(self):
        sample = Mock(return_value=None)
        stick = LeftStick(sample)
        self.assertFalse(stick.poll(False))
        sample.assert_not_called()
        sample.side_effect = lambda i: (20000, 0) if i == 0 else None
        self.assertFalse(stick.poll(True))  # already held
        sample.side_effect = lambda i: (500, 300) if i == 0 else None
        self.assertFalse(stick.poll(True))
        sample.side_effect = lambda i: (18000, 1000) if i == 0 else None
        self.assertTrue(stick.poll(True))
        self.assertFalse(stick.poll(True))
        stick.poll(False)
        self.assertFalse(stick.poll(True))

    def test_request_denied_stale_or_unfocused(self):
        u, k = Mock(), Mock()
        action = WindowReturn(u, k)
        u.GetForegroundWindow.return_value = 10
        with patch("engine.focus_return.is_ffxiv_window", return_value=True) as valid:
            self.assertFalse(action.request(11, 20))
            valid.assert_not_called()
            self.assertFalse(action.request(10, 10))
            u.IsIconic.return_value = True
            self.assertFalse(action.request(10, 20))
            u.SetForegroundWindow.assert_not_called()
            u.IsIconic.return_value = False
            u.SetForegroundWindow.return_value = 0
            self.assertFalse(action.request(10, 20))
            u.SetForegroundWindow.return_value = 1
            self.assertTrue(action.request(10, 20))
        with patch("engine.focus_return.is_ffxiv_window", return_value=False), patch("engine.focus_return.unique_ffxiv_window", return_value=None):
            u.SetForegroundWindow.reset_mock()
            self.assertFalse(action.request(10, 20))
            u.SetForegroundWindow.assert_not_called()

    def test_one_verified_window_only_fallback(self):
        u, k = Mock(), Mock()
        def visit_list(callback, _):
            for hwnd in (10, 20, 30): callback(hwnd, 0)
            return True
        u.EnumWindows.side_effect = visit_list
        with patch("engine.focus_return.is_ffxiv_window", side_effect=lambda u,k,h: h==20):
            self.assertEqual(unique_ffxiv_window(u,k),20)
        with patch("engine.focus_return.is_ffxiv_window", side_effect=lambda u,k,h: h in (20,30)):
            self.assertIsNone(unique_ffxiv_window(u,k))
        action=WindowReturn(u,k);u.GetForegroundWindow.return_value=10
        u.IsIconic.return_value=False;u.SetForegroundWindow.return_value=True
        with patch("engine.focus_return.is_ffxiv_window", side_effect=lambda u,k,h: h==20):
            self.assertTrue(action.request(10,None))
            u.SetForegroundWindow.assert_called_once_with(20)

    def test_real_overlay_moogle_and_entry_guards(self):
        from engine.moogle_mode import KONAMI, MoogleMode
        o=object.__new__(APP["Overlay"]);o.root=Mock();o.canvas=object()
        o.root.grab_current.return_value=None
        o.window_return=Mock();o.window_return.keyboard.return_value=True
        o.moogle_mode=MoogleMode(player=SimpleNamespace(SND_FILENAME=1,SND_ASYNC=2,SND_NODEFAULT=4,PlaySound=Mock()))
        o.recipe_editing=o.tool_editing=False;o.capture=None
        o.return_keyboard=True;o.bindings={};o.hwnd=10;o.game_hwnd=20
        def enter(key, widget=None):
            e=SimpleNamespace(widget=o.canvas if widget is None else widget,keysym=key,state=0)
            if o.moogle_key(e)!="break":o.return_key(e)
        for key in KONAMI:enter(key)
        self.assertTrue(o.moogle_mode.enabled)
        # Last A of the complete Konami code must not return focus.
        self.assertFalse(any(c.args[0]=="a" for c in o.window_return.keyboard.call_args_list))
        o.window_return.keyboard.reset_mock()
        enter("z",object());o.window_return.keyboard.assert_not_called()
        o.capture="previous";enter("z");o.window_return.keyboard.assert_not_called()
        o.capture=None;o.recipe_editing=True;enter("z");o.window_return.keyboard.assert_not_called()
        o.recipe_editing=False;enter("z")
        self.assertEqual(o.window_return.keyboard.call_count,1)
        self.assertEqual(o.window_return.keyboard.call_args.args[0],"z")
    def test_keyboard_repeats_and_inactive(self):
        action = WindowReturn(Mock(), Mock())
        action.request = Mock(return_value=True)
        self.assertFalse(action.keyboard("z", 0, (), False, 10, 20))
        self.assertTrue(action.keyboard("z", 0, (), True, 10, 20))
        self.assertFalse(action.keyboard("z", 0, (), True, 10, 20))
        action.release("z")
        self.assertTrue(action.keyboard("z", 0, (), True, 10, 20))
        action.reset()
        self.assertTrue(action.keyboard("z", 0, (), True, 10, 20))
        self.assertEqual(action.request.call_count, 3)

    def test_executable_verification_blocks_title_lookalike(self):
        u, k = Mock(), Mock()
        u.IsWindow.return_value = u.IsWindowVisible.return_value = 1
        def title(_hwnd, buf, _n):
            buf.value = "FINAL FANTASY XIV"
            return len(buf.value)
        u.GetWindowTextW.side_effect = title
        def proc(_hwnd, pointer):
            pointer._obj.value = 123
            return 1
        u.GetWindowThreadProcessId.side_effect = proc
        k.OpenProcess.return_value = 123
        def filename(_handle, _flags, buf, _size):
            buf.value = r"C:\Games\ffxiv_dx11.exe"
            return 1
        k.QueryFullProcessImageNameW.side_effect = filename
        self.assertTrue(is_ffxiv_window(u, k, 20))
        k.CloseHandle.assert_called_once_with(123)
        def wrong(_handle, _flags, buf, _size):
            buf.value = r"C:\Program Files\Browser.exe"
            return 1
        k.QueryFullProcessImageNameW.side_effect = wrong
        self.assertFalse(is_ffxiv_window(u, k, 20))
        u.IsWindow.return_value = 0
        self.assertFalse(is_ffxiv_window(u, k, 20))


if __name__ == "__main__":
    unittest.main()
