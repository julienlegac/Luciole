"""One-time, opt-in preparation of the Windows release. No game is launched."""
# SPDX-License-Identifier: GPL-3.0-only
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path
import sys
import os
import subprocess
import urllib.request

from build_catalogs import DATA_REF, build, build_duties, build_recipes, build_gatherables

ROOT = Path(__file__).resolve().parents[1]
COLLECTOR = ROOT / "collector" / "bin"
DLL = COLLECTOR / "deucalion-1.5.1.dll"
URL = "https://github.com/ff14wed/deucalion/releases/download/1.5.1/deucalion.dll"
SHA256 = "4ac5d10790baa319027108cb1aecfa74c4f8d0423464a31642b186fe507ca9b8"
CATALOGS = ("actions", "item_jobs", "collectable_ids", "zones", "monsters",
            "game_names_en", "game_names_fr", "game_names_de", "game_names_ja", "duties", "recipes", "gatherables")

def valid_dll(path: Path = DLL) -> bool:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest() == SHA256
    except OSError:
        return False

def valid_catalogs(root: Path = ROOT / "engine", names=CATALOGS) -> bool:
    try:
        for name in names:
            with gzip.open(root / (name + ".json.gz"), "rt", encoding="utf-8") as handle:
                value = json.load(handle)
            if not isinstance(value, (dict, list)) or not value:
                return False
            if name == "item_jobs" and (not isinstance(value, dict) or not value.get("jobs")):
                return False
            if name == "gatherables" and (not isinstance(value,dict) or not value.get("resources") or not value.get("names")):
                return False
            if name == "recipes" and (not isinstance(value,dict) or not value.get("recipes") or not value.get("names")):
                return False
            if name.startswith("game_names_") and (not isinstance(value, dict) or not all(value.get(k) for k in ("zones", "actions", "npc"))):
                return False
        return True
    except (OSError, ValueError, TypeError):
        return False

def download_dll(path: Path = DLL) -> None:
    req = urllib.request.Request(URL, headers={"User-Agent": "Luciole-setup/1.0"})
    with urllib.request.urlopen(req, timeout=60) as response:
        data = response.read(16 * 1024 * 1024 + 1)
    if len(data) > 16 * 1024 * 1024 or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Deucalion checksum mismatch. No file was installed.")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".download")
    temp.write_bytes(data)
    temp.replace(path)

def create_shortcut(root: Path = ROOT) -> Path:
    """Create on the user's own Windows installation, never bundle a path from another PC."""
    root=root.resolve()
    target=root/"Luciole.cmd";icon=root/"collector"/"Luciole-blue.ico"
    if not target.is_file() or not icon.is_file():
        raise FileNotFoundError("Luciole launcher or icon missing")
    env=dict(os.environ,LUCIOLE_SHORTCUT_ROOT=str(root))
    command=(
        "$ErrorActionPreference='Stop'; "
        "$root=$env:LUCIOLE_SHORTCUT_ROOT; "
        "$shell=New-Object -ComObject WScript.Shell; "
        "$link=$shell.CreateShortcut((Join-Path $root 'Luciole.lnk')); "
        "$link.TargetPath=(Join-Path $root 'Luciole.cmd'); "
        "$link.WorkingDirectory=$root; "
        "$link.IconLocation=(Join-Path $root 'collector/Luciole-blue.ico')+',0'; "
        "$link.Description='Luciole - FFXIV Meter'; "
        "$link.Arguments=''; $link.Save()"
    )
    subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",command],
                   env=env,check=True)
    return root/"Luciole.lnk"


def main() -> int:
    if "--shortcut" in sys.argv:
        try:
            print("Created:",create_shortcut())
            return 0
        except (OSError,subprocess.CalledProcessError) as error:
            print("Shortcut creation failed:",error)
            return 1
    if "--check" in sys.argv:
        return 0 if valid_dll() and valid_catalogs() and (COLLECTOR / "Deucalion.exe").is_file() else 1
    print(f"LUCIOLE {(ROOT / 'VERSION').read_text().strip()} - One-time setup / Configuration initiale")
    print()
    print("WARNING: Square Enix does not authorize third-party tools. Using Luciole may result in account penalties.")
    print("ATTENTION : Square Enix n'autorise pas les outils tiers. Des sanctions sur le compte sont possibles.")
    print("Official notice / Avis officiel:")
    print("https://fr.finalfantasyxiv.com/lodestone/topics/detail/db4c60cfe917201c4cf8c03e82102503ae5d3b34")
    print()
    print("Setup downloads public catalog CSVs and the official Deucalion 1.5.1 DLL, verifies its SHA-256,")
    print("and prepares local files. It does not launch FFXIV or Luciole.")
    print("La configuration telecharge les CSV publics et la DLL officielle Deucalion 1.5.1, verifie son SHA-256,")
    print("puis prepare les fichiers locaux. Elle ne lance ni FFXIV ni Luciole.")
    if not (COLLECTOR / "Deucalion.exe").is_file():
        print("Collector missing. Download the Windows release ZIP (not Source code.zip), or build from source.")
        print("Collecteur absent. Telecharger le ZIP Windows, pas l'archive Source code, ou compiler le projet.")
        return 1
    try:
        answer = input("Continue / Continuer [y/o/N]? ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        return 1
    if answer not in ("y", "yes", "o", "oui"):
        print("Cancelled / Annule.")
        return 1
    try:
        if not valid_catalogs():
            print("Preparing game catalogs / Preparation des catalogues...")
            if valid_catalogs(names=tuple(n for n in CATALOGS if n not in ("duties","recipes","gatherables"))):
                if not valid_catalogs(names=("duties",)):build_duties(DATA_REF, ROOT / "engine")
                if not valid_catalogs(names=("recipes",)):build_recipes(DATA_REF, ROOT / "engine")
                if not valid_catalogs(names=("gatherables",)):build_gatherables(DATA_REF, ROOT / "engine")
            else:build(DATA_REF, ROOT / "engine")
            if not valid_catalogs():
                raise ValueError("Catalog validation failed")
        if not valid_dll():
            print("Downloading Deucalion from its official GitHub release...")
            download_dll()
        if not valid_dll():
            raise ValueError("Deucalion checksum mismatch")
    except (OSError, ValueError) as error:
        print("Setup failed / Echec :", error)
        return 1
    print()
    try:
        create_shortcut()
        print("Setup complete. Open the Luciole shortcut (with its logo) after installing the .NET 8 runtime.")
        print("Configuration terminee. Ouvre le raccourci Luciole (avec son logo) apres avoir installe le runtime .NET 8.")
    except (OSError,subprocess.CalledProcessError) as error:
        print("Shortcut creation unavailable / Raccourci indisponible:",error)
        print("Fallback / Alternative : Luciole.cmd")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
