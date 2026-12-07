import copy
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from edgedock.controller import DockManager, MonitorStore, share_primary_settings
from edgedock.model import Config, ConfigStore, Entry
from edgedock.monitors import identity_from_parts


class ProfileTests(unittest.TestCase):
    def test_settings_saved_on_secondary_apply_everywhere_and_survive_reload(self):
        with tempfile.TemporaryDirectory() as directory:
            root_store = ConfigStore(Path(directory) / "settings.json")
            manager = SimpleNamespace(config=Config(monitor_mode="all"), store=root_store, schedule_refresh=lambda: None,
                                      broadcast_settings=lambda *_: None)
            first = MonitorStore(manager, "monitor-first", "Notebook")
            second = MonitorStore(manager, "monitor-second", "External")
            config = first.load()
            config.mode = "dial"
            config.entries = [Entry("Only first", "https://one.example")]
            first.save(config)
            config = second.load()
            self.assertEqual(config.mode, "dial")
            self.assertEqual(config.entries[0].name, "Only first")
            config.entries = [Entry("Only second", "https://two.example")]
            config.open_mode = "hover"
            config.side = "left"
            config.opacity = 82
            config.dial_opacity = 35
            config.auto_hide = False
            config.pinned = True
            config.y_ratio = .25
            second.save(config)
            recovered = root_store.load()
            self.assertEqual(recovered.for_monitor("monitor-first").mode, "dial")
            self.assertEqual(recovered.for_monitor("monitor-first").entries[0].name, "Only second")
            self.assertEqual(recovered.for_monitor("monitor-second").entries[0].name, "Only second")
            self.assertEqual(recovered.monitor_mode, "all")
            self.assertTrue(recovered.shared_settings)
            self.assertEqual(recovered.profiles, {})
            for key in ("monitor-first", "monitor-second", "new-monitor", "previously-disconnected"):
                effective = recovered.for_monitor(key)
                self.assertEqual(effective.profile_data(), config.profile_data())
            self.assertIs(share_primary_settings(recovered, "monitor-first"), recovered)

    def test_legacy_migration_uses_all_primary_settings_only_once(self):
        primary = [Entry("Second", "https://two.example"), Entry("First", "https://one.example")]
        legacy = Config(entries=[Entry("Old root", "https://old.example")], shared_entries=False, shared_settings=False,
                        profiles={"primary": {"entries": [e.__dict__.copy() for e in primary], "mode": "dial", "open_mode": "hover", "y_ratio": .7},
                                  "offline": {"entries": [], "mode": "bar", "y_ratio": .2}})
        updated = share_primary_settings(legacy, "primary")
        self.assertEqual([e.id for e in updated.entries], [e.id for e in primary])
        self.assertEqual([e.id for e in updated.for_monitor("offline").entries], [e.id for e in primary])
        self.assertEqual(updated.for_monitor("offline").y_ratio, .7)
        self.assertEqual(updated.for_monitor("offline").open_mode, "hover")
        self.assertEqual(updated.for_monitor("primary").mode, "dial")
        self.assertIs(share_primary_settings(updated, "offline"), updated)
        self.assertFalse(legacy.shared_entries)
        self.assertIn("entries", legacy.profiles["primary"])

    def test_empty_primary_list_is_shared_and_legacy_file_is_recognized(self):
        data = Config().to_dict()
        data.pop("shared_entries")
        data.pop("shared_settings")
        data["profiles"] = {"primary": {"entries": []}}
        legacy = Config.from_dict(data)
        self.assertFalse(legacy.shared_entries)
        migrated = share_primary_settings(legacy, "primary")
        self.assertEqual(migrated.for_monitor("new-monitor").entries, [])
        self.assertTrue(Config.from_dict(migrated.to_dict()).shared_entries)

    def test_monitor_identity_survives_position_and_port_changes_for_real_serials(self):
        first = identity_from_parts("Maker", "Model", "UNIQUE-123", "port-A")
        second = identity_from_parts("Maker", "Model", "UNIQUE-123", "port-B")
        other = identity_from_parts("Maker", "Model", "UNIQUE-999", "port-A")
        self.assertEqual(first, second)
        self.assertNotEqual(first, other)

    def test_generic_serials_use_connection_identity_instead_of_colliding(self):
        self.assertNotEqual(identity_from_parts("Maker", "Model", "16843009", "display-A"),
                            identity_from_parts("Maker", "Model", "16843009", "display-B"))

    def test_disconnected_profiles_survive_normal_load_and_save(self):
        config = Config(shared_settings=False, profiles={"monitor-disconnected": {"mode": "dial", "dial_opacity": 22}})
        loaded = Config.from_dict(config.to_dict())
        self.assertEqual(loaded.profiles, config.profiles)
        self.assertEqual(loaded.for_monitor("monitor-disconnected").mode, "dial")

    def test_profiles_cannot_nest_or_change_global_visibility(self):
        for forbidden in ({"profiles": {}}, {"monitor_mode": "all"}):
            data = Config().to_dict()
            data["profiles"] = {"monitor-a": forbidden}
            with self.subTest(forbidden=forbidden), self.assertRaises(ValueError):
                Config.from_dict(data)

    def test_global_settings_ignore_old_overrides_for_existing_and_new_monitors(self):
        config = Config(open_mode="hover", mode="dial", shared_settings=True,
                        profiles={"old-secondary": {"open_mode": "click", "mode": "bar", "y_ratio": .9}})
        for key in ("old-secondary", "new-monitor"):
            self.assertEqual(config.for_monitor(key).open_mode, "hover")
            self.assertEqual(config.for_monitor(key).mode, "dial")
            self.assertEqual(config.for_monitor(key).y_ratio, config.y_ratio)

    def test_failed_global_save_does_not_broadcast_or_replace_running_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConfigStore(Path(directory) / "settings.json")
            manager = SimpleNamespace(config=Config(), store=store, schedule_refresh=Mock(), broadcast_settings=Mock())
            monitor_store = MonitorStore(manager, "secondary", "External")
            changed = monitor_store.load()
            changed.open_mode = "hover"
            with patch.object(store, "save", side_effect=OSError("disk failure")):
                with self.assertRaises(OSError):
                    monitor_store.save(changed)
            self.assertEqual(manager.config.open_mode, "click")
            manager.broadcast_settings.assert_not_called()
            manager.schedule_refresh.assert_not_called()


if __name__ == "__main__":
    unittest.main()
