# SPDX-License-Identifier: GPL-3.0-only
"""Foreground-only return to FFXIV; never forwards or synthesizes input."""
from __future__ import annotations

import ctypes
import time
from collections import OrderedDict
from ctypes import wintypes
from pathlib import PureWindowsPath

MOVEMENT_KEYS = frozenset("zqsdwa")
# Tk's Shift, Control, Mod1/Alt and Windows Alt state. Lock (Caps) is harmless.
MODIFIER_MASK = 0x1 | 0x4 | 0x8 | 0x20000
NEUTRAL = 8_000
MOVE = 15_000
FOCUS_SETTINGS_VERSION = 1


def focus_options(config):
    """Migrate pre-release settings once; preserve subsequent explicit choices."""
    version = config.get("focus_settings_version")
    if type(version) is not int or version < FOCUS_SETTINGS_VERSION:
        return True, True
    keyboard = config.get("return_keyboard", True)
    controller = config.get("return_controller", True)
    return (keyboard if isinstance(keyboard, bool) else True,
            controller if isinstance(controller, bool) else True)


def focus_allowed(widget, root, canvas, *, editing=False, capture=False, dragging=False):
    """Child fields, modals, settings capture and active drags stay in Luciole."""
    return widget in (root, canvas) and not (editing or capture or dragging)


def movement_key(keysym, state=0, bindings=()):
    key = keysym.lower()
    return (len(key) == 1 and key in MOVEMENT_KEYS and not state & MODIFIER_MASK
            and (ord(key.upper()), 0) not in bindings)


class XInputGamepad(ctypes.Structure):
    _fields_ = [("buttons", ctypes.c_uint16), ("left_trigger", ctypes.c_uint8),
                ("right_trigger", ctypes.c_uint8), ("left_x", ctypes.c_int16),
                ("left_y", ctypes.c_int16), ("right_x", ctypes.c_int16),
                ("right_y", ctypes.c_int16)]


class XInputState(ctypes.Structure):
    _fields_ = [("packet", ctypes.c_uint32), ("gamepad", XInputGamepad)]


class LeftStick:
    """Read only XInput on demand, require fresh neutral-to-deflection."""
    def __init__(self, sample=None):
        self.sample = sample
        self.loaded = sample is not None
        self.armed = set()

    def reset(self):
        self.armed.clear()

    def _load(self):
        self.loaded = True
        try:
            # Search the trusted System32 directory, not the working folder.
            dll = ctypes.WinDLL("xinput1_4.dll", winmode=0x800)
            get_state = dll.XInputGetState
            get_state.argtypes = [ctypes.c_uint32, ctypes.POINTER(XInputState)]
            get_state.restype = ctypes.c_uint32
        except (AttributeError, OSError):
            return
        def read(index):
            state = XInputState()
            if get_state(index, ctypes.byref(state)) != 0:
                return None
            return state.gamepad.left_x, state.gamepad.left_y
        self.sample = read

    def poll(self, active):
        if not active:
            self.reset()
            return False
        if not self.loaded:
            self._load()
        if self.sample is None:
            return False
        triggered = False
        for index in range(4):
            xy = self.sample(index)
            if xy is None:
                self.armed.discard(index)
                continue
            magnitude = xy[0] ** 2 + xy[1] ** 2
            if magnitude <= NEUTRAL ** 2:
                self.armed.add(index)
            elif magnitude >= MOVE ** 2:
                if index in self.armed:
                    triggered = True
                self.armed.discard(index)
        return triggered


def _window_identity(user32, hwnd):
    """Cheap, fresh native handle and thread/process identity checks."""
    if not hwnd or not user32.IsWindow(hwnd) or not user32.IsWindowVisible(hwnd):
        return None
    title = ctypes.create_unicode_buffer(256)
    if not user32.GetWindowTextW(hwnd, title, len(title)):
        return None
    if not title.value.upper().startswith("FINAL FANTASY XIV"):
        return None
    pid = wintypes.DWORD()
    thread_id = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return (pid.value, thread_id) if thread_id and pid.value else None


def _ffxiv_process(kernel32, pid):
    handle = kernel32.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    try:
        path = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(path))
        return bool(kernel32.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size))
                    and PureWindowsPath(path.value).name.casefold() == "ffxiv_dx11.exe")
    finally:
        kernel32.CloseHandle(handle)


