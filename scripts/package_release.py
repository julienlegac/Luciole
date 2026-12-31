"""Pack a clean source revision plus the project's built Windows collector."""
# SPDX-License-Identifier: GPL-3.0-only
from __future__ import annotations

import argparse
import hashlib
import os
import tempfile
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BINARIES = ("Deucalion.exe", "Deucalion.dll",
            "Deucalion.deps.json", "Deucalion.runtimeconfig.json")
def build_launcher(output: Path, root: Path = ROOT):
    """Compile the transparent, non-elevated launcher with the embedded logo."""
    compiler=Path(os.environ.get("WINDIR",r"C:\Windows"))/"Microsoft.NET"/"Framework64"/"v4.0.30319"/"csc.exe"
    if not compiler.is_file():
        raise SystemExit("Windows .NET Framework C# compiler required to build the launcher.")
    subprocess.run([str(compiler),"/nologo","/target:winexe","/platform:x64",
                    "/reference:System.Windows.Forms.dll","/reference:System.Drawing.dll","/reference:System.Web.Extensions.dll",f"/win32icon:{root/'collector'/'Luciole-blue.ico'}",
                    f"/out:{output}",str(root/"scripts"/"Launcher.cs")],check=True)
    if not output.read_bytes().startswith(b"MZ"):
        raise ValueError("Invalid launcher executable")


def pack_layout(output: Path, name: str, paths, collector: Path, launcher: Path, root: Path = ROOT):
    """One visible launcher plus one App folder. No machine-specific .lnk."""
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=8) as archive:
        archive.write(launcher,f"{name}/Luciole.exe")
        for path in paths:
            archive.write(root/path,f"{name}/App/{path}")
        for filename in BINARIES:
            archive.write(collector/filename,f"{name}/App/collector/bin/{filename}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collector", type=Path, default=ROOT / "collector" / "bin")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    version = (ROOT / "VERSION").read_text().strip()
    if subprocess.check_output(["git","status","--porcelain"],cwd=ROOT).strip():
        raise SystemExit("Commit changes before packaging.")
    tracked = subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode().split("\0")
    paths = [p for p in tracked if p]
    forbidden = (".bak",".log",".jsonl",".sqlite",".sqlite3",".db",".pcap",".pcapng",".lnk",".exe",".dll",".pdb",".zip",".gz")
    if any(p.lower().endswith(forbidden) or "/bin/" in p or "/obj/" in p or ".partial.json" in p or ".repair.json" in p for p in paths):
        raise SystemExit("Unsafe or generated file tracked; stop packaging.")
    args.output.mkdir(parents=True,exist_ok=True)
    name = f"Luciole-{version}-Windows-x64"
    output = args.output / (name+".zip")
    for filename in BINARIES:
        if not (args.collector / filename).is_file():
            raise SystemExit(f"Collector output missing: {filename}")
    if not (args.collector / BINARIES[0]).read_bytes().startswith(b"MZ"):
        raise SystemExit("Collector is not a Windows executable.")
    with tempfile.TemporaryDirectory(prefix="Luciole-launcher-") as tmp:
        launcher=Path(tmp)/"Luciole.exe"
        build_launcher(launcher)
        pack_layout(output,name,paths,args.collector,launcher)
    checksum=hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix(".zip.sha256").write_text(f"{checksum}  {output.name}\n",encoding="ascii")
    print(f"{output}: {output.stat().st_size} bytes, SHA-256 {checksum}")

if __name__=="__main__":
    main()
