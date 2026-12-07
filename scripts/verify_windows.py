"""Native smoke checks on connected monitors; touches only its own temporary app windows."""
import json
import os
import tempfile
from pathlib import Path

os.environ["EDGEDOCK_NO_ICON_NETWORK"] = "1"
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget
from edgedock.controller import DockManager
from edgedock.model import Config, ConfigStore
from edgedock.monitors import monitor_key
from edgedock.placement import NativeWindows
from edgedock.ui import STYLE

if os.name != "nt":
    raise SystemExit("Windows only")
app = QApplication([])
app.setStyle("Fusion")
app.setStyleSheet(STYLE)
app.setQuitOnLastWindowClosed(False)
report = {"connected_monitors": len(app.screens())}
with tempfile.TemporaryDirectory() as directory:
    store = ConfigStore(Path(directory) / "settings.json")
    store.save(Config(mode="dial", monitor_mode="all"))
    manager = DockManager(store.load(), store, create_tray=False)
    assert len(manager.docks) == len(app.screens()), "Missing monitor dock"
    assert len(manager.docks) == len({monitor_key(s) for s in app.screens()}), "Monitor IDs collided"
    report["all_monitors_created_after_load"] = True
    geometry_checks = []
    for dock in manager.docks.values():
        dock.expand()
        QTest.qWait(190)
        initial = dock.geometry()
        screen = dock.selected_screen()
        assert screen.availableGeometry().contains(initial), "Dock outside its monitor"
        dock.collapse(force=True)
        for elapsed in (0, 40, 80, 120, 160, 170):
            dock.animation.setCurrentTime(elapsed)
            assert dock.geometry() == initial, "Hiding moved into adjacent monitor"
        assert not dock.isVisible()
        geometry_checks.append({"monitor": screen.name(), "geometry": list(initial.getRect()), "hide_stayed_inside": True})
    report["geometry_checks"] = geometry_checks
    origin = next(iter(manager.docks.values()))
    changed = origin.config
    changed.monitor_mode = "primary"
    origin.store.save(changed)
    QTest.qWait(40)
    assert len(manager.docks) == 1
    origin = next(iter(manager.docks.values()))
    changed = origin.config
    changed.monitor_mode = "all"
    origin.store.save(changed)
    QTest.qWait(40)
    assert len(manager.docks) == len(app.screens())
    assert store.load().monitor_mode == "all"
    report["primary_then_all_save_applied"] = True
    origin = next(iter(manager.docks.values()))
    from edgedock.model import Entry
    before = list(origin.config.entries)
    updated = Config.from_dict(origin.config.to_dict())
    updated.entries = list(reversed(updated.entries)) + [Entry("Shared probe", "https://example.org/shared", icon="letter")]
    origin.store.save(updated)
    QTest.qWait(40)
    expected_ids = [entry.id for entry in updated.entries]
    assert all([entry.id for entry in dock.config.entries] == expected_ids for dock in manager.docks.values())
    reloaded = store.load()
    assert all([entry.id for entry in reloaded.for_monitor(key).entries] == expected_ids for key in manager.docks)
    report["shared_shortcut_add_and_order_all_monitors"] = True
    origin = next(iter(manager.docks.values()))
    changed = Config.from_dict(origin.config.to_dict())
    changed.entries[-1].name = "Edited shared probe"
    removed_id = changed.entries.pop(0).id
    origin.store.save(changed)
    QTest.qWait(40)
    assert all(dock.config.entries[-1].name == "Edited shared probe" and
               removed_id not in {entry.id for entry in dock.config.entries} for dock in manager.docks.values())
    reloaded = store.load()
    assert all(reloaded.for_monitor(key).entries[-1].name == "Edited shared probe" and
               removed_id not in {entry.id for entry in reloaded.for_monitor(key).entries} for key in manager.docks)
    report["shared_shortcut_edit_and_delete_all_monitors"] = True
    primary_key = monitor_key(app.primaryScreen())
    secondary = next((dock for key, dock in manager.docks.items() if key != primary_key), next(iter(manager.docks.values())))
    changed = Config.from_dict(secondary.config.to_dict())
    changed.open_mode = "hover"
    changed.mode = "bar"
    changed.side = "left"
    changed.opacity = 73
    changed.dial_opacity = 30
    changed.y_ratio = .27
    changed.pinned = False
    secondary.store.save(changed)
    QTest.qWait(40)
    assert all(dock.config.profile_data() == changed.profile_data() for dock in manager.docks.values())
    reloaded = store.load()
    assert all(reloaded.for_monitor(key).profile_data() == changed.profile_data() for key in manager.docks)
    report["all_settings_saved_from_secondary_shared_and_reloaded"] = True
    report["shared_opening_mode"] = reloaded.open_mode
    # Direct native placement uses the source HWND's physical coordinates,
    # which must also work on mixed-DPI and negative-origin monitors.
    native = NativeWindows()
    probe = QWidget()
    probe.setWindowTitle("EdgeDock verification window")
    probe.resize(360, 240)
    probe.show()
    QTest.qWait(25)
    for dock in manager.docks.values():
        area = native.work_area(int(dock.winId()))
        assert native.place(int(probe.winId()), area)
        assert native.work_area(int(probe.winId())) == area
    report["native_window_placement_all_monitors"] = True
    probe.close()
    for dock in list(manager.docks.values()):
        dock.dispose()
    manager.docks.clear()
    manager.quitting = True
    QTest.qWait(40)
Path(".local").mkdir(exist_ok=True)
Path(".local/windows-verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=True, indent=2))
