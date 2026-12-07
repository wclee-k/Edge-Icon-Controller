import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from edgedock.controller import selected_screens
from edgedock.model import Config, Entry
from edgedock.placement import WorkArea, candidate_window, centered_bounds


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.queue_patch = patch("edgedock.platform._enqueue_launch", side_effect=lambda _key, run, _error=None: run(lambda: None))
        self.queue_patch.start()
        self.addCleanup(self.queue_patch.stop)

    def test_monitor_selection_primary_all_specific_and_disconnect(self):
        primary = SimpleNamespace(name=lambda: "primary")
        secondary = SimpleNamespace(name=lambda: "secondary")
        screens = [primary, secondary]
        self.assertEqual(selected_screens(Config(), screens, primary), [primary])
        self.assertEqual(selected_screens(Config(monitor_mode="all"), screens, primary), screens)
        self.assertEqual(selected_screens(Config(monitor_mode="specific", screen_name="secondary"), screens, primary), [primary])
        self.assertEqual(selected_screens(Config(monitor_mode="specific", screen_name="removed"), screens, primary), [primary])

    def test_window_bounds_fit_negative_origin_and_small_monitors(self):
        for area in (WorkArea(-1920, 0, 0, 1040), WorkArea(1920, -100, 4480, 1300), WorkArea(0, 0, 300, 250)):
            with self.subTest(area=area):
                x, y, w, h = centered_bounds(area, 2400, 1600)
                self.assertGreaterEqual(x, area.left)
                self.assertGreaterEqual(y, area.top)
                self.assertLessEqual(x + w, area.right)
                self.assertLessEqual(y + h, area.bottom)

    def test_router_never_selects_unrelated_or_old_browser_windows(self):
        executables = {1: "chrome.exe", 2: "notepad.exe", 3: "chrome.exe", 4: "explorer.exe"}
        get_exe = executables.get
        self.assertIsNone(candidate_window({1}, {1, 2}, 2, 1, get_exe, {"chrome.exe"}, require_new=True))
        self.assertIsNone(candidate_window({1}, {1}, 1, 99, get_exe, {"chrome.exe"}, require_new=True))
        self.assertEqual(candidate_window({1}, {1, 3}, 3, 1, get_exe, {"chrome.exe"}, require_new=True), 3)
        self.assertEqual(candidate_window({4}, {4}, 4, 99, get_exe, {"explorer.exe"}, require_new=False), 4)

    def test_monitor_launch_requests_new_browser_window(self):
        from edgedock.platform import launch_entry
        with patch("edgedock.platform.associated_executable", return_value=r"C:\Browser\chrome.exe"), \
             patch("edgedock.platform.WindowPlacement") as placement, \
             patch("edgedock.platform.subprocess.Popen") as spawn:
            placement.return_value.area = WorkArea(-1920, 0, 0, 1040)
            placement.return_value.native.matching_window.return_value = None
            launch_entry(Entry("Test", "https://example.com"), source_window=123)
            call = placement.return_value.native.shell_open.call_args
            self.assertEqual(call.args[:2], (r"C:\Browser\chrome.exe", 123))
            self.assertIn("--new-window", call.args[2])
            self.assertIn("--window-position=-1510,120", call.args[2])
            self.assertEqual(call.args[2][-1], "https://example.com")
            spawn.assert_not_called()
            placement.return_value.start.assert_called_once()

    def test_calculator_launch_requests_another_window_without_moving_existing_windows(self):
        from edgedock.platform import launch_entry
        with patch("edgedock.platform.WindowPlacement") as placement, \
             patch("edgedock.platform.subprocess.Popen") as spawn:
            native = placement.return_value.native
            launch_entry(Entry("Calc", "calculator", "builtin", "calculator"), source_window=123)
            self.assertTrue(native.shell_open.call_args.args[0].lower().endswith("calc.exe"))
            native.place.assert_not_called()
            native.activate.assert_not_called()
            spawn.assert_not_called()
            self.assertTrue(placement.call_args.kwargs["require_new"])
            placement.return_value.start.assert_called_once()

    def test_youtube_and_music_request_independent_windows_without_moving_existing_browser(self):
        from edgedock.platform import launch_entry
        with patch("edgedock.platform.associated_executable", return_value=r"C:\Browser\msedge.exe"), \
             patch("edgedock.platform.WindowPlacement") as placement:
            native = placement.return_value.native
            placement.return_value.area = WorkArea(0, 0, 1920, 1040)
            for target in ("https://www.youtube.com", "https://music.youtube.com"):
                launch_entry(Entry("Site", target), source_window=123)
            self.assertEqual(native.shell_open.call_count, 2)
            for call, target in zip(native.shell_open.call_args_list, ("https://www.youtube.com", "https://music.youtube.com")):
                self.assertIn("--new-window", call.args[2])
                self.assertEqual(call.args[2][-1], target)
            native.place.assert_not_called()
            native.activate.assert_not_called()
            native.matching_window.assert_not_called()

    def test_existing_and_hidden_windows_are_excluded_from_new_window_routing(self):
        from edgedock.placement import WindowPlacement
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        native = Mock()
        native.windows.return_value = {11}
        native.foreground.return_value = 22
        native.executable.return_value = "test.exe"
        route = WindowPlacement(123, {"test.exe"}, require_new=True, native=native)
        try:
            native.windows.assert_called_once_with(include_hidden=True)
            for visible in (True, False):
                native.user.IsWindowVisible.return_value = visible
                for event in (0x8000, 0x8002, 3):
                    route.on_event(11, event)
            native.foreground.return_value = 11
            route.check()
            native.place.assert_not_called()
        finally:
            route.cancel()

    def test_window_event_routes_immediately_and_leaves_later_manual_moves_alone(self):
        from edgedock.placement import WindowPlacement
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        native = Mock()
        native.work_area.return_value = WorkArea(0, 0, 1920, 1040)
        native.windows.return_value = {1, 3}
        native.foreground.return_value = 1
        native.executable.return_value = "test.exe"
        native.user.IsWindowVisible.return_value = True
        native.user.GetWindowTextLengthW.return_value = 4
        route = WindowPlacement(123, {"test.exe"}, require_new=False, native=native)
        try:
            route.on_event(2, 0x8002)
            native.place.assert_called_once_with(2, route.area)
            route.handled[2] -= 1
            route.on_event(2, 0x800B)
            native.place.assert_called_once()
            route.on_event(1, 0x8002)
            native.place.assert_called_once()
            native.foreground.return_value = 3
            route.on_event(3, 3)
            native.place.assert_called_once()
            self.assertFalse(route.timer.isActive())
        finally:
            route.cancel()

    def test_app_shortcuts_always_launch_the_original_link_and_preserve_its_arguments(self):
        from edgedock.platform import launch_entry
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"Gemini.lnk"
            for flags in (0, 0x20, 0x2000):
                with self.subTest(flags=flags):
                    header = bytearray(76)
                    header[:20] = bytes.fromhex("4c0000000114020000000000c000000000000046")
                    header[20:24] = flags.to_bytes(4, "little")
                    path.write_bytes(header)
                    with patch("edgedock.platform.QFileInfo") as info, patch("edgedock.platform.WindowPlacement") as placement:
                        info.return_value.symLinkTarget.return_value = r"C:\Apps\Gemini.exe"
                        native = placement.return_value.native
                        native.matching_window.return_value = 55
                        native.place.return_value = True
                        launch_entry(Entry("Gemini", str(path), "application", "native"), source_window=123)
                        native.shell_open.assert_called_once_with(str(path), 123)
                        native.place.assert_not_called()
                        native.activate.assert_not_called()
                        self.assertFalse(placement.call_args.kwargs["require_new"])

    def test_installed_single_window_apps_allow_invoked_window_to_follow_the_dock(self):
        from edgedock.platform import launch_entry
        with patch("edgedock.platform.WindowPlacement") as placement:
            launch_entry(Entry("Desktop app", "Vendor.App_123!App", "installed", "installed"), source_window=123)
            self.assertFalse(placement.call_args.kwargs["require_new"])
            placement.return_value.native.shell_open.assert_called_once_with("shell:AppsFolder\\Vendor.App_123!App", 123)

    def test_new_app_window_takes_priority_over_an_activated_existing_window(self):
        identities = {1: "app.exe", 2: "app.exe"}
        self.assertEqual(candidate_window({1}, {1, 2}, 1, 99, identities.get, {"app.exe"}, require_new=False), 2)

    def test_single_window_app_can_follow_even_if_it_was_already_foreground(self):
        identities = {1: "app.exe"}
        self.assertEqual(candidate_window({1}, {1}, 1, 1, identities.get, {"app.exe"}, require_new=False), 1)
        self.assertIsNone(candidate_window({1}, {1}, 1, 1, identities.get, {"app.exe"}, require_new=True))

    def test_latest_reused_app_request_releases_the_previous_bound_observer(self):
        from edgedock.placement import WindowPlacement
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        native = Mock()
        native.work_area.return_value = WorkArea(0, 0, 1920, 1040)
        native.windows.return_value = {1}
        native.foreground.return_value = 1
        native.executable.return_value = "app.exe"
        native.user.IsWindowVisible.return_value = True
        native.user.GetWindowTextLengthW.return_value = 4
        first = WindowPlacement(123, {"app.exe"}, require_new=False, native=native)
        first.start()
        first.on_event(1, 3)
        self.assertEqual(first.bound_window, 1)
        second = WindowPlacement(456, {"app.exe"}, require_new=False, native=native)
        try:
            self.assertTrue(first.cancelled)
            second.start()
            second.on_event(1, 3)
            self.assertEqual(second.bound_window, 1)
        finally:
            first.cancel()
            second.cancel()

    def test_hidden_new_window_is_positioned_before_its_show_event(self):
        from edgedock.placement import WindowPlacement
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        native = Mock()
        native.work_area.return_value = WorkArea(0, 0, 1920, 1040)
        native.windows.return_value = {1}
        native.foreground.return_value = 1
        native.executable.return_value = "test.exe"
        native.user.IsWindowVisible.return_value = False
        native.stageable.return_value = True
        route = WindowPlacement(123, {"test.exe"}, require_new=True, native=native)
        try:
            route.on_event(2, 0x8000)
            native.place.assert_called_once_with(2, route.area)
            self.assertNotIn(2, route.handled)
            route.on_event(1, 0x8000)
            native.place.assert_called_once()
        finally:
            route.cancel()

    def test_latest_launch_releases_previous_window_observer(self):
        from edgedock.placement import WindowPlacement
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        native = Mock()
        native.work_area.return_value = WorkArea(0, 0, 1920, 1040)
        native.windows.return_value = set()
        native.foreground.return_value = 1
        first = WindowPlacement(123, {"test.exe"}, native=native)
        first.start()
        second = WindowPlacement(456, {"test.exe"}, native=native)
        try:
            self.assertFalse(first.timer.isActive())
            native.unwatch.assert_called_once()
            self.assertIsNone(first.observation)
        finally:
            second.cancel()

    def test_each_new_window_observer_owns_only_its_bound_window(self):
        from edgedock.placement import WindowPlacement
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        first_native, second_native = Mock(), Mock()
        for native in (first_native, second_native):
            native.work_area.return_value = WorkArea(0, 0, 1920, 1040)
            native.windows.return_value = {1}
            native.foreground.return_value = 1
            native.executable.return_value = "test.exe"
            native.user.IsWindowVisible.return_value = True
            native.user.GetWindowTextLengthW.return_value = 4
            native.place.return_value = True
        first = WindowPlacement(123, {"test.exe"}, require_new=True, native=first_native)
        first.start()
        first.on_event(2, 0x8002)
        second_native.windows.return_value = {1, 2}
        second = WindowPlacement(456, {"test.exe"}, require_new=True, native=second_native)
        second.start()
        try:
            self.assertTrue(first.timer.isActive())
            first.on_event(3, 0x8002)
            second.on_event(2, 0x8002)
            second.on_event(3, 0x8002)
            first_native.place.assert_called_once_with(2, first.area)
            second_native.place.assert_called_once_with(3, second.area)
        finally:
            first.cancel()
            second.cancel()

    def test_mode_and_monitor_configuration_round_trip(self):
        config = Config(mode="dial", monitor_mode="all")
        loaded = Config.from_dict(config.to_dict())
        self.assertEqual(loaded.mode, "dial")
        self.assertEqual(loaded.monitor_mode, "all")


