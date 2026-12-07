"""Render actual Qt widgets, not a generated mockup, for regression review."""
import sys
import os
os.environ["EDGEDOCK_NO_ICON_NETWORK"] = "1"
from pathlib import Path

from PySide6.QtCore import QMimeData, QUrl
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QApplication

from edgedock.model import Config, ConfigStore, Entry
from edgedock.ui import AppPickerDialog, DockWindow, EntryDialog, SettingsDialog, STYLE
from unittest.mock import patch

app = QApplication([])
app.setStyle("Fusion")
app.setStyleSheet(STYLE)
output = Path("docs")
output.mkdir(exist_ok=True)
dock = DockWindow(Config(mode="bar", pinned=True), ConfigStore(Path(".local/render.json")), create_tray=False)
dock.animation.setDuration(0)
dock.expand()
app.processEvents()
dock.grab().save(str(output / "sidebar.png"))
settings = SettingsDialog(dock)
settings.resize(700, 775)
settings.show()
app.processEvents()
settings.grab().save(str(output / "settings.png"))
settings.findChild(__import__('PySide6.QtWidgets', fromlist=['QTabWidget']).QTabWidget).setCurrentIndex(1)
app.processEvents()
settings.grab().save(str(output / "appearance-settings.png"))
settings.hide()
gear_settings = SettingsDialog(dock)
gear_settings.resize(700, 775)
gear_settings.show()
app.processEvents()
gear_settings.grab().save(str(output / "gear-settings.png"))
gear_settings.hide()
mime = QMimeData()
mime.setUrls([QUrl("https://example.com"), QUrl("https://www.naver.com"), QUrl("https://www.github.com")])
dock.import_mime(mime)
app.processEvents()
dock.grab().save(str(output / "sidebar-two-columns.png"))
dock.config.mode = "dial"
dock.apply_config()
app.processEvents()
dock.grab().save(str(output / "dial.png"))

entry_dialog = EntryDialog(dock)
entry_dialog.show()
app.processEvents()
entry_dialog.grab().save(str(output / "add-shortcut.png"))
entry_dialog.close()

with patch("edgedock.ui.InstalledAppsLoader.start"):
    picker = AppPickerDialog(dock)
picker.populate([
    Entry("계산기", "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App", "installed", "installed"),
    Entry("그림판", "Microsoft.Paint_8wekyb3d8bbwe!App", "installed", "installed"),
])
picker.show()
app.processEvents()
picker.grab().save(str(output / "installed-apps.png"))
picker.close()
dock._quitting = True
dock.handle.close()
dock.close()
