"""One-time setup tests; all network responses in these tests are fictional."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import gzip
import json
import hashlib
import sys
import tempfile
import unittest
from unittest.mock import patch, mock_open

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import setup_release as setup

class ReleaseSetupTests(unittest.TestCase):
    def test_invalid_catalogs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.assertFalse(setup.valid_catalogs(root))
            for name in setup.CATALOGS:
                value={"jobs":{"2":[16]}} if name=="item_jobs" else {"zones":{"1":"fixture"},"actions":{"1":"fixture"},"npc":{"1":"fixture"}} if name.startswith("game_names_") else {"1":"fixture"}
                with gzip.open(root/(name+".json.gz"),"wt",encoding="utf-8") as file:
                    json.dump(value,file)
            self.assertTrue(setup.valid_catalogs(root))
            (root/"actions.json.gz").write_bytes(b"bad")
            self.assertFalse(setup.valid_catalogs(root))

    def test_checksum_rejects_bad_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"deucalion.dll"
            with patch.object(setup.urllib.request,"urlopen",mock_open(read_data=b"not the official DLL")):
                with self.assertRaises(ValueError):
                    setup.download_dll(path)
            self.assertFalse(path.exists())

    def test_valid_download_is_atomic(self):
        fixture=b"fictional binary"
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"deucalion.dll"
            with patch.object(setup,"SHA256",hashlib.sha256(fixture).hexdigest()), patch.object(setup.urllib.request,"urlopen",mock_open(read_data=fixture)):
                setup.download_dll(path)
                self.assertTrue(setup.valid_dll(path))
            self.assertFalse(path.with_suffix(".download").exists())

if __name__=="__main__":
    unittest.main()
