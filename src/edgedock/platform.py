"""Narrow Windows integration; user entries never pass through a command shell."""

from __future__ import annotations

import os
import subprocess
import sys
from collections import deque
from pathlib import Path

from PySide6.QtCore import QFileInfo, QTimer, QUrl
from PySide6.QtGui import QDesktopServices

from .model import Entry, validate_entry
from .placement import WindowPlacement, associated_executable, centered_bounds

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_LAUNCH_QUEUES = {}


def _enqueue_launch(key, run, on_error=None):
    queue = _LAUNCH_QUEUES.setdefault(key, deque())
    def execute(deferred=False):
        released = False
        def release():
            nonlocal released
            if released:
                return
            released = True
            queue.popleft()
            if queue:
                QTimer.singleShot(0, lambda: queue[0](True))
            else:
                _LAUNCH_QUEUES.pop(key, None)
        try:
            run(release)
        except Exception as error:
            release()
            if not deferred:
                raise
            if on_error:
                on_error(error)
            else:
                import traceback
                traceback.print_exception(error)
    queue.append(execute)
    if len(queue) == 1:
        execute()


def launch_entry(entry: Entry, source_window: int | None = None, *, on_error=None) -> None:
    entry = validate_entry(entry)
    expected = set()
    browser = ""
    if sys.platform == "win32" and source_window is not None:
        if entry.kind == "website":
            browser = associated_executable("https", protocol=True)
            expected = {Path(browser).name.casefold()} if browser else set()
        elif entry.kind == "folder":
            expected = {"explorer.exe"}
        elif entry.kind == "builtin":
            expected = {"calculatorapp.exe", "calculator.exe", "calc.exe"}
        elif entry.kind == "installed":
            expected = {"aumid:" + entry.target.casefold()}
        elif entry.kind != "installed":
            target = QFileInfo(entry.target).symLinkTarget() if entry.target.lower().endswith(".lnk") else entry.target
            if target:
                exe = target if target.lower().endswith(".exe") else associated_executable(Path(target).suffix)
                if exe:
                    name = Path(exe).name.casefold()
                    name = {"chrome_proxy.exe": "chrome.exe", "msedge_proxy.exe": "msedge.exe"}.get(name, name)
                    expected = {name}
    browser_name = Path(browser).name.casefold() if browser else ""
    # Browsers and Calculator explicitly support additional windows. Other
    # programs may activate an existing window instead; route that activation
    # to the invoking dock's monitor while still preferring any new window.
    require_new = (entry.kind in {"website", "builtin"}
                   or (entry.kind == "installed" and entry.target.casefold().startswith("microsoft.windowscalculator_")))
    def execute(release):
        placement = WindowPlacement(source_window, expected, require_new=require_new) if expected else None
        if placement:
            placement.window_ready.connect(release)
            placement.finished.connect(release)
            placement.start()
        try:
            _open_entry(entry, source_window, placement, browser, browser_name)
        except Exception:
            if placement:
                placement.cancel()
            raise
        if placement is None:
            release()
    # Wait only until a new window has its own HWND before starting the next
    # request for the same browser/calculator. Each observer then owns one HWND.
    serial_new_windows = bool(expected) and require_new
    if serial_new_windows:
        key = ("calculator",) if entry.kind != "website" else tuple(sorted(expected))
        _enqueue_launch(key, execute, on_error)
    else:
        execute(lambda: None)


def _open_entry(entry, source_window, placement, browser, browser_name):
    native = placement.native if placement else None
    if entry.kind == "website":
        if browser_name in {"chrome.exe", "msedge.exe", "brave.exe", "vivaldi.exe", "opera.exe", "firefox.exe"}:
            arguments = ["--new-window"]
            if native and browser_name != "firefox.exe":
                x, y, width, height = centered_bounds(placement.area, 1100, 800)
                arguments.extend([f"--window-position={x},{y}", f"--window-size={width},{height}"])
            arguments.append(entry.target)
            if native:
                native.shell_open(browser, source_window, arguments)
            else:
                subprocess.Popen([browser, *arguments], shell=False)
        elif native:
            native.shell_open(entry.target, source_window)
        elif not QDesktopServices.openUrl(QUrl(entry.target)):
            raise OSError("기본 브라우저로 주소를 열지 못했습니다.")
    elif entry.kind == "installed":
        if sys.platform != "win32":
            raise OSError("설치된 앱은 Windows에서 사용할 수 있습니다.")
        if native:
            native.shell_open("shell:AppsFolder\\" + entry.target, source_window)
        else:
            os.startfile("shell:AppsFolder\\" + entry.target)
    elif entry.kind == "builtin":
        if sys.platform != "win32":
            raise OSError("계산기 바로가기는 Windows에서 사용할 수 있습니다.")
        calculator = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "calc.exe"
        if native:
            native.shell_open(str(calculator), source_window)
        else:
            subprocess.Popen([str(calculator)], shell=False)
    elif sys.platform == "win32":
        if native:
            native.shell_open(entry.target, source_window)
        else:
            os.startfile(entry.target)
    elif not QDesktopServices.openUrl(QUrl.fromLocalFile(entry.target)):
        raise OSError("선택한 파일 또는 폴더를 열지 못했습니다.")


def startup_enabled() -> bool:
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, "EdgeDock")
        return True
    except FileNotFoundError:
        return False


def set_startup(enabled: bool) -> None:
    if sys.platform != "win32":
        raise OSError("Windows에서만 자동 시작을 설정할 수 있습니다.")
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if enabled:
            if getattr(sys, "frozen", False):
                command = subprocess.list2cmdline([sys.executable])
            else:
                pythonw = str(Path(sys.executable).with_name("pythonw.exe"))
                command = subprocess.list2cmdline([pythonw, "-m", "edgedock"])
            winreg.SetValueEx(key, "EdgeDock", 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, "EdgeDock")
            except FileNotFoundError:
                pass
