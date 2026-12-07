import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["EDGEDOCK_NO_ICON_NETWORK"] = "1"

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QEvent, QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QColor, QIcon, QPixmap, QDragEnterEvent, QDragMoveEvent, QDropEvent, QMouseEvent, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QToolButton

from edgedock.drop import entries_from_mime
from edgedock.model import Config, ConfigStore, Entry
from edgedock.platform import launch_entry
from edgedock.ui import DockWindow, EntryDialog, SettingsDialog, STYLE

APP = QApplication.instance() or QApplication([])
APP.setStyle("Fusion")
APP.setStyleSheet(STYLE)


class DropTests(unittest.TestCase):
    def test_files_folder_url_and_website_preserve_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            program = root / "Editor.lnk"
            program.write_bytes(b"test shortcut")
            document = root / "memo.txt"
            document.write_text("keep me")
            shortcut = root / "검색.url"
            shortcut.write_text("[InternetShortcut]\nURL=https://example.com/search?q=100%25\n", encoding="utf-16")
            mime = QMimeData()
            mime.setUrls([QUrl.fromLocalFile(str(p)) for p in (program, document, root, shortcut)] + [QUrl("https://chatgpt.com")])
            entries, errors = entries_from_mime(mime)
            self.assertFalse(errors)
            self.assertEqual([e.kind for e in entries], ["application", "file", "folder", "website", "website"])
            self.assertEqual(entries[-1].icon, "openai")
            self.assertEqual(entries[3].target, "https://example.com/search?q=100%25")
            self.assertTrue(program.exists())
            self.assertEqual(document.read_text(), "keep me")

    def test_bad_url_shortcut_is_not_imported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.url"
            path.write_text("[InternetShortcut]\nURL=javascript:alert(1)")
            mime = QMimeData()
            mime.setUrls([QUrl.fromLocalFile(str(path))])
            entries, errors = entries_from_mime(mime)
            self.assertFalse(entries)
            self.assertTrue(errors)


