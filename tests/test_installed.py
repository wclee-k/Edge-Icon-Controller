import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["EDGEDOCK_NO_ICON_NETWORK"] = "1"

import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog

from edgedock.installed import catalog_entries
from edgedock.model import Entry, validate_entry
from edgedock.platform import launch_entry
from edgedock.ui import AppPickerDialog, EntryDialog

APP = QApplication.instance() or QApplication([])


class InstalledTests(unittest.TestCase):
    def test_catalog_merges_shortcuts_and_store_apps_without_duplicates(self):
        records = [{"Name": "Editor", "AppID": "Editor.Desktop"},
                   {"Name": "Calculator", "AppID": "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"},
                   {"Name": "Bad", "AppID": "bad;launch"}]
        entries = catalog_entries(records, [Path("C:/Apps/Editor.lnk")])
        self.assertEqual([e.name for e in entries], ["Calculator", "Editor"])
        self.assertEqual(entries[1].icon, "native")
        self.assertEqual(entries[0].icon, "installed")

    def test_catalog_id_cannot_be_command_or_url(self):
        for target in ("../app", "https://example.com", "app & command", "app\ncommand", "app;command"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                validate_entry(Entry("Bad", target, "installed"))
        entry = validate_entry(Entry("Calculator", "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App", "installed"))
        with patch("edgedock.platform.os.startfile", create=True) as launch:
            launch_entry(entry)
            launch.assert_called_once_with("shell:AppsFolder\\" + entry.target)

    def test_app_grid_search_and_click_selects_without_launching(self):
        entries = [Entry("Windows Calculator", "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App", "installed", "letter"),
                   Entry("Editor", "Editor.Desktop", "installed", "letter")]
        with patch("edgedock.ui.InstalledAppsLoader.start"), patch("edgedock.ui.launch_entry") as launch:
            dialog = AppPickerDialog()
            dialog.populate(entries)
            dialog.show()
            APP.processEvents()
            dialog.search.setText("calculator")
            self.assertFalse(dialog.apps_list.item(0).isHidden())
            self.assertTrue(dialog.apps_list.item(1).isHidden())
            rect = dialog.apps_list.visualItemRect(dialog.apps_list.item(0))
            QTest.mouseClick(dialog.apps_list.viewport(), Qt.MouseButton.LeftButton, pos=rect.center())
            self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
            self.assertEqual(dialog.selected_entry.target, entries[0].target)
            launch.assert_not_called()

    def test_nine_dot_button_adds_picked_app(self):
        selected = Entry("Calculator", "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App", "installed", "installed")
        class FakePicker:
            selected_entry = selected
            def __init__(self, _parent): pass
            def exec(self): return QDialog.DialogCode.Accepted
        dialog = EntryDialog()
        with patch("edgedock.ui.AppPickerDialog", FakePicker):
            QTest.mouseClick(dialog.apps_button, Qt.MouseButton.LeftButton)
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(dialog.result_entry.target, selected.target)


if __name__ == "__main__":
    unittest.main()
