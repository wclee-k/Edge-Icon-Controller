import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from edgedock.model import Config, ConfigStore, Entry, normalize_website, validate_entry


class ModelTests(unittest.TestCase):
    def test_fresh_install_defaults_to_dial_and_preserves_saved_bar_choice(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConfigStore(Path(directory) / "settings.json")
            self.assertEqual(store.load().mode, "dial")
            selected = store.load()
            selected.mode = "bar"
            store.save(selected)
            self.assertEqual(store.load().mode, "bar")
            legacy = selected.to_dict()
            legacy.pop("mode")
            self.assertEqual(Config.from_dict(legacy).mode, "dial")

    def test_website_normalization_and_unsafe_protocols(self):
        self.assertEqual(normalize_website(" example.com/search?q=hello "), "https://example.com/search?q=hello")
        for target in ("javascript:alert(1)", "data:text/html,hi", "file:///C:/test.exe", "ftp://example.com", "https://u:p@example.com", "https://bad host.com", "https://example.com:bad", "https://example.com/\nx"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                normalize_website(target)

    def test_invalid_names_and_ids(self):
        with self.assertRaises(ValueError):
            validate_entry(Entry(" ", "https://example.com"))
        data = Config().to_dict()
        data["entries"][1]["id"] = data["entries"][0]["id"]
        with self.assertRaises(ValueError):
            Config.from_dict(data)

    def test_missing_program_is_retained_but_not_launchable(self):
        with tempfile.TemporaryDirectory() as directory:
            entry = Entry("Missing", str(Path(directory) / "missing.exe"), "application")
            self.assertEqual(validate_entry(entry, check_exists=False).name, "Missing")
            with self.assertRaises(ValueError):
                validate_entry(entry)

    def test_atomic_roundtrip_and_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            store = ConfigStore(path)
            original = Config()
            store.save(original)
            changed = copy.deepcopy(original)
            changed.side = "left"
            changed.entries.append(Entry("네이버", "https://naver.com"))
            store.save(changed)
            self.assertEqual(store.load().to_dict(), changed.to_dict())
            self.assertEqual(store.read(path.with_suffix(".bak.json")).to_dict(), original.to_dict())
            self.assertFalse(list(path.parent.glob("*.tmp")))

    def test_corrupt_settings_recover_without_losing_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            store = ConfigStore(path)
            original = Config()
            store.save(original)
            store.save(original)
            path.write_text("{broken", encoding="utf-8")
            recovered = store.load()
            self.assertEqual(recovered.to_dict(), original.to_dict())
            self.assertTrue(store.warning)
            corrupt = list(path.parent.glob("settings.invalid-*.json"))
            self.assertEqual(corrupt[0].read_text(), "{broken")
            store.save(recovered)
            self.assertEqual(store.read(path.with_suffix(".bak.json")).to_dict(), original.to_dict())

    def test_replace_failure_keeps_original(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConfigStore(Path(directory) / "settings.json")
            store.save(Config())
            original = store.path.read_bytes()
            with patch("edgedock.model.os.replace", side_effect=OSError("disk unavailable")):
                with self.assertRaises(OSError):
                    store.save(Config(entries=[]))
            self.assertEqual(store.path.read_bytes(), original)
            self.assertFalse(list(store.path.parent.glob("*.tmp")))

    def test_bounds_and_future_versions_are_rejected(self):
        for change in ({"schema_version": 2}, {"opacity": 101}, {"side": "up"}, {"y_ratio": -1}, {"pinned": "false"}):
            data = Config().to_dict()
            data.update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                Config.from_dict(data)


if __name__ == "__main__":
    unittest.main()