class UiTests(unittest.TestCase):
    def test_automatic_website_preview_and_saved_entry_use_the_same_site_icon(self):
        from edgedock.favicons import FaviconStore
        store = FaviconStore(Path(self.temp.name)/"icons", network=False)
        image = QPixmap(64, 64)
        image.fill(QColor("#bd351d"))
        store.icons["https://example.test/"] = QIcon(image)
        with patch.object(APP, "_edgedock_favicons", store, create=True):
            dialog = EntryDialog(self.dock)
            dialog.name_edit.setText("Site")
            dialog.target_edit.setText("example.test")
            dialog.update_preview()
            self.assertEqual(dialog.preview.pixmap().toImage().pixelColor(20,20).name(), "#bd351d")
            dialog.accept()
            self.assertEqual(dialog.result_entry.icon, "auto")
            self.assertEqual(dialog.result_entry.target, "https://example.test")
            settings = SettingsDialog(self.dock)
            settings.include_entries([dialog.result_entry])
            with patch("edgedock.ui.startup_enabled", return_value=False):
                settings.accept()
            self.assertEqual(self.store.load().entries[-1].icon, "auto")
        store.deleteLater()

    def test_opening_settings_does_not_reveal_a_hidden_dock(self):
        self.dock.collapse(force=True)
        APP.processEvents()
        screen = self.dock.selected_screen()
        first_show = []
        original_show = SettingsDialog.show
        def show(dialog):
            first_show.append(dialog.geometry().center())
            original_show(dialog)
        with patch.object(SettingsDialog, "show", show):
            self.dock.open_settings()
        self.assertEqual(len(first_show), 1)
        self.assertTrue(screen.availableGeometry().contains(first_show[0]))
        self.assertFalse(self.dock.expanded)
        self.assertFalse(self.dock.isVisible())
        self.assertTrue(self.dock._settings.isVisible())
        self.dock._settings.reject()

    def test_shared_refresh_keeps_fade_progress(self):
        self.dock.setWindowOpacity(.35)
        self.dock.apply_config(notify=False)
        self.assertAlmostEqual(self.dock.windowOpacity(), .35, delta=.01)

    def test_settings_only_start_keeps_pinned_docks_hidden(self):
        dock = DockWindow(Config(pinned=True), self.store, create_tray=False, start_hidden=True)
        try:
            self.assertFalse(dock.isVisible())
            self.assertFalse(dock.expanded)
        finally:
            dock.dispose()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        from edgedock.favicons import FaviconStore
        self.site_icons = FaviconStore(Path(self.temp.name)/"icons", network=False)
        self.icon_patch = patch.object(APP, "_edgedock_favicons", self.site_icons, create=True)
        self.icon_patch.start()
        self.store = ConfigStore(Path(self.temp.name) / "settings.json")
        self.dock = DockWindow(Config(mode="bar", pinned=True), self.store, create_tray=False)
        self.dock.animation.setDuration(0)
        self.dock.expand()
        APP.processEvents()

    def tearDown(self):
        self.dock._quitting = True
        self.dock.poll.stop()
        self.dock.handle.close()
        self.dock.close()
        self.dock.deleteLater()
        self.icon_patch.stop()
        self.site_icons.deleteLater()
        APP.processEvents()
        self.temp.cleanup()

    def test_six_entries_match_single_column_and_labels_fit(self):
        self.assertEqual(self.dock.width(), 88)
        self.assertEqual(len(self.dock.launch_buttons), 6)
        for button in self.dock.launch_buttons:
            self.assertEqual(button.height(), 76)
        self.assertFalse(self.dock.settings_button.icon().isNull())

    def test_seventh_entry_switches_to_two_columns_and_persists(self):
        mime = QMimeData()
        mime.setUrls([QUrl("https://example.com")])
        self.dock.import_mime(mime)
        APP.processEvents()
        self.assertEqual(self.dock.width(), 164)
        self.assertEqual(len(self.store.load().entries), 7)
        self.assertGreater(self.dock.launch_buttons[1].x(), self.dock.launch_buttons[0].x())
        self.assertEqual(self.dock.launch_buttons[1].y(), self.dock.launch_buttons[0].y())
        self.dock.import_mime(mime)
        self.assertEqual(len(self.dock.config.entries), 7)

    def test_drop_is_copy_not_move(self):
        mime = QMimeData()
        mime.setUrls([QUrl("https://example.net")])
        enter = QDragEnterEvent(QPoint(20, 50), Qt.DropAction.CopyAction | Qt.DropAction.MoveAction,
                                mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(self.dock, enter)
        drop = QDropEvent(QPointF(20, 50), Qt.DropAction.CopyAction | Qt.DropAction.MoveAction,
                          mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(self.dock, drop)
        self.assertTrue(drop.isAccepted())
        self.assertEqual(drop.dropAction(), Qt.DropAction.CopyAction)
        self.assertEqual(len(self.dock.config.entries), 7)

    def test_pin_prevents_hiding_and_handle_can_restore(self):
        self.dock.collapse()
        self.assertTrue(self.dock.expanded)
        self.dock.config.pinned = False
        self.dock.collapse()
        APP.processEvents()
        self.assertFalse(self.dock.expanded)
        self.assertFalse(self.dock.isVisible())
        self.dock.expand()
        APP.processEvents()
        self.assertTrue(self.dock.expanded)

    def test_move_and_link_only_offers_are_rejected_on_panel_and_handle(self):
        for target in (self.dock, self.dock.handle):
            for action in (Qt.DropAction.MoveAction, Qt.DropAction.LinkAction):
                with self.subTest(target=type(target).__name__, action=action):
                    mime = QMimeData()
                    mime.setUrls([QUrl("https://example.net/move-test")])
                    enter = QDragEnterEvent(QPoint(5, 10), action, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
                    move = QDragMoveEvent(QPoint(5, 10), action, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
                    drop = QDropEvent(QPointF(5, 10), action, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
                    target.dragEnterEvent(enter)
                    target.dragMoveEvent(move)
                    target.dropEvent(drop)
                    self.assertFalse(enter.isAccepted())
                    self.assertFalse(move.isAccepted())
                    self.assertFalse(drop.isAccepted())
                    self.assertEqual(len(self.dock.config.entries), 6)

    def test_handle_hover_does_not_open_but_click_and_esc_work(self):
        self.dock.config.pinned = False
        self.dock.collapse(force=True)
        APP.processEvents()
        self.dock.handle.enterEvent(QEvent(QEvent.Type.Enter))
        self.assertFalse(self.dock.expanded)
        QTest.mouseClick(self.dock.handle, Qt.MouseButton.LeftButton)
        APP.processEvents()
        self.assertTrue(self.dock.expanded)
        self.dock.config.pinned = True
        self.dock.busy = 1  # Startup/import grace must not swallow Escape.
        QTest.keyClick(self.dock, Qt.Key.Key_Escape)
        APP.processEvents()
        self.assertFalse(self.dock.expanded)

    def test_handle_only_appears_near_selected_screen_edge(self):
        self.dock.config.pinned = False
        self.dock.collapse(force=True)
        APP.processEvents()
        area = self.dock.selected_screen().availableGeometry()
        with patch("edgedock.ui.QCursor.pos", return_value=area.center()):
            self.dock.update_handle_visibility()
            self.assertFalse(self.dock.handle.isVisible())
        with patch("edgedock.ui.QCursor.pos", return_value=QPoint(area.right(), area.center().y())):
            self.dock.update_handle_visibility()
            self.assertTrue(self.dock.handle.isVisible())

    def test_hover_mode_opens_and_escape_waits_until_pointer_leaves(self):
        self.dock.config.open_mode = "hover"
        self.dock.config.pinned = False
        self.dock.collapse(force=True)
        area = self.dock.selected_screen().availableGeometry()
        edge = QPoint(area.right(), area.center().y())
        with patch("edgedock.ui.QCursor.pos", return_value=area.center()):
            self.dock.check_pointer()
        with patch("edgedock.ui.QCursor.pos", return_value=edge):
            self.dock.check_pointer()
            self.assertTrue(self.dock.hover_timer.isActive())
            QTest.qWait(260)
            self.assertTrue(self.dock.expanded)
            QTest.keyClick(self.dock, Qt.Key.Key_Escape)
            self.dock.check_pointer()
            QTest.qWait(300)
            self.assertFalse(self.dock.expanded)
            self.assertFalse(self.dock.hover_timer.isActive())
        with patch("edgedock.ui.QCursor.pos", return_value=area.center()):
            self.dock.check_pointer()
        with patch("edgedock.ui.QCursor.pos", return_value=edge):
            self.dock.check_pointer()
            QTest.qWait(260)
            self.assertTrue(self.dock.expanded)

    def test_hover_open_is_cancelled_if_pointer_leaves_or_mode_changes(self):
        self.dock.config.pinned = False
        self.dock.config.open_mode = "hover"
        self.dock.collapse(force=True)
        area = self.dock.selected_screen().availableGeometry()
        with patch("edgedock.ui.QCursor.pos", return_value=area.center()):
            self.dock.check_pointer()
        edge = QPoint(area.right(), area.center().y())
        with patch("edgedock.ui.QCursor.pos", return_value=edge):
            self.dock.check_pointer()
        with patch("edgedock.ui.QCursor.pos", return_value=area.center()):
            self.dock.open_from_hover()
            self.assertFalse(self.dock.expanded)
        self.dock.config.open_mode = "click"
        with patch("edgedock.ui.QCursor.pos", return_value=edge):
            self.dock.open_from_hover()
            self.assertFalse(self.dock.expanded)

    def test_hover_stays_open_at_edge_away_from_dock_and_hides_after_leaving(self):
        self.dock.config.pinned = False
        self.dock.config.open_mode = "hover"
        self.dock.collapse(force=True)
        area = self.dock.selected_screen().availableGeometry()
        with patch("edgedock.ui.QCursor.pos", return_value=area.center()):
            self.dock.check_pointer()
        far_edge = QPoint(area.right(), area.top() + 2)
        self.assertFalse(self.dock.geometry().contains(far_edge))
        with patch("edgedock.ui.QCursor.pos", return_value=far_edge):
            self.dock.check_pointer()
            QTest.qWait(900)
            self.assertTrue(self.dock.expanded)
            self.assertFalse(self.dock.leave_timer.isActive())
        with patch("edgedock.ui.QCursor.pos", return_value=area.center()):
            self.dock.check_pointer()
            QTest.qWait(800)
            self.assertFalse(self.dock.expanded)
    def test_open_mode_setting_saves_with_compatible_default(self):
        self.assertEqual(Config().open_mode, "click")
        dialog = SettingsDialog(self.dock)
        dialog.open_mode_combo.setCurrentIndex(dialog.open_mode_combo.findData("hover"))
        with patch("edgedock.ui.startup_enabled", return_value=False):
            dialog.accept()
        self.assertEqual(self.store.load().open_mode, "hover")

    def test_opaque_and_auto_hide_defaults(self):
        self.assertEqual(Config().opacity, 100)
        self.assertTrue(Config().auto_hide)
        self.assertEqual(self.dock.windowOpacity(), 1.0)

    def test_drag_hover_handle_reveals_without_launching(self):
        self.dock.config.pinned = False
        self.dock.collapse(force=True)
        APP.processEvents()
        mime = QMimeData()
        mime.setUrls([QUrl("https://example.net/drop")])
        event = QDragEnterEvent(QPoint(5, 10), Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        with patch("edgedock.ui.launch_entry") as launch:
            self.dock.handle.dragEnterEvent(event)
            self.assertTrue(event.isAccepted())
            self.assertTrue(self.dock.expanded)
            launch.assert_not_called()

    def test_many_entries_scroll_inside_work_area(self):
        self.dock.config.entries = [Entry(f"Item {i}", f"https://example.com/{i}") for i in range(30)]
        self.dock.apply_config()
        APP.processEvents()
        self.assertLess(self.dock.height(), self.dock.selected_screen().availableGeometry().height())
        self.assertGreater(self.dock.scroll.verticalScrollBar().maximum(), 0)
        self.assertEqual(self.dock.width(), 164)

    def test_settings_cancel_does_not_mutate_and_reorder_saves(self):
        original_ids = [e.id for e in self.dock.config.entries]
        dialog = SettingsDialog(self.dock)
        dialog.entries_list.setCurrentRow(1)
        dialog.move_entry(-1)
        dialog.reject()
        self.assertEqual([e.id for e in self.dock.config.entries], original_ids)
        with patch("edgedock.ui.startup_enabled", return_value=False):
            dialog = SettingsDialog(self.dock)
            dialog.entries_list.setCurrentRow(1)
            dialog.move_entry(-1)
            dialog.accept()
        self.assertEqual(self.store.load().entries[0].id, original_ids[1])

    def test_entry_validation_prevents_invalid_save(self):
        dialog = EntryDialog(self.dock)
        dialog.name_edit.setText("Bad link")
        dialog.target_edit.setText("javascript:alert(1)")
        dialog.accept()
        self.assertIsNone(dialog.result_entry)
        self.assertTrue(dialog.error_label.text())
        dialog.target_edit.setText("example.org")
        dialog.accept()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(dialog.result_entry.target, "https://example.org")

    def test_click_opens_exact_website(self):
        with patch("edgedock.platform.associated_executable", return_value=""), patch("edgedock.platform.QDesktopServices.openUrl", return_value=True) as open_url:
            QTest.mouseClick(self.dock.launch_buttons[1], Qt.MouseButton.LeftButton)
            self.assertEqual(open_url.call_args.args[0].toString(), "https://www.youtube.com")

    def test_dial_mode_rotates_without_launching(self):
        self.dock.config.mode = "dial"
        self.dock.apply_config()
        APP.processEvents()
        self.assertEqual(self.dock.width(), 260)
        surface = self.dock.dial_surface
        self.assertIsNotNone(surface)
        previous = surface.buttons[0].pos()
        surface.animation.setDuration(0)
        with patch("edgedock.ui.launch_entry") as launch:
            surface.rotate(1)
            APP.processEvents()
            self.assertEqual(surface.get_position(), 1.0)
            self.assertNotEqual(surface.buttons[0].pos(), previous)
            launch.assert_not_called()
        self.dock.config.mode = "bar"
        self.dock.apply_config()
        APP.processEvents()
        self.assertEqual(self.dock.width(), 88)
        self.assertIsNone(self.dock.dial_surface)


    def test_green_and_automatic_site_icon_are_available(self):
        dialog = EntryDialog(self.dock)
        self.assertEqual(dialog.icon_combo.currentData(), "auto")
        self.assertGreaterEqual(dialog.color_combo.findData("#03c75a"), 0)
        dialog.name_edit.setText("NAVER")
        dialog.target_edit.setText("https://www.naver.com")
        dialog.accept()
        self.assertEqual(dialog.result_entry.icon, "auto")
        from edgedock.icons import entry_icon
        image = entry_icon(dialog.result_entry).pixmap(40, 40).toImage()
        green_pixels = sum(image.pixelColor(x, y).name() == "#03c75a" for x in range(image.width()) for y in range(image.height()))
        self.assertGreater(green_pixels, 100)

    def test_settings_accept_external_copy_drop_and_cancel_keeps_original(self):
        dialog = SettingsDialog(self.dock)
        dialog.show()
        mime = QMimeData()
        mime.setUrls([QUrl("https://www.naver.com")])
        target = dialog.entries_list.viewport()
        enter = QDragEnterEvent(QPoint(20, 50), Qt.DropAction.CopyAction | Qt.DropAction.MoveAction,
                                mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(target, enter)
        drop = QDropEvent(QPointF(20, 50), Qt.DropAction.CopyAction | Qt.DropAction.MoveAction,
                          mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(target, drop)
        self.assertTrue(drop.isAccepted())
        self.assertEqual(drop.dropAction(), Qt.DropAction.CopyAction)
        self.assertEqual(dialog.entries_list.count(), 7)
        dialog.reject()
        self.assertEqual(len(self.dock.config.entries), 6)

    def test_panel_drop_while_settings_open_survives_save(self):
        self.dock.open_settings()
        dialog = self.dock._settings
        self.assertFalse(dialog.isModal())
        dialog.entries_list.takeItem(0)
        mime = QMimeData()
        mime.setUrls([QUrl("https://www.naver.com")])
        self.dock.import_mime(mime)
        self.assertEqual(dialog.entries_list.count(), 6)
        with patch("edgedock.ui.startup_enabled", return_value=False):
            dialog.accept()
        loaded = self.store.load()
        self.assertEqual(len(loaded.entries), 6)
        self.assertEqual(loaded.entries[-1].name, "NAVER")
        self.assertNotIn("ChatGPT", [e.name for e in loaded.entries])
        self.assertIsNone(self.dock._settings)

    def test_blank_panel_drag_moves_and_saves_height(self):
        start = self.dock.geometry().center()
        previous = self.dock.config.y_ratio
        for kind, y, buttons in ((QEvent.Type.MouseButtonPress, 0, Qt.MouseButton.LeftButton),
                                  (QEvent.Type.MouseMove, -60, Qt.MouseButton.LeftButton),
                                  (QEvent.Type.MouseButtonRelease, -60, Qt.MouseButton.NoButton)):
            event = QMouseEvent(kind, QPointF(2, 40), QPointF(start + QPoint(0, y)),
                                Qt.MouseButton.LeftButton if kind != QEvent.Type.MouseMove else Qt.MouseButton.NoButton,
                                buttons, Qt.KeyboardModifier.NoModifier)
            QApplication.sendEvent(self.dock, event)
        self.assertLess(self.dock.config.y_ratio, previous)
        self.assertEqual(self.store.load().y_ratio, self.dock.config.y_ratio)
        self.assertEqual(self.dock.busy, 0)

    def test_shared_changes_merge_into_other_monitor_settings_without_losing_draft(self):
        import copy
        from edgedock.controller import DockManager
        from types import SimpleNamespace
        draft = SettingsDialog(self.dock)
        self.dock._settings = draft
        previous_config = copy.deepcopy(self.dock.config)
        previous = copy.deepcopy(previous_config.entries)
        # A private, unsaved edit must survive a change made on the other monitor.
        pending = copy.deepcopy(previous[0])
        pending.name = "Unsaved local name"
        draft.sync_dock_entry(pending)
        incoming = copy.deepcopy(previous[1:])
        incoming[0].name = "Updated on another monitor"
        added = Entry("New shared app", "https://example.org/shared", icon="letter")
        incoming.append(added)
        manager = SimpleNamespace(docks={"other-monitor": self.dock})
        incoming_config = copy.deepcopy(previous_config)
        incoming_config.entries = incoming
        DockManager.broadcast_settings(manager, "source-monitor", previous_config, incoming_config)
        self.assertEqual(self.dock.config.entries, incoming)
        self.assertNotIn(previous[0].id, [e.id for e in draft.ordered_entries()])
        self.assertEqual(draft.ordered_entries()[0].name, "Updated on another monitor")
        self.assertEqual(draft.ordered_entries()[-1].id, added.id)
        with patch("edgedock.ui.startup_enabled", return_value=False):
            draft.accept()
        self.dock._settings = None
        self.assertEqual(self.store.load().entries, incoming)

    def test_shared_draft_preserves_unrelated_edits_and_unsaved_reordering(self):
        import copy
        previous = copy.deepcopy(self.dock.config.entries)
        draft = SettingsDialog(self.dock)
        changed = copy.deepcopy(previous[0])
        changed.name = "Unsaved local name"
        draft.sync_dock_entry(changed)
        draft.entries_list.setCurrentRow(1)
        draft.move_entry(-1)
        incoming = copy.deepcopy(previous)
        incoming.append(Entry("New remote", "https://example.org/new", icon="letter"))
        draft.merge_shared_entries(previous, incoming)
        entries = draft.ordered_entries()
        self.assertEqual(entries[0].id, previous[1].id)
        self.assertEqual(entries[1].name, "Unsaved local name")
        self.assertEqual(entries[-1].id, incoming[-1].id)

    def test_global_settings_rebase_untouched_controls_and_keep_local_draft(self):
        import copy
        from edgedock.controller import DockManager
        from types import SimpleNamespace
        previous = copy.deepcopy(self.dock.config)
        dialog = SettingsDialog(self.dock)
        self.dock._settings = dialog
        dialog.opacity_slider.setValue(90)  # Deliberate, unsaved local change.
        incoming = copy.deepcopy(previous)
        incoming.open_mode = "hover"
        incoming.mode = "dial"
        incoming.side = "left"
        incoming.opacity = 73
        incoming.dial_opacity = 30
        incoming.y_ratio = .27
        incoming.pinned = False
        incoming.auto_hide = False
        incoming.monitor_mode = "all"
        DockManager.broadcast_settings(SimpleNamespace(docks={"secondary": self.dock}), "origin", previous, incoming)
        self.assertEqual(self.dock.config.profile_data(), incoming.profile_data())
        self.assertEqual(dialog.open_mode_combo.currentData(), "hover")
        self.assertEqual(dialog.mode_combo.currentData(), "dial")
        self.assertEqual(dialog.opacity_slider.value(), 90)
        self.assertEqual(dialog.dial_opacity_slider.value(), 30)
        with patch("edgedock.ui.startup_enabled", return_value=False):
            dialog.accept()
        self.dock._settings = None
        saved = self.store.load()
        self.assertEqual((saved.open_mode, saved.mode, saved.side, saved.y_ratio), ("hover", "dial", "left", .27))
        self.assertEqual(saved.opacity, 90)

    def test_saving_an_unchanged_open_editor_does_not_revert_remote_opening_mode(self):
        import copy
        previous = copy.deepcopy(self.dock.config)
        dialog = SettingsDialog(self.dock)
        incoming = copy.deepcopy(previous)
        incoming.open_mode = "hover"
        incoming.mode = "dial"
        dialog.merge_shared_settings(previous, incoming)
        self.dock.config = incoming
        with patch("edgedock.ui.startup_enabled", return_value=False):
            dialog.accept()
        self.assertEqual(self.store.load().open_mode, "hover")
        self.assertEqual(self.store.load().mode, "dial")

    def test_draft_only_item_keeps_its_position_during_remote_changes(self):
        import copy
        for save_draft in (True, False):
            with self.subTest(save_draft=save_draft):
                previous = copy.deepcopy(self.dock.config.entries)
                draft = SettingsDialog(self.dock)
                local = Entry("Draft-only app", "https://example.org/local", icon="letter")
                draft.append_item(local)
                draft.entries_list.setCurrentRow(draft.entries_list.count() - 1)
                while draft.entries_list.currentRow() > 1:
                    draft.move_entry(-1)
                incoming = copy.deepcopy(previous)
                incoming[2].name = "Remote edit"
                incoming.pop(1)
                remote = Entry("Remote add", "https://example.org/remote", icon="letter")
                incoming.append(remote)
                self.dock.config.entries = incoming
                self.store.save(self.dock.config)
                draft.merge_shared_entries(previous, incoming)
                self.assertEqual(draft.ordered_entries()[1].id, local.id)
                self.assertEqual(draft.ordered_entries()[2].name, "Remote edit")
                if save_draft:
                    with patch("edgedock.ui.startup_enabled", return_value=False):
                        draft.accept()
                else:
                    draft.reject()
                ids = [e.id for e in self.store.load().entries]
                self.assertEqual(local.id in ids, save_draft)
                self.assertIn(remote.id, ids)

    def test_gear_opens_same_full_settings_as_start_menu_without_dock_plus(self):
        QTest.mouseClick(self.dock.settings_button, Qt.MouseButton.LeftButton)
        dialog = self.dock._settings
        self.assertTrue(dialog.tabs.isTabVisible(0))
        self.assertEqual(dialog.tabs.currentIndex(), 0)
        self.assertEqual(set(self.dock.findChildren(QToolButton, options=Qt.FindChildOption.FindDirectChildrenOnly)),
                         {self.dock.pin_button, self.dock.settings_button})
        self.dock.open_settings()  # Same full-editor route used by Start-menu IPC.
        self.assertIs(self.dock._settings, dialog)
        self.assertTrue(dialog.tabs.isTabVisible(0))
        self.assertEqual(dialog.tabs.currentIndex(), 0)
        dialog.reject()

    def test_dial_control_boxes_match_and_removed_plus_area_is_click_through(self):
        self.dock.config.mode = "dial"
        self.dock.apply_config()
        APP.processEvents()
        top = self.dock.dial_control_rect(self.dock.pin_button)
        bottom = self.dock.dial_control_rect(self.dock.settings_button)
        self.assertEqual(top.size(), bottom.size())
        self.assertLess(bottom.width(), 50)
        self.assertEqual(top.x(), bottom.x())
        for button in (self.dock.pin_button, self.dock.settings_button):
            self.assertTrue(self.dock.mask().contains(button.geometry().center()))
        self.assertFalse(self.dock.mask().contains(QPoint(self.dock.width() - 70, round(top.center().y()))))
        self.assertFalse(self.dock.mask().contains(QPoint(self.dock.width() - 70, round(bottom.center().y()))))

    def test_full_settings_can_add_from_installed_catalog_without_duplicate(self):
        selected = Entry("Picked app", "Test.App!Main", "installed", "letter")
        class FakePicker:
            selected_entry = selected
            def __init__(self, _parent): pass
            def exec(self): return QDialog.DialogCode.Accepted
        dialog = SettingsDialog(self.dock)
        initial = dialog.entries_list.count()
        with patch("edgedock.ui.AppPickerDialog", FakePicker):
            dialog.add_installed_app()
            dialog.add_installed_app()
        self.assertEqual(dialog.entries_list.count(), initial + 1)
        self.assertEqual(dialog.ordered_entries()[-1].target, selected.target)
        dialog.reject()

    def test_dock_mutations_survive_modeless_settings_save_and_cancel(self):
        import copy
        from PySide6.QtWidgets import QMessageBox
        for save_draft in (True, False):
            with self.subTest(save_draft=save_draft):
                self.dock.config = Config(pinned=True)
                self.dock.apply_config()
                original = copy.deepcopy(self.dock.config.entries)
                self.dock.open_settings()
                draft = self.dock._settings
                draft.entries_list.setCurrentRow(1)
                draft.move_entry(-1)
                added = Entry("Added from dock", "https://example.org/added", icon="letter")
                edited = copy.deepcopy(original[1])
                edited.name = "Edited from dock"
                with patch("edgedock.ui.EntryDialog") as editor:
                    editor.return_value.exec.return_value = QDialog.DialogCode.Accepted
                    editor.return_value.result_entry = added
                    self.dock.add_entry()
                    editor.return_value.result_entry = edited
                    self.dock.edit_entry(edited.id)
                with patch("edgedock.ui.QMessageBox.question", return_value=QMessageBox.StandardButton.Yes):
                    self.dock.remove_entry(original[2].id)
                if save_draft:
                    with patch("edgedock.ui.startup_enabled", return_value=False):
                        draft.accept()
                else:
                    draft.reject()
                entries = self.store.load().entries
                self.assertIn(added.id, [e.id for e in entries])
                self.assertEqual(next(e.name for e in entries if e.id == edited.id), edited.name)
                self.assertNotIn(original[2].id, [e.id for e in entries])
                self.assertEqual(entries[0].id, edited.id if save_draft else original[0].id)

    def test_dial_wheel_reaches_every_entry_above_six(self):
        self.dock.config.entries = [Entry(str(i), f"https://example.com/{i}", icon="letter") for i in range(12)]
        self.dock.config.mode = "dial"
        self.dock.apply_config()
        APP.processEvents()
        surface = self.dock.dial_surface
        surface.animation.setDuration(0)
        seen = set()
        with patch("edgedock.ui.launch_entry") as launch:
            for _ in range(12):
                seen.update(i for i, button in enumerate(surface.buttons) if not button.isHidden())
                button = next(b for b in surface.buttons if not b.isHidden())
                wheel = QWheelEvent(QPointF(30, 30), QPointF(30, 30), QPoint(), QPoint(0, -120),
                                    Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                                    Qt.ScrollPhase.NoScrollPhase, False)
                QApplication.sendEvent(button, wheel)
                APP.processEvents()
            launch.assert_not_called()
        self.assertEqual(seen, set(range(12)))

    def test_hide_never_moves_window_across_monitor_edge(self):
        self.dock.config.pinned = False
        initial = self.dock.geometry()
        self.dock.animation.setDuration(100)
        self.dock.collapse(force=True)
        self.dock.animation.setCurrentTime(50)
        self.assertEqual(self.dock.geometry(), initial)
        self.assertTrue(self.dock.selected_screen().availableGeometry().contains(self.dock.geometry()))
        self.dock.animation.setCurrentTime(100)
        self.assertFalse(self.dock.isVisible())
        self.dock.expand()
        self.assertEqual(self.dock.geometry(), initial)

    def test_monitor_settings_have_only_primary_and_all(self):
        dialog = SettingsDialog(self.dock)
        self.assertEqual([dialog.monitor_mode_combo.itemData(i) for i in range(dialog.monitor_mode_combo.count())], ["primary", "all"])
        self.assertFalse(hasattr(dialog, "screen_combo"))


if __name__ == "__main__":
    unittest.main()
