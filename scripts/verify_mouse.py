"""Measure Qt reaction to injected pointer positions without moving the user's mouse."""
import json
import statistics
import time
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from edgedock.model import Config, ConfigStore
from edgedock.ui import DockWindow, STYLE

app = QApplication([])
app.setStyleSheet(STYLE)
app.setQuitOnLastWindowClosed(False)
dock = DockWindow(Config(open_mode="hover"), ConfigStore(Path(".local/mouse-probe-settings.json")), create_tray=False)
area = dock.selected_screen().availableGeometry()
point = [area.center()]
starts, finishes = [], []
with patch("edgedock.ui.QCursor.pos", side_effect=lambda: point[0]):
    for phase in (0, 15, 30, 45, 55, 25, 5, 40):
        point[0] = area.center()
        dock.check_pointer()
        QTest.qWait(phase + 5)
        point[0] = QPoint(area.right(), area.center().y())
        start = time.perf_counter()
        while not dock.expanded and time.perf_counter() - start < 1:
            QTest.qWait(2)
        assert dock.expanded, "Hover did not open"
        starts.append(round((time.perf_counter() - start) * 1000, 1))
        while dock.windowOpacity() < .99 and time.perf_counter() - start < 1:
            QTest.qWait(2)
        finishes.append(round((time.perf_counter() - start) * 1000, 1))
        dock.collapse(force=True)
        while dock.expanded:
            QTest.qWait(2)
    cancelled = 0
    for _ in range(16):
        point[0] = area.center()
        dock.check_pointer()
        point[0] = QPoint(area.right(), area.center().y())
        dock.check_pointer()
        QTest.qWait(25)
        point[0] = area.center()
        dock.check_pointer()
        assert not dock.expanded, "Quick edge pass opened unexpectedly"
        cancelled += 1
    # A stationary edge pointer outside the panel must not cause a hide/reopen loop.
    point[0] = QPoint(area.right(), area.top() + 2)
    dock.check_pointer()
    QTest.qWait(1000)
    assert dock.expanded and not dock.leave_timer.isActive()
    QTest.keyClick(dock, Qt.Key.Key_Escape)
    QTest.qWait(500)
    assert not dock.expanded and not dock.hover_timer.isActive()
report = {
    "method": "Native Qt event loop; injected cursor coordinates, not physical input latency",
    "poll_ms": dock.poll.interval(), "dwell_ms": dock.hover_timer.interval(),
    "hover_open_start_ms": starts, "fully_visible_ms": finishes,
    "median_open_ms": statistics.median(starts), "worst_open_ms": max(starts),
    "median_fully_visible_ms": statistics.median(finishes),
    "quick_passes_cancelled": cancelled, "stationary_edge_and_escape_passed": True,
}
Path(".local").mkdir(exist_ok=True)
Path(".local/mouse-response-verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report))
dock.dispose()
QTest.qWait(10)
