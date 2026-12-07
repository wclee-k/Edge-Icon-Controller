"""Move only a selected launch's matching window to its source dock monitor.

Bounded accessibility window events, without injected code or input hooks.
Only windows matching the selected launch are considered.
"""
from __future__ import annotations

import ctypes
import os
import time
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QApplication


@dataclass(frozen=True)
class WorkArea:
    left: int
    top: int
    right: int
    bottom: int


def centered_bounds(area: WorkArea, width: int, height: int) -> tuple[int, int, int, int]:
    available_width = max(1, area.right - area.left)
    available_height = max(1, area.bottom - area.top)
    width = min(max(1, width), max(1, available_width - min(32, available_width // 10)))
    height = min(max(1, height), max(1, available_height - min(32, available_height // 10)))
    return area.left + (available_width - width) // 2, area.top + (available_height - height) // 2, width, height


class NativeWindows:
    def __init__(self):
        self.user = ctypes.WinDLL("user32", use_last_error=True)
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        self.user.EnumWindows.argtypes = [self.callback_type, wintypes.LPARAM]
        self.user.EnumWindows.restype = wintypes.BOOL
        self.user.EnumChildWindows.argtypes = [wintypes.HWND, self.callback_type, wintypes.LPARAM]
        self.user.EnumChildWindows.restype = wintypes.BOOL
        self.user.IsIconic.argtypes = [wintypes.HWND]
        self.user.IsIconic.restype = wintypes.BOOL
        self.user.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        self.user.GetAncestor.restype = wintypes.HWND
        self.user.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
        self.user.GetWindow.restype = wintypes.HWND
        for name in ("GetForegroundWindow",):
            getattr(self.user, name).restype = wintypes.HWND
        self.user.IsWindowVisible.argtypes = [wintypes.HWND]
        self.user.IsWindowVisible.restype = wintypes.BOOL
        self.user.GetWindowTextLengthW.argtypes = [wintypes.HWND]
        self.user.GetWindowTextLengthW.restype = ctypes.c_int
        self.user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        self.user.GetWindowThreadProcessId.restype = wintypes.DWORD
        self.user.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
        self.user.MonitorFromWindow.restype = wintypes.HMONITOR
        self.user.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.c_void_p]
        self.user.GetMonitorInfoW.restype = wintypes.BOOL
        self.user.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        self.user.GetWindowRect.restype = wintypes.BOOL
        self.user.IsZoomed.argtypes = [wintypes.HWND]
        self.user.IsZoomed.restype = wintypes.BOOL
        self.user.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        self.user.ShowWindow.restype = wintypes.BOOL
        self.user.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        self.user.SetWindowPos.restype = wintypes.BOOL
        self.kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.kernel.OpenProcess.restype = wintypes.HANDLE
        self.kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        self.kernel.QueryFullProcessImageNameW.restype = wintypes.BOOL
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]

    def work_area(self, window_id: int) -> WorkArea | None:
        class MonitorInfo(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                        ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]
        monitor = self.user.MonitorFromWindow(window_id, 2)
        info = MonitorInfo()
        info.cbSize = ctypes.sizeof(info)
        if monitor and self.user.GetMonitorInfoW(monitor, ctypes.byref(info)):
            rect = info.rcWork
            return WorkArea(rect.left, rect.top, rect.right, rect.bottom)
        return None

    def foreground(self) -> int:
        return int(self.user.GetForegroundWindow() or 0)

    def ordered_windows(self, *, include_hidden=False) -> list[int]:
        result = []
        @self.callback_type
        def collect(hwnd, _):
            if include_hidden or (self.user.IsWindowVisible(hwnd) and self.user.GetWindowTextLengthW(hwnd) > 0
                                  and self.class_name(hwnd) != "Windows.UI.Core.CoreWindow"
                                  and not self.cloaked(hwnd)):
                result.append(int(hwnd))
            return True
        self.user.EnumWindows(collect, 0)
        return result

    def windows(self, *, include_hidden=False) -> set[int]:
        return set(self.ordered_windows(include_hidden=include_hidden))

    def children(self, window_id: int) -> list[int]:
        result = []
        @self.callback_type
        def collect(hwnd, _):
            result.append(int(hwnd))
            return True
        self.user.EnumChildWindows(window_id, collect, 0)
        return result

    def executable(self, window_id: int) -> str:
        result = self._executable(window_id)
        if result == "applicationframehost.exe":
            for child in self.children(window_id):
                executable = self._executable(child)
                if executable and executable != result:
                    return executable
        return result

    def _executable(self, window_id: int) -> str:
        process_id = wintypes.DWORD()
        self.user.GetWindowThreadProcessId(window_id, ctypes.byref(process_id))
        process = self.kernel.OpenProcess(0x1000, False, process_id.value)
        if not process:
            return ""
        try:
            buffer = ctypes.create_unicode_buffer(32768)
            size = wintypes.DWORD(len(buffer))
            if self.kernel.QueryFullProcessImageNameW(process, 0, buffer, ctypes.byref(size)):
                return Path(buffer.value).name.casefold()
            return ""
        finally:
            self.kernel.CloseHandle(process)

    def application_id(self, window_id: int) -> str:
        result = self._application_id(window_id)
        if not result and self._executable(window_id) == "applicationframehost.exe":
            for child in self.children(window_id):
                result = self._application_id(child)
                if result:
                    break
        return result

    def _application_id(self, window_id: int) -> str:
        process_id = wintypes.DWORD()
        self.user.GetWindowThreadProcessId(window_id, ctypes.byref(process_id))
        process = self.kernel.OpenProcess(0x1000, False, process_id.value)
        if not process:
            return ""
        try:
            query = self.kernel.GetApplicationUserModelId
            query.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.UINT), wintypes.LPWSTR]
            query.restype = wintypes.LONG
            size = wintypes.UINT(4096)
            output = ctypes.create_unicode_buffer(size.value)
            return output.value.casefold() if query(process, ctypes.byref(size), output) == 0 else ""
        finally:
            self.kernel.CloseHandle(process)

    def title(self, window_id: int) -> str:
        length = self.user.GetWindowTextLengthW(window_id)
        text = ctypes.create_unicode_buffer(length + 1)
        self.user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self.user.GetWindowTextW(window_id, text, length + 1)
        return text.value

    def stageable(self, window_id: int) -> bool:
        if self.user.GetWindow(window_id, 4):
            return False
        get_style = getattr(self.user, "GetWindowLongPtrW", self.user.GetWindowLongW)
        get_style.argtypes = [wintypes.HWND, ctypes.c_int]
        get_style.restype = ctypes.c_ssize_t
        if get_style(window_id, -20) & 0x80:  # Skip auxiliary tool/tooltip windows.
            return False
        rect = wintypes.RECT()
        return bool(self.user.GetWindowRect(window_id, ctypes.byref(rect))
                    and rect.right - rect.left >= 100 and rect.bottom - rect.top >= 80)

    def class_name(self, window_id: int) -> str:
        get_class = self.user.GetClassNameW
        get_class.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        get_class.restype = ctypes.c_int
        value = ctypes.create_unicode_buffer(256)
        get_class(window_id, value, len(value))
        return value.value

    def cloaked(self, window_id: int) -> bool:
        try:
            get_attribute = ctypes.WinDLL("dwmapi").DwmGetWindowAttribute
            get_attribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
            get_attribute.restype = wintypes.LONG
            value = wintypes.DWORD()
            return get_attribute(window_id, 14, ctypes.byref(value), ctypes.sizeof(value)) == 0 and bool(value.value)
        except OSError:
            return False

    def shell_open(self, target: str, source_id: int, arguments: list[str] | None = None):
        import subprocess
        class ShellExecuteInfo(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("fMask", wintypes.ULONG), ("hwnd", wintypes.HWND),
                        ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR),
                        ("lpParameters", wintypes.LPCWSTR), ("lpDirectory", wintypes.LPCWSTR),
                        ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
                        ("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR),
                        ("hkeyClass", wintypes.HKEY), ("dwHotKey", wintypes.DWORD),
                        ("hMonitor", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]
        info = ShellExecuteInfo()
        info.cbSize = ctypes.sizeof(info)
        info.fMask = 0x00200000 | 0x0000000C  # HMONITOR and shell namespace/shortcut support.
        info.hwnd = source_id
        info.lpFile = target
        info.lpParameters = subprocess.list2cmdline(arguments) if arguments else None
        info.nShow = 1
        info.hMonitor = self.user.MonitorFromWindow(source_id, 2)
        execute = ctypes.WinDLL("shell32", use_last_error=True).ShellExecuteExW
        execute.argtypes = [ctypes.POINTER(ShellExecuteInfo)]
        execute.restype = wintypes.BOOL
        if not execute(ctypes.byref(info)):
            raise ctypes.WinError(ctypes.get_last_error())

    def watch(self, callback):
        event_type = ctypes.WINFUNCTYPE(None, wintypes.HANDLE, wintypes.DWORD, wintypes.HWND,
                                      wintypes.LONG, wintypes.LONG, wintypes.DWORD, wintypes.DWORD)
        @event_type
        def receive(_hook, event, hwnd, object_id, child_id, _thread, _time):
            if hwnd and object_id == 0 and child_id == 0:
                root = self.user.GetAncestor(hwnd, 2)
                if root:
                    callback(int(root), event)
        self.user.SetWinEventHook.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.HINSTANCE,
                                             event_type, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD]
        self.user.SetWinEventHook.restype = wintypes.HANDLE
        # Foreground plus window create/show/location. No keyboard or mouse data.
        handles = [self.user.SetWinEventHook(first, last, None, receive, 0, 0, 2)
                   for first, last in ((3, 3), (0x8000, 0x800B))]
        return receive, [handle for handle in handles if handle]

    def unwatch(self, observation):
        self.user.UnhookWinEvent.argtypes = [wintypes.HANDLE]
        self.user.UnhookWinEvent.restype = wintypes.BOOL
        for handle in observation[1]:
            self.user.UnhookWinEvent(handle)

    def _cloak(self, window_id: int, enabled: bool) -> bool:
        try:
            set_attribute = ctypes.WinDLL("dwmapi").DwmSetWindowAttribute
            set_attribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
            set_attribute.restype = wintypes.LONG
            value = wintypes.BOOL(enabled)
            return set_attribute(window_id, 13, ctypes.byref(value), ctypes.sizeof(value)) == 0
        except OSError:
            return False

    def place(self, window_id: int, area: WorkArea) -> bool:
        if self.work_area(window_id) == area:
            return True
        rect = wintypes.RECT()
        if not self.user.GetWindowRect(window_id, ctypes.byref(rect)):
            return False
        maximized = bool(self.user.IsZoomed(window_id))
        cloaked = not self.cloaked(window_id) and self._cloak(window_id, True)
        try:
            if maximized or self.user.IsIconic(window_id):
                self.user.ShowWindow(window_id, 9)
            self.user.GetWindowRect(window_id, ctypes.byref(rect))
            bounds = centered_bounds(area, rect.right - rect.left, rect.bottom - rect.top)
            result = bool(self.user.SetWindowPos(window_id, None, *bounds, 0x0004 | 0x0010))
            if maximized:
                self.user.ShowWindow(window_id, 3)
            return result
        finally:
            if cloaked:
                self._cloak(window_id, False)


def associated_executable(association: str, *, protocol: bool = False) -> str:
    if os.name != "nt":
        return ""
    query = ctypes.WinDLL("shlwapi").AssocQueryStringW
    query.argtypes = [wintypes.DWORD, ctypes.c_int, wintypes.LPCWSTR, wintypes.LPCWSTR,
                      wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    query.restype = ctypes.c_long
    size = wintypes.DWORD(32768)
    output = ctypes.create_unicode_buffer(size.value)
    result = query(0x1000 if protocol else 0, 2, association, "open", output, ctypes.byref(size))
    return output.value if result == 0 else ""


def candidate_window(before: set[int], current: set[int], foreground: int, initial_foreground: int,
                     executable_for, expected: set[str], *, require_new: bool) -> int | None:
    # Newly created matching windows take priority. Unrelated windows never move.
    fresh = [hwnd for hwnd in current - before if executable_for(hwnd) in expected]
    if foreground in fresh:
        return foreground
    if len(fresh) == 1:
        return fresh[0]
    if not require_new and foreground != initial_foreground and foreground in current and executable_for(foreground) in expected:
        return foreground
    return None


class WindowPlacement(QObject):
    window_ready = Signal()
    finished = Signal()
    _active = {}
    def __init__(self, source_id: int, expected: set[str], *, require_new: bool = False, native=None):
        super().__init__(QApplication.instance())
        self.native = native or NativeWindows()
        self.area = self.native.work_area(source_id)
        self.before = self.native.windows(include_hidden=True)
        self.initial_foreground = self.native.foreground()
        self.expected = {name.casefold() for name in expected if name}
        self.require_new = require_new
        self.match_app_id = any(name.startswith("aumid:") for name in self.expected)
        self.deadline = time.monotonic() + 8
        self.timer = QTimer(self)
        self.timer.setInterval(20)
        self.timer.timeout.connect(self.check)
        self.observation = None
        self.retired_observation = None
        self.handled = {}
        self.placing = False
        self.bound_window = None
        self.cancelled = False
        self.key = tuple(sorted(self.expected))
        previous = self._active.get(self.key)
        if previous is not None and previous.bound_window is None:
            previous.cancel()
        QApplication.instance().aboutToQuit.connect(self.cancel)

    def start(self):
        if self.area and self.expected:
            previous = self._active.get(self.key)
            if previous is not None and previous.bound_window is None:
                previous.cancel()
            self._active[self.key] = self
            self.observation = self.native.watch(self.on_event)
            self.timer.start()
        else:
            self.deleteLater()

    def cancel(self):
        if self.cancelled:
            return
        self.cancelled = True
        self.timer.stop()
        if self.observation is not None:
            # A callback may cancel its own subscription. Keep the ctypes
            # trampoline alive until deferred QObject disposal completes.
            self.retired_observation = self.observation
            self.native.unwatch(self.observation)
            self.observation = None
        if self._active.get(self.key) is self:
            self._active.pop(self.key)
        self.finished.emit()
        self.deleteLater()

    def bind_window(self, window_id):
        if self.bound_window is None:
            self.bound_window = window_id
            self.window_ready.emit()

    def on_event(self, window_id, _event):
        if (self.placing or (self.require_new and window_id in self.before)
                or (self.bound_window is not None and window_id != self.bound_window)):
            return
        # A UWP CoreWindow can briefly be top-level before ApplicationFrameHost
        # adopts it. Bind the final host frame rather than its temporary client.
        if self.native.class_name(window_id) == "Windows.UI.Core.CoreWindow":
            return
        if self.bound_window is None and not self.native.stageable(window_id):
            return
        identity = ("aumid:" + self.native.application_id(window_id)) if self.match_app_id else self.native.executable(window_id)
        if identity not in self.expected:
            return
        if not self.native.user.IsWindowVisible(window_id):
            if (_event in {0x8000, 0x800B} and window_id not in self.before
                    and window_id not in self.handled and self.native.stageable(window_id)):
                # Position a new top-level window while it is still hidden.
                # Its settlement clock begins only once it becomes visible.
                self.placing = True
                try:
                    positioned = self.native.place(window_id, self.area)
                finally:
                    self.placing = False
                if positioned:
                    self.bind_window(window_id)
            return
        if self.native.user.GetWindowTextLengthW(window_id) <= 0:
            return
        if window_id in self.before and (self.require_new or self.native.foreground() != window_id
                                         or window_id == self.initial_foreground):
            return
        self.route(window_id)

    def route(self, window_id):
        now = time.monotonic()
        if self.handled and window_id not in self.handled and window_id in self.before:
            # The requested activation has completed. A later selection of a
            # different existing window belongs to the user, not this launch.
            self.cancel()
            return
        # Correct late app restoration briefly, then leave manual window moves alone.
        if window_id in self.handled and now - self.handled[window_id] > .35:
            return
        if window_id not in self.handled:
            self.handled[window_id] = now
            self.timer.setInterval(100)
        self.placing = True
        try:
            positioned = self.native.place(window_id, self.area)
        finally:
            self.placing = False
        if positioned:
            self.bind_window(window_id)

    def check(self):
        if time.monotonic() > self.deadline:
            self.cancel()
            return
        if self.bound_window is not None:
            if self.bound_window in self.handled and time.monotonic()-self.handled[self.bound_window] > .35:
                self.cancel()
            elif self.native.user.IsWindowVisible(self.bound_window):
                self.route(self.bound_window)
            return
        current = self.native.windows()
        identity_for = (lambda hwnd: "aumid:" + self.native.application_id(hwnd)) if self.match_app_id else self.native.executable
        candidate = candidate_window(self.before, current, self.native.foreground(), self.initial_foreground,
                                     identity_for, self.expected, require_new=self.require_new)
        if candidate is None:
            return
        self.route(candidate)
