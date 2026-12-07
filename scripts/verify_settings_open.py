"""Check first-frame monitor placement and settings latency on connected displays.

Uses temporary settings and its own windows; never moves the user's pointer.
"""
import json
import os
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

os.environ["EDGEDOCK_NO_ICON_NETWORK"] = "1"
from PySide6.QtCore import QEvent, QObject
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from edgedock.controller import DockManager
from edgedock.model import Config, ConfigStore
from edgedock.ui import DockWindow, SettingsDialog, STYLE

app = QApplication([])
app.setStyle("Fusion")
app.setStyleSheet(STYLE)
app.setQuitOnLastWindowClosed(False)
screen_names = [screen.name() for screen in app.screens()]


class FirstFrame(QObject):
    def __init__(self):
        super().__init__()
        self.dock_shows = 0
        self.screen = None
        self.started = 0
        self.first_paint_ms = None
        self.positions = []

    def eventFilter(self, obj, event):
        if isinstance(obj, DockWindow) and event.type() == QEvent.Type.Show:
            self.dock_shows += 1
        if isinstance(obj, SettingsDialog):
            if event.type() == QEvent.Type.Show:
                assert obj.screen() == self.screen, "First frame used another monitor"
                assert self.screen.availableGeometry().contains(obj.geometry().center()), "Dialog started on another monitor"
                self.positions.append(list(obj.geometry().getRect()))
            if event.type() == QEvent.Type.Paint and self.first_paint_ms is None:
                self.first_paint_ms = (time.perf_counter()-self.started)*1000
        return False


observer = FirstFrame()
class ObservedSettings(SettingsDialog):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.installEventFilter(observer)

dialog_patch = patch("edgedock.ui.SettingsDialog", ObservedSettings)
dialog_patch.start()
samples = []
managers = []
with tempfile.TemporaryDirectory() as directory:
    # Also exercise a primary-only dock invoked from an auxiliary display,
    # and pinned settings that used to reveal every dock during startup.
    for mode, pinned in (("all", False), ("primary", True)):
        store = ConfigStore(Path(directory)/f"{mode}.json")
        manager = DockManager(Config(monitor_mode=mode, pinned=pinned), store,
                              create_tray=False, start_hidden=True)
        managers.append(manager)
        for dock in manager.docks.values():
            dock.poll.stop()
            dock.installEventFilter(observer)
        for screen_name in screen_names:
            screen = next(screen for screen in app.screens() if screen.name() == screen_name)
            observer.screen = screen
            observer.first_paint_ms = None
            observer.started = time.perf_counter()
            with patch("edgedock.controller.QCursor.pos", return_value=screen.geometry().center()):
                manager.open_settings()
            app.processEvents()
            QTest.qWait(10)
            assert observer.first_paint_ms is not None, "Settings never painted"
            assert all(not dock.isVisible() and not dock.expanded for dock in manager.docks.values())
            editor = next(dock._settings for dock in manager.docks.values() if dock._settings)
            samples.append({"screen": screen.name(), "dock_scope": mode, "pinned": pinned,
                            "first_paint_ms": round(observer.first_paint_ms, 1),
                            "first_geometry": observer.positions[-1]})
            if mode == "all" or screen_name == screen_names[-1]:
                editor.reject()
                app.processEvents()
    for manager in managers:
        manager.quitting = True
        for dock in manager.docks.values():
            dock.dispose()
        manager.docks.clear()
    app.processEvents()

assert observer.dock_shows == 0, "Opening settings revealed a dock"
dialog_patch.stop()
report = {"connected_monitors": len(screen_names), "unexpected_dock_show_events": observer.dock_shows,
          "samples": samples, "measurement": "Native Qt invocation to first paint; excludes process startup and physical input"}
path = Path(".local/settings-open-verification.json")
path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=True, indent=2))
