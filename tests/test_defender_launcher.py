"""Test the launcher's read-only diagnosis, never interacting with the game."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
class DefenderLauncherTests(unittest.TestCase):
    def test_defender_launch_contract(self):
        text=(ROOT/"scripts"/"Launcher.cs").read_text(encoding="utf-8-sig")
        section=text.split("internal static class DefenderCompatibility",1)[1].split("internal sealed class DefenderDialog",1)[0]
        self.assertIn("OpenSubKey(path,false)",section)
        self.assertIn("EventID=1123",section)
        self.assertNotIn("SetValue(",section)
        self.assertNotIn("CreateSubKey(",section)
        self.assertNotIn("Set-MpPreference",section)
        self.assertNotIn("Add-MpPreference",section)
        self.assertNotIn("Process.Start(",section)
        self.assertIn('if(!DefenderCompatibility.MayLaunch(InspectDefender()',text)
        launch=text.split("private void StartLuciole()",1)[1]
        self.assertLess(launch.index("MayLaunch("),launch.index('Launcher.Run(app,"Luciole.cmd",false)'))
        self.assertIn("defender.Click+=(s,e)=>ShowDefenderDiagnosis()",text)
        self.assertIn("new DefenderDialog(InspectDefender(),fr,false)",text)
        self.assertIn("windowsSecurity.LinkClicked",text)
        self.assertIn("ms-settings:windowsdefender",text)
        self.assertIn("https://learn.microsoft.com/en-us/defender-endpoint/controlled-folder-access-overview",text)

    @unittest.skipUnless(os.name=="nt","Native launcher requires Windows")
    def test_native_defender_logic(self):
        compiler=Path(os.environ["WINDIR"])/"Microsoft.NET"/"Framework64"/"v4.0.30319"/"csc.exe"
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"DefenderTests.exe"
            subprocess.run([str(compiler),"/nologo","/target:exe","/platform:x64","/main:LauncherDefenderTests",
                "/reference:System.Windows.Forms.dll","/reference:System.Drawing.dll","/reference:System.Web.Extensions.dll",
                "/out:"+str(out),str(ROOT/"scripts"/"Launcher.cs"),str(ROOT/"tests"/"LauncherDefenderTests.cs")],check=True)
            result=subprocess.run([str(out)],capture_output=True,text=True,check=True)
            self.assertIn("Defender compatibility synthetic tests passed.",result.stdout)

if __name__=="__main__":unittest.main()
