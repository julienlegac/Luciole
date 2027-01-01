"""Regression tests for the fresh-identity requirement in the combat avatar."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import runpy
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

APP = runpy.run_path(str(Path(__file__).resolve().parents[1] / "Luciole.pyw"))


class AvatarInitializationTests(unittest.TestCase):
    def setUp(self):
        self.o = object.__new__(APP["Overlay"])
        self.o.canvas = Mock()
        self.o.avatar_gender = "m"
        self.o.combat_avatar_offset = 100
        self.avatar = APP["AvatarState"]()
        self.o.reader = SimpleNamespace(status="live", identity_confirmed=False,
                                        job_confirmed=False, avatar=self.avatar)

    def test_partial_identity_job_and_reconnect_never_draw_guessed_avatar(self):
        original = Mock()
        idle = Mock()
        with patch.dict(self.o.draw_combat_avatar.__func__.__globals__,
                        {"draw_avatar": original, "draw_waiting_sprite": idle}):
            for status, identity, job_confirmed, local, job in (
                ("live", False, False, "", 0),
                ("live", False, True, "10000000", 19),
                ("live", True, False, "10000000", 19),
                ("live", True, True, "10000000", 0),
                ("live", True, True, "", 19),
                ("connecting", True, True, "10000000", 19),
            ):
                self.o.reader.status = status
                self.o.reader.identity_confirmed = identity
                self.o.reader.job_confirmed = job_confirmed
                self.avatar.local, self.avatar.job = local, job
                self.assertFalse(self.o.combat_avatar_ready())
                self.assertEqual(self.o.combat_avatar_frame(1, 10), ("combat_wait", 1))
                for compact in (True, False):
                    idle.reset_mock()
                    self.o.draw_combat_avatar(10, compact, now=1)
                    idle.assert_called_once()
                    self.assertEqual(idle.call_args.kwargs["tag"], "avatar")
                    self.assertEqual(idle.call_args.args[1], 1)
                    self.assertLess(idle.call_args.args[2] + 64, 90 if not compact else 76)
            original.assert_not_called()

    def test_switch_to_real_job_and_back_on_identity_reset(self):
        self.avatar.local, self.avatar.job = "10000000", 19
        self.o.reader.identity_confirmed = self.o.reader.job_confirmed = True
        frame = self.o.combat_avatar_frame(1, 10)
        self.assertNotEqual(frame, ("combat_wait", 1))
        with patch.dict(self.o.draw_combat_avatar.__func__.__globals__,
                        {"draw_avatar": Mock(), "draw_waiting_sprite": Mock()}) as env:
            self.o.draw_combat_avatar(10, True, now=1)
            env["draw_avatar"].assert_called_once_with(self.o.canvas, self.avatar, 10, True,
                                                    offset_y=100, gender="m")
            env["draw_waiting_sprite"].assert_not_called()
            self.o.reader.job_confirmed = False
            self.assertEqual(self.o.combat_avatar_frame(1, 10), ("combat_wait", 1))
            self.o.draw_combat_avatar(10, False, now=1)
            env["draw_waiting_sprite"].assert_called_once()

    def test_animation_switches_from_wait_sprite_to_job_without_hiding_rankings(self):
        o=self.o;o.mode=0;o.W=286;o.H=280;o.show_avatar=True;o.minimized=False
        o.settings_open=False;o.history_open=False;o.waiting_token=None;o.avatar_frame=None
        o.scroll_sprite=Mock();o.animate_loaders=Mock()
        self.avatar.local, self.avatar.job = "10000000", 19
        with patch.dict(o.draw_combat_avatar.__func__.__globals__,
                        {"draw_avatar": Mock(), "draw_waiting_sprite": Mock()}) as env:
            o.animate_tick(1)
            env["draw_waiting_sprite"].assert_called_once()
            self.assertEqual(o.avatar_frame,("combat_wait",1))
            o.scroll_sprite.assert_called_once_with("avatar")
            o.reader.identity_confirmed=o.reader.job_confirmed=True
            o.animate_tick(1.1)
            env["draw_avatar"].assert_called_once()
            self.assertNotEqual(o.avatar_frame,("combat_wait",1))
            self.assertIsNone(o.waiting_token)
            self.assertEqual(o.scroll_sprite.call_count,2)

    def test_farm_stale_ledger_job_uses_waiting_and_verified_actual_job(self):
        o=self.o;o.mode=6;o.W=286;o.H=280;o.show_avatar=True;o.minimized=False
        o.settings_open=False;o.history_open=False;o.waiting_token=None;o.avatar_frame=None
        # Retained ledger/job filter must not masquerade as a current character.
        o.farm_job=16;o.farm_compare=None;o.recipe_open=False;o.farm_anim_start=0
        o.dashboard_active=True;o.dash_avatar_origin=(245,139)
        o.scroll_sprite=Mock();o.animate_loaders=Mock()
        self.avatar.local, self.avatar.job="10000000",16
        with patch.dict(o.draw_farm_avatar.__func__.__globals__,
                        {"avatar_sprite": Mock(return_value="real-art"), "draw_waiting_sprite": Mock()}) as env:
            o.animate_tick(1)
            env["draw_waiting_sprite"].assert_called_once_with(o.canvas,1,229,121,scale=1,tag="farm_avatar")
            env["avatar_sprite"].assert_not_called()
            self.assertEqual(o.avatar_frame,("farm_wait",1))
            o.reader.identity_confirmed=o.reader.job_confirmed=True
            self.avatar.job=17
            o.animate_tick(1.1)
            self.assertEqual(env["avatar_sprite"].call_args.args[1],APP["JOBS"][17])
            self.assertEqual(o.farm_job,16)
            self.assertEqual(o.avatar_frame[:2],("farm",17))
            self.avatar.job=19
            o.animate_tick(1.2)
            self.assertFalse(o.farm_avatar_visible())
            self.assertEqual(o.avatar_frame,("farm_hidden",))
            self.assertEqual(o.farm_job,16)

    def test_compact_farm_waiting_sprite_is_half_size_and_cached(self):
        c=Mock();art=Mock();art.subsample.return_value="small-transparent"
        func=APP["draw_waiting_sprite"]
        with patch.dict(func.__globals__, {"waiting_sprite": Mock(return_value=art)}):
            func(c,0,10,20,scale=1,tag="farm_avatar")
            func(c,0,11,21,scale=1,tag="farm_avatar")
        art.subsample.assert_called_once_with(2,2)
        c.create_image.assert_called_with(27,39,image="small-transparent",tags=("farm_avatar",))
        c.create_rectangle.assert_not_called()

    def test_waiting_sprite_supports_avatar_tag_without_background(self):
        c = Mock()
        func = APP["draw_waiting_sprite"]
        with patch.dict(func.__globals__, {"waiting_sprite": Mock(return_value="transparent")}):
            func(c, 0, 8, 100, tag="avatar")
        c.delete.assert_called_once_with("avatar")
        c.create_image.assert_called_once_with(40, 136, image="transparent", tags=("avatar",))
        c.create_rectangle.assert_not_called()


if __name__ == "__main__":
    unittest.main()
