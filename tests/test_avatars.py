"""Validate the bundled avatar art without requiring a GUI."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import struct
import zipfile
import unittest
from engine import avatars, decoder

class AvatarTests(unittest.TestCase):
    def test_complete_pairs_and_atlas_dimensions(self):
        manifest=avatars.MANIFEST
        self.assertEqual(set(manifest["jobs"]),{f"{code}_{gender}" for code in decoder.JOBS.values() for gender in ("m","f")})
        self.assertEqual(len(manifest["jobs"]),84)
        self.assertEqual(len(manifest["frames"]),7)
        with zipfile.ZipFile(avatars.ROOT/"sprites.pak") as z:
            expected={f"{size}/{job}/{frame}.png" for size in manifest["sizes"] for job in manifest["jobs"] for frame in manifest["frames"]}
            self.assertEqual(set(z.namelist()),expected)
            self.assertIsNone(z.testzip())
            for name in expected:
                data=z.read(name)
                self.assertEqual(data[:8],b"\x89PNG\r\n\x1a\n")
                size=int(name.split("/")[0])
                self.assertEqual(struct.unpack(">II",data[16:24]),(size,size))
    def test_live_animation_poses(self):
        self.assertEqual(avatars.combat_pose("ko",0,10),"ko")
        self.assertEqual(avatars.combat_pose("attack",.1,10),"attack")
        self.assertEqual(avatars.combat_pose("hit",.1,10),"hit")
        self.assertEqual(avatars.combat_pose("heal",0,10),"heal")
        self.assertEqual(avatars.farm_pose(.05,10),"work")
        self.assertEqual(avatars.farm_pose(2,10),"idle")
