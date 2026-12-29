"""Read the running FFXIV client\'s executable path and adjacent version file."""
# SPDX-License-Identifier: GPL-3.0-only
from __future__ import annotations

import ctypes
from ctypes import wintypes
from pathlib import Path


def running_client():
    """Return (pid, path) for exactly one DX11 process, or None while waiting.

    Uses Windows process metadata only, with query-limited access. No elevation,
    memory reads, or fallback to an unrelated installed copy.
    """
    if not hasattr(ctypes, "WinDLL"):
        raise OSError("Windows process enumeration unavailable")
    k = ctypes.WinDLL("kernel32", use_last_error=True)

    class ProcessEntry(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG),
            ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260),
        ]

    k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessEntry)]
    k.Process32FirstW.restype = wintypes.BOOL
    k.Process32NextW.argtypes = k.Process32FirstW.argtypes
    k.Process32NextW.restype = wintypes.BOOL
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.CloseHandle.restype = wintypes.BOOL
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.OpenProcess.restype = wintypes.HANDLE
    k.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)
    ]
    k.QueryFullProcessImageNameW.restype = wintypes.BOOL

    snapshot = k.CreateToolhelp32Snapshot(0x00000002, 0)
    if snapshot in (None, ctypes.c_void_p(-1).value):
        raise ctypes.WinError(ctypes.get_last_error())
    pids = []
    try:
        entry = ProcessEntry()
        entry.dwSize = ctypes.sizeof(entry)
        if not k.Process32FirstW(snapshot, ctypes.byref(entry)):
            raise ctypes.WinError(ctypes.get_last_error())
        while True:
            if entry.szExeFile.casefold() == "ffxiv_dx11.exe":
                pids.append(int(entry.th32ProcessID))
            if not k.Process32NextW(snapshot, ctypes.byref(entry)):
                if ctypes.get_last_error() != 18:  # ERROR_NO_MORE_FILES
                    raise ctypes.WinError(ctypes.get_last_error())
                break
    finally:
        k.CloseHandle(snapshot)
    if len(pids) != 1:
        return None
    handle = k.OpenProcess(0x1000, False, pids[0])  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        path = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(path))
        if not k.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size)):
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        k.CloseHandle(handle)
    executable = Path(path.value)
    if executable.name.casefold() != "ffxiv_dx11.exe":
        return None
    return pids[0], executable


def version_matches(executable, expected):
    executable = Path(executable)
    if executable.name.casefold() != "ffxiv_dx11.exe":
        return False
    try:
        return executable.with_name("ffxivgame.ver").read_text(
            encoding="utf-8-sig"
        ).strip() == expected
    except (OSError, UnicodeError):
        return False
