"""One process and shared configuration, with one dock per selected monitor."""
from __future__ import annotations

import copy

from PySide6.QtCore import QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from .icons import app_icon
from .ui import DockWindow
from .monitors import monitor_key, monitor_label
from .model import PROFILE_FIELDS


def selected_screens(config, screens, primary):
    if config.monitor_mode == "all":
        return list(screens)
    return [primary]


def share_primary_settings(config, primary_key):
    """One-time migration; later changes from any monitor are equally global."""
    if config.shared_settings and config.shared_entries:
        return config
    updated = copy.deepcopy(config)
    primary = config.for_monitor(primary_key)
    for field in PROFILE_FIELDS:
        setattr(updated, field, copy.deepcopy(getattr(primary, field)))
    updated.shared_entries = True
    updated.shared_settings = True
    updated.profiles = {}
    return updated


class MonitorStore:
    def __init__(self, manager, key, label):
        self.manager, self.key, self.label = manager, key, label
        self.path = manager.store.path

    def save(self, config):
        root = copy.deepcopy(self.manager.config)
        previous = copy.deepcopy(root)
        for field in PROFILE_FIELDS:
            setattr(root, field, copy.deepcopy(getattr(config, field)))
        root.shared_entries = True
        root.shared_settings = True
        root.profiles = {}
        root.monitor_names[self.key] = self.label
        root.monitor_mode = config.monitor_mode
        root.screen_name = config.screen_name
        root.monitor_key = config.monitor_key
        self.manager.store.save(root)
        self.manager.config = root
        self.manager.broadcast_settings(self.key, previous, root)
        self.manager.schedule_refresh()

    def load(self):
        return self.manager.config.for_monitor(self.key)


class DockManager:
    def __init__(self, config, store, *, create_tray=True, dock_factory=DockWindow, start_hidden=False):
        self.config, self.store = config, store
        self.docks = {}
        self.dock_factory = dock_factory
        self.pending = False
        self.quitting = False
        self.start_hidden = start_hidden
        primary = QApplication.primaryScreen()
        shared = share_primary_settings(config, monitor_key(primary) if primary else "")
        if shared is not config:
            self.store.save(shared)
            self.config = shared
        self.refresh()
        self.start_hidden = False
        self.tray = None
        if create_tray:
            self.tray = QSystemTrayIcon(app_icon())
            self.tray.setToolTip("Edge Icon Controller")
            menu = QMenu()
            menu.addAction("Show Edge Icon Controller", self.expand)
            menu.addAction("바로가기 추가", lambda: self.current_dock().add_entry())
            menu.addAction("설정", lambda: self.current_dock().open_settings())
            menu.addSeparator()
            menu.addAction("Quit Edge Icon Controller", self.quit)
            self.tray.setContextMenu(menu)
            self.tray.activated.connect(lambda reason: self.expand() if reason in
                                        (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick) else None)
            self.tray.show()
        application = QApplication.instance()
        application.screenAdded.connect(self.schedule_refresh)
        application.screenRemoved.connect(self.schedule_refresh)
        application.primaryScreenChanged.connect(self.schedule_refresh)

    def current_dock(self):
        under_pointer = QApplication.screenAt(QCursor.pos())
        if under_pointer and monitor_key(under_pointer) in self.docks:
            return self.docks[monitor_key(under_pointer)]
        primary = QApplication.primaryScreen()
        return self.docks.get(monitor_key(primary)) or next(iter(self.docks.values()))

    def changed(self, origin):
        self.schedule_refresh()

    def broadcast_settings(self, origin_key, previous, config):
        # Every visible dock updates immediately. Open modeless editors rebase
        # untouched controls while retaining changes the user has not saved.
        for key, dock in list(self.docks.items()):
            if key == origin_key:
                continue
            dock.config = config.for_monitor(key)
            if dock._settings is not None:
                dock._settings.merge_shared_settings(previous, config)
            dock.apply_config(notify=False)

    def schedule_refresh(self, *_):
        if not self.pending and not self.quitting:
            self.pending = True
            QTimer.singleShot(0, self.refresh)

    def refresh(self):
        self.pending = False
        if self.quitting:
            return
        if any(dock._settings is not None or dock.busy for dock in self.docks.values()):
            self.pending = True
            QTimer.singleShot(100, self.refresh)
            return
        screens = selected_screens(self.config, QApplication.screens(), QApplication.primaryScreen())
        wanted = {monitor_key(screen) for screen in screens if screen}
        for name in list(self.docks):
            if name not in wanted:
                dock = self.docks.pop(name)
                dock.dispose()
        for screen in screens:
            if screen is None:
                continue
            name = monitor_key(screen)
            if name not in self.docks:
                profile_store = MonitorStore(self, name, monitor_label(screen))
                dock = self.dock_factory(self.config.for_monitor(name), profile_store, create_tray=False,
                                         screen_name=screen.name(), monitor_identity=name,
                                         start_hidden=self.start_hidden)
                dock.configuration_changed.connect(self.changed)
                dock.on_quit = self.quit
                self.docks[name] = dock
            else:
                dock = self.docks[name]
                dock.screen_override = screen.name()
                dock.config = self.config.for_monitor(name)
                dock.apply_config(notify=False)

    def expand(self):
        self.current_dock().expand(activate=True)

    def open_settings(self):
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        self.current_dock().open_settings(screen=screen)

    def quit(self):
        self.quitting = True
        for dock in list(self.docks.values()):
            dock.dispose()
        if self.tray:
            self.tray.hide()
        QApplication.instance().quit()
