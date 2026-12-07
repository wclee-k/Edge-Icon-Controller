"""Read Windows' registered app catalog and original Shell icons, without launching apps."""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
from ctypes import wintypes
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal
from PySide6.QtGui import QIcon, QImage, QPixmap

from .model import Entry, validate_entry


def catalog_entries(records, shortcuts=()):
    """Prefer ordinary Start-menu shortcuts; retain Store/Shell app IDs for the rest."""
    entries, names, targets = [], set(), set()
    for path in shortcuts:
        entry = Entry(path.stem, str(path), "application", "native", "#738da7")
        key = entry.target.casefold()
        if key not in targets:
            entries.append(entry)
            names.add(entry.name.casefold())
            targets.add(key)
    for item in records:
        try:
            entry = validate_entry(Entry(item["Name"], item["AppID"], "installed", "installed", "#738da7"))
        except (KeyError, TypeError, ValueError):
            continue
        key = entry.target.casefold()
        if entry.name.casefold() not in names and key not in targets:
            entries.append(entry)
            names.add(entry.name.casefold())
            targets.add(key)
    return sorted(entries, key=lambda entry: entry.name.casefold())


def read_installed_apps():
    if os.name != "nt":
        raise OSError("설치된 앱 목록은 Windows에서 사용할 수 있습니다.")
    shortcuts = []
    for folder in (os.environ.get("APPDATA", ""), os.environ.get("PROGRAMDATA", "")):
        if folder:
            root = Path(folder) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
            try:
                shortcuts.extend(root.rglob("*.lnk"))
            except OSError:
                pass
    powershell = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    command = "[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new(); Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Compress"
    try:
        result = subprocess.run([str(powershell), "-NoProfile", "-NonInteractive", "-Command", command],
                                capture_output=True, timeout=18, creationflags=subprocess.CREATE_NO_WINDOW, check=True)
        records = json.loads(result.stdout.decode("utf-8-sig") or "[]")
        if isinstance(records, dict):
            records = [records]
    except (OSError, subprocess.SubprocessError, ValueError, UnicodeError):
        if not shortcuts:
            raise OSError("설치된 앱을 읽지 못했습니다. 다시 불러오기를 눌러 주세요.")
        records = []
    return catalog_entries(records, shortcuts)


class CatalogSignals(QObject):
    loaded = Signal(object)
    failed = Signal(str)


class CatalogWorker(QRunnable):
    def __init__(self, signals):
        super().__init__()
        self.signals = signals

    def run(self):
        try:
            self.signals.loaded.emit(read_installed_apps())
        except OSError as error:
            self.signals.failed.emit(str(error))


class InstalledAppsLoader(QObject):
    loaded = Signal(object)
    failed = Signal(str)

    def start(self):
        # Signals live as long as the worker even if the picker is closed early.
        signals = CatalogSignals()
        signals.loaded.connect(self.loaded)
        signals.failed.connect(self.failed)
        QThreadPool.globalInstance().start(CatalogWorker(signals))


@lru_cache(maxsize=256)
def shell_app_icon(app_id: str):
    if os.name != "nt":
        return QIcon()
    class FileInfo(ctypes.Structure):
        _fields_ = [("hIcon", wintypes.HICON), ("iIcon", ctypes.c_int), ("dwAttributes", wintypes.DWORD),
                    ("szDisplayName", wintypes.WCHAR * 260), ("szTypeName", wintypes.WCHAR * 80)]
    shell = ctypes.WinDLL("shell32")
    ole = ctypes.WinDLL("ole32")
    user = ctypes.WinDLL("user32")
    shell.SHParseDisplayName.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), wintypes.DWORD, ctypes.c_void_p]
    shell.SHParseDisplayName.restype = ctypes.c_long
    shell.SHGetFileInfoW.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(FileInfo), ctypes.c_uint, ctypes.c_uint]
    shell.SHGetFileInfoW.restype = ctypes.c_size_t
    ole.CoTaskMemFree.argtypes = [ctypes.c_void_p]
    user.DestroyIcon.argtypes = [wintypes.HICON]
    pidl = ctypes.c_void_p()
    if shell.SHParseDisplayName("shell:AppsFolder\\" + app_id, None, ctypes.byref(pidl), 0, None) < 0:
        return QIcon()
    info = FileInfo()
    try:
        if shell.SHGetFileInfoW(pidl, 0, ctypes.byref(info), ctypes.sizeof(info), 0x00000008 | 0x00000100) and info.hIcon:
            try:
                image = QImage.fromHICON(int(info.hIcon))
                return QIcon(QPixmap.fromImage(image)) if not image.isNull() else QIcon()
            finally:
                user.DestroyIcon(info.hIcon)
        return QIcon()
    finally:
        ole.CoTaskMemFree(pidl)