class LaunchQueueTests(unittest.TestCase):
    def test_same_browser_waits_for_window_identity_while_other_apps_can_launch(self):
        from edgedock.platform import _enqueue_launch, _LAUNCH_QUEUES
        _LAUNCH_QUEUES.clear()
        calls, callbacks, releases = [], [], {}
        def job(name):
            def run(release):
                calls.append(name)
                releases[name] = release
            return run
        with patch("edgedock.platform.QTimer.singleShot", side_effect=lambda _ms, fn: callbacks.append(fn)):
            _enqueue_launch("browser", job("youtube"))
            _enqueue_launch("browser", job("music"))
            _enqueue_launch("calculator", job("calc"))
            self.assertEqual(calls, ["youtube", "calc"])
            releases["youtube"]()
            releases["youtube"]()
            callbacks.pop(0)()
            self.assertEqual(calls, ["youtube", "calc", "music"])
            releases["music"]()
            releases["calc"]()
        self.assertEqual(_LAUNCH_QUEUES, {})

    def test_deferred_failure_reports_error_and_does_not_block_later_requests(self):
        from edgedock.platform import _enqueue_launch, _LAUNCH_QUEUES
        _LAUNCH_QUEUES.clear()
        callbacks, releases, errors, calls = [], [], [], []
        def hold(release): releases.append(release)
        def fail(_release): raise OSError("Launch failed")
        def last(release):
            calls.append("last")
            release()
        with patch("edgedock.platform.QTimer.singleShot", side_effect=lambda _ms, fn: callbacks.append(fn)):
            _enqueue_launch("browser", hold)
            _enqueue_launch("browser", fail, errors.append)
            _enqueue_launch("browser", last)
            releases[0]()
            callbacks.pop(0)()
            callbacks.pop(0)()
        self.assertEqual(calls, ["last"])
        self.assertEqual(str(errors[0]), "Launch failed")
        self.assertEqual(_LAUNCH_QUEUES, {})


if __name__ == "__main__":
    unittest.main()
