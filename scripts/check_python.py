"""Check a real installed CPython interpreter without launching the game or GUI."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import struct
import sys


def supported(info, bits):
    return info[:2] in ((3, 13), (3, 14), (3, 15)) and info.releaselevel == "final" and bits == 64


def probe():
    if not supported(sys.version_info,struct.calcsize("P")*8):
        return 1
    try:
        import tkinter, sqlite3, ssl, ctypes, gzip, zipfile
        tkinter.Tcl().eval("info patchlevel")
        with sqlite3.connect(":memory:") as db:
            if db.execute("SELECT json_array(1)").fetchone()[0]!="[1]":
                return 1
        exe=Path(sys.executable)
        if not exe.is_file() or not exe.with_name("pythonw.exe").is_file():
            return 1
    except Exception:
        return 1
    print(exe)
    return 0


if __name__=="__main__":
    # A missing optional module should be a failed probe, not output a path.
    try:
        raise SystemExit(probe())
    except Exception:
        raise SystemExit(1)
