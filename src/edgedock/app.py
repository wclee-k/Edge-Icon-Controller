"""Application entry point, local configuration, and single-instance IPC."""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication

from . import __version__
from .model import ConfigStore
from .ui import DockWindow, STYLE
from .controller import DockManager


def config_path() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    return (Path(base) if base else Path.home() / ".config") / "EdgeDock" / "settings.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Edge Icon Controller")
    parser.add_argument("--config", type=Path, help="별도 설정 파일 경로")
    parser.add_argument("--settings", action="store_true", help="설정창부터 열기")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("EdgeDock.DesktopLauncher")
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Edge Icon Controller")
    app.setOrganizationName("EdgeDock")
    app.setApplicationVersion(__version__)
    app.setQuitOnLastWindowClosed(False)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    path = (args.config or config_path()).resolve()
    socket_name = "EdgeDock-" + hashlib.sha256(str(path).casefold().encode()).hexdigest()[:24]
    socket = QLocalSocket()
    socket.connectToServer(socket_name)
    if socket.waitForConnected(300):
        socket.write(b"settings" if args.settings else b"show")
        socket.waitForBytesWritten(300)
        socket.disconnectFromServer()
        return 0
    server = QLocalServer(app)
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    if not server.listen(socket_name):
        # Another launch may have acquired the server while the first connection failed.
        socket.connectToServer(socket_name)
        if socket.waitForConnected(500):
            socket.write(b"settings" if args.settings else b"show")
            socket.waitForBytesWritten(300)
            return 0
        raise RuntimeError("Edge Icon Controller를 시작하지 못했습니다. 실행 중인 프로그램을 확인해 주세요.")
    store = ConfigStore(path)
    config = store.load()
    manager = DockManager(config, store, start_hidden=args.settings)
    dock = manager.current_dock()
    app.setWindowIcon(dock.windowIcon())
    connections = []

    def show_existing():
        connection = server.nextPendingConnection()
        if connection is None:
            return
        connections.append(connection)

        def receive():
            command = bytes(connection.readAll())
            if command == b"settings":
                manager.open_settings()
            else:
                manager.expand()
            # Allow time to move from the app shortcut to its edge handle.
            active = manager.current_dock()
            active.busy += 1
            QTimer.singleShot(3000, lambda: setattr(active, "busy", max(0, active.busy - 1)))
            connection.disconnectFromServer()

        connection.readyRead.connect(receive)
        connection.disconnected.connect(lambda: connections.remove(connection) if connection in connections else None)
        connection.disconnected.connect(connection.deleteLater)
        if connection.bytesAvailable():
            receive()

    server.newConnection.connect(show_existing)
    if not args.settings:
        dock.expand()
        dock.busy += 1
        QTimer.singleShot(4500, lambda: setattr(dock, "busy", max(0, dock.busy - 1)))
    if not path.exists():
        dock.persist()
    if store.warning:
        QTimer.singleShot(500, lambda: dock.show_error("설정 복구 안내", store.warning))
    if args.settings:
        manager.open_settings()
    return app.exec()
