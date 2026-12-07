"""Persistent monitor identity, independent of display numbering and position."""
from __future__ import annotations

import ctypes
import hashlib
import os
from ctypes import wintypes


def identity_from_parts(manufacturer: str, model: str, serial: str, connector: str = "") -> str:
    serial = serial.strip()
    # Generic EDID serials occur on multiple physical displays and are not IDs.
    usable = bool(serial and serial not in {"0", "00000000", "16843009", "01010101", "4294967295"})
    material = ("serial", manufacturer, model, serial) if usable else ("connection", manufacturer, model, connector)
    digest = hashlib.sha256("\0".join(material).encode("utf-8")).hexdigest()[:24]
    return "monitor-" + digest


def native_connector(screen) -> str:
    if os.name != "nt":
        return screen.name()
    user = ctypes.WinDLL("user32")
    class MonitorInfo(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                    ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32)]
    class Device(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("DeviceName", wintypes.WCHAR * 32),
                    ("DeviceString", wintypes.WCHAR * 128), ("StateFlags", wintypes.DWORD),
                    ("DeviceID", wintypes.WCHAR * 128), ("DeviceKey", wintypes.WCHAR * 128)]
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
                                      ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)
    user.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.c_void_p]
    user.GetMonitorInfoW.restype = wintypes.BOOL
    user.EnumDisplayMonitors.argtypes = [wintypes.HDC, ctypes.POINTER(wintypes.RECT), callback_type, wintypes.LPARAM]
    user.EnumDisplayDevicesW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(Device), wintypes.DWORD]
    records = []
    @callback_type
    def collect(monitor, _dc, _rect, _data):
        info = MonitorInfo()
        info.cbSize = ctypes.sizeof(info)
        if user.GetMonitorInfoW(monitor, ctypes.byref(info)):
            records.append((info.rcMonitor.left, info.rcMonitor.top, info.szDevice))
        return True
    user.EnumDisplayMonitors(None, None, collect, 0)
    geometry = screen.geometry()
    adapter = next((name for left, top, name in records if left == geometry.x() and top == geometry.y()), "")
    if adapter:
        device = Device()
        device.cb = ctypes.sizeof(device)
        if user.EnumDisplayDevicesW(adapter, 0, ctypes.byref(device), 1) and device.DeviceID:
            return device.DeviceID.casefold()
    # Last fallback: screen name, never screen list index or desktop coordinates.
    return screen.name()


def monitor_key(screen) -> str:
    serial = screen.serialNumber()
    return identity_from_parts(screen.manufacturer(), screen.model(), serial, native_connector(screen))


def monitor_label(screen) -> str:
    return screen.name() or screen.model() or "모니터"
