"""Point the optional Luciole shortcut to the native launcher when available."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]

def launcher_target(root):
    root=root.resolve()
    if (root/".git").exists() and (root/"Luciole.exe").is_file():
        return root/"Luciole.exe"
    if root.name.casefold()=="app" and (root.parent/"Luciole.exe").is_file():
        return root.parent/"Luciole.exe"
    return None

def prefer_launcher(root=ROOT):
    target=launcher_target(root)
    if target is None:
        return False
    env=dict(os.environ,LUCIOLE_SHORTCUT_ROOT=str(root.resolve()),
             LUCIOLE_SHORTCUT_TARGET=str(target))
    command=(
        "$ErrorActionPreference='Stop'; "
        "$root=$env:LUCIOLE_SHORTCUT_ROOT; $target=$env:LUCIOLE_SHORTCUT_TARGET; "
        "$shell=New-Object -ComObject WScript.Shell; "
        "$link=$shell.CreateShortcut((Join-Path $root 'Luciole.lnk')); "
        "$link.TargetPath=$target; $link.WorkingDirectory=(Split-Path -Parent $target); "
        "$link.IconLocation=$target+',0'; $link.Description='Luciole - FFXIV Meter'; "
        "$link.Arguments=''; $link.Save()"
    )
    subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",command],
                   env=env,check=True)
    return True

if __name__=="__main__":
    try:
        prefer_launcher()
    except (OSError,subprocess.CalledProcessError) as exc:
        # Optional shortcut only; the native .exe remains the entry point.
        print("Shortcut update unavailable:",exc)
