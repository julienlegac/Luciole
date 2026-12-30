"""One-time setup tests; all network responses in these tests are fictional."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import gzip
import json
import hashlib
import sys
import tempfile
import zipfile
import unittest
from unittest.mock import patch, mock_open

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import setup_release as setup
import package_release as package
import check_python
import subprocess

class ReleaseSetupTests(unittest.TestCase):
    def test_compatible_python_probe(self):
        from collections import namedtuple
        Info=namedtuple("Info","major minor micro releaselevel serial")
        for minor in (13,14,15):
            self.assertTrue(check_python.supported(Info(3,minor,0,"final",0),64))
            self.assertFalse(check_python.supported(Info(3,minor,0,"final",0),32))
            self.assertFalse(check_python.supported(Info(3,minor,0,"beta",1),64))
        self.assertFalse(check_python.supported(Info(3,12,0,"final",0),64))
        script=Path(__file__).resolve().parents[1]/"scripts"/"check_python.py"
        result=subprocess.run([sys.executable,"-I","-B",str(script)],capture_output=True,text=True,check=True)
        self.assertEqual(Path(result.stdout.strip()).resolve(),Path(sys.executable).resolve())

    def test_prerequisite_installer_opt_in_contract(self):
        launcher=(Path(__file__).resolve().parents[1]/"scripts"/"Launcher.cs").read_text(encoding="utf-8")
        self.assertIn("install --id Python.Python.3.15 --exact --source winget --architecture x64 --scope user --installer-type burn --no-upgrade",launcher)
        self.assertIn("install --id Microsoft.DotNet.Runtime.10 --exact --source winget --architecture x64 --installer-type burn --no-upgrade",launcher)
        self.assertIn("MessageBoxButtons.YesNoCancel",launcher)
        self.assertIn("if (choice==DialogResult.Yes)",launcher)
        self.assertNotIn("--ignore-security-hash",launcher)
        self.assertNotIn("--accept-package-agreements",launcher)
        self.assertLess(launcher.index("if (checkOnly) return"),launcher.index("if (!python) OfferInstall"))
        self.assertIn("python = Run(app,\"Luciole.cmd --python-check\"",launcher)

    def test_invalid_catalogs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.assertFalse(setup.valid_catalogs(root))
            for name in setup.CATALOGS:
                value={"jobs":{"2":[16]}} if name=="item_jobs" else {"recipes":[[1]],"names":{"en":{"1":"Fixture"}}} if name=="recipes" else {"resources":[[16,1,1]],"names":{"en":{"1":"Fixture"}}} if name=="gatherables" else {"zones":{"1":"fixture"},"actions":{"1":"fixture"},"npc":{"1":"fixture"}} if name.startswith("game_names_") else {"1":"fixture"}
                with gzip.open(root/(name+".json.gz"),"wt",encoding="utf-8") as file:
                    json.dump(value,file)
            self.assertTrue(setup.valid_catalogs(root))
            (root/"actions.json.gz").write_bytes(b"bad")
            self.assertFalse(setup.valid_catalogs(root))

    def test_shortcut_uses_local_launcher_and_icon(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"Luciole.cmd").touch()
            (root/"collector").mkdir();(root/"collector"/"Luciole-blue.ico").touch()
            with patch.object(setup.subprocess,"run") as call:
                self.assertEqual(setup.create_shortcut(root),root.resolve()/"Luciole.lnk")
            args=call.call_args.args[0]
            self.assertIn("Luciole.cmd",args[-1])
            self.assertIn("Luciole-blue.ico",args[-1])
            self.assertIn("$link.Arguments=''",args[-1])
            self.assertNotIn("RunAs",args[-1])
            self.assertNotIn("Bypass",args[-1])
            self.assertEqual(call.call_args.kwargs["env"]["LUCIOLE_SHORTCUT_ROOT"],str(root.resolve()))

    def test_package_has_single_visible_launcher(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/"Luciole.cmd").touch();(root/"Setup.cmd").touch()
            collector=root/"collector";collector.mkdir()
            for filename in package.BINARIES:(collector/filename).touch()
            launcher=root/"Luciole.exe";launcher.write_bytes(b"MZ fixture")
            output=root/"preview.zip"
            package.pack_layout(output,"Release",["Luciole.cmd","Setup.cmd"],collector,launcher,root)
            with zipfile.ZipFile(output) as archive:
                names=archive.namelist()
                self.assertEqual({name.split("/")[1] for name in names},{"App","Luciole.exe"})
                self.assertIn("Release/App/Luciole.cmd",names)
                self.assertIn("Release/App/Setup.cmd",names)
                self.assertIn("Release/App/collector/bin/Deucalion.exe",names)
                self.assertFalse(any(name.endswith(".lnk") for name in names))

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
