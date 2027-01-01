# SPDX-License-Identifier: GPL-3.0-only
"""Bounded local lifecycle diagnostics; no exception messages or game payloads."""
from datetime import datetime, timezone
from pathlib import Path
import os
import sys
import threading
import time

MAX_BYTES = 64 * 1024
INTERVAL = 30
_path = None
_last_error = {}
_lock = threading.Lock()


def start(version):
    global _path
    _path = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Luciole.overlay.log"
    _last_error.clear()
    event(f"started version={version} python={sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")


def _write(label):
    if _path is None:
        return
    data = (datetime.now(timezone.utc).isoformat(timespec="seconds") + " " + label[:2048] + "\n").encode("utf-8", errors="replace")
    try:
        if _path.exists() and _path.stat().st_size + len(data) > MAX_BYTES:
            _path.replace(_path.with_suffix(".log.1"))
        with _path.open("ab") as fp:
            fp.write(data)
    except OSError:
        pass


def event(label):
    with _lock:
        _write(label)


def error(stage, exception_type, tb):
    if _path is None:
        return
    with _lock:
        now = time.monotonic()
        if now - _last_error.get(stage, -INTERVAL) < INTERVAL:
            return
        _last_error[stage] = now
        frames = []
        while tb is not None:
            code = tb.tb_frame.f_code
            frames.append(f"{Path(code.co_filename).name}:{tb.tb_lineno}:{code.co_name}")
            tb = tb.tb_next
        _write(f"error {stage} {exception_type.__name__} {' > '.join(frames[-12:])}")