def is_ffxiv_window(user32, kernel32, hwnd):
    """Validate a visible known window using executable metadata, no game memory."""
    identity = _window_identity(user32, hwnd)
    return bool(identity and _ffxiv_process(kernel32, identity[0]))


class WindowIdentity:
    """Bound the executable queries used by frequent foreground checks.

    IsWindow, visibility, game title and PID/thread identity are checked on
    every call. Never reuse a verdict after a changed or invalid HWND/PID.
    Revalidate after a short TTL even if the native identifiers are unchanged.
    Explicit return-to-game actions still use uncached is_ffxiv_window().
    """
    def __init__(self, user32, kernel32, *, clock=time.monotonic, ttl=1.0, limit=8):
        self.u, self.k = user32, kernel32
        self.clock, self.ttl, self.limit = clock, ttl, limit
        self.cache = OrderedDict()

    def matches(self, hwnd):
        identity = _window_identity(self.u, hwnd)
        if identity is None:
            self.cache.pop(hwnd, None)
            return False
        now = self.clock()
        entry = self.cache.get(hwnd)
        if entry and entry[0] == identity and now < entry[1]:
            self.cache.move_to_end(hwnd)
            return entry[2]
        valid = _ffxiv_process(self.k, identity[0])
        # The window could close or be reused while querying process metadata.
        if _window_identity(self.u, hwnd) != identity:
            self.cache.pop(hwnd, None)
            return False
        self.cache[hwnd] = (identity, now + self.ttl, valid)
        self.cache.move_to_end(hwnd)
        while len(self.cache) > self.limit:
            self.cache.popitem(last=False)
        return valid


def unique_ffxiv_window(user32, kernel32):
    """Fallback only on explicit return action; never guess among clients."""
    callback_t = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    windows = []
    @callback_t
    def visit(hwnd, _):
        if is_ffxiv_window(user32, kernel32, hwnd):
            windows.append(hwnd)
        return True
    user32.EnumWindows.argtypes = [callback_t, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    if not user32.EnumWindows(visit, 0):
        return None
    return windows[0] if len(windows) == 1 else None


class WindowReturn:
    """Validate target on every explicit action, no focus-stealing workaround."""
    def __init__(self, user32, kernel32):
        self.u, self.k = user32, kernel32
        self.u.IsWindow.argtypes = [wintypes.HWND]
        self.u.IsWindow.restype = wintypes.BOOL
        self.u.IsWindowVisible.argtypes = [wintypes.HWND]
        self.u.IsWindowVisible.restype = wintypes.BOOL
        self.u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        self.u.GetWindowThreadProcessId.restype = wintypes.DWORD
        self.k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.k.OpenProcess.restype = wintypes.HANDLE
        self.k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        self.k.QueryFullProcessImageNameW.restype = wintypes.BOOL
        self.k.CloseHandle.argtypes = [wintypes.HANDLE]
        self.k.CloseHandle.restype = wintypes.BOOL
        self.identity = WindowIdentity(self.u, self.k)
        self.pressed = set()
        self.stick = LeftStick()

    def reset(self):
        self.pressed.clear()
        self.stick.reset()

    def release(self, key):
        self.pressed.discard(key.lower())

    def keyboard(self, keysym, state, bindings, active, overlay, target):
        if not active or not movement_key(keysym, state, bindings):
            return False
        key = keysym.lower()
        if key in self.pressed:
            return False
        self.pressed.add(key)
        return self.request(overlay, target)

    def controller(self, active, overlay, target):
        # Check foreground before ever reading controller state.
        if self.stick.poll(active and bool(overlay) and self.u.GetForegroundWindow() == overlay):
            return self.request(overlay, target)
        return False

    def request(self, overlay, target):
        if not overlay or target == overlay or self.u.GetForegroundWindow() != overlay:
            return False
        if not is_ffxiv_window(self.u, self.k, target):
            target = unique_ffxiv_window(self.u, self.k)
        if not target or target == overlay:
            return False
        # A minimized game is deliberately not restored.
        if self.u.IsIconic(target):
            return False
        # Foreground may have changed during validation.
        if self.u.GetForegroundWindow() != overlay:
            return False
        return bool(self.u.SetForegroundWindow(target))
