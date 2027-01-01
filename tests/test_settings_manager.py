import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import settings_manager


class SettingsManagerTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.root = Path(self.temporary_directory.name)
        self.settings_file = self.root / "os-config" / "settings.json"
        self.legacy_file = self.root / "project" / "botyaratime_settings.json"
        self.settings_patch = patch.object(settings_manager, "SETTINGS_FILE", self.settings_file)
        self.legacy_patch = patch.object(settings_manager, "LEGACY_SETTINGS_FILE", self.legacy_file)
        self.settings_patch.start()
        self.legacy_patch.start()
        self.addCleanup(self.settings_patch.stop)
        self.addCleanup(self.legacy_patch.stop)

    def test_missing_file_returns_independent_defaults(self):
        first = settings_manager.load_settings()
        first["window"]["width"] = 123
        second = settings_manager.load_settings()

        self.assertEqual(second["window"]["width"], settings_manager.DEFAULT_SETTINGS["window"]["width"])
        self.assertFalse(self.settings_file.exists())

    def test_save_creates_config_directory_and_round_trips(self):
        settings = settings_manager.load_settings()
        settings["language"] = "en"

        self.assertTrue(settings_manager.save_settings(settings))
        self.assertTrue(self.settings_file.is_file())
        self.assertEqual(settings_manager.load_settings()["language"], "en")
        self.assertEqual(list(self.settings_file.parent.glob("*.tmp")), [])

    def test_load_merges_partial_settings_with_defaults(self):
        self.settings_file.parent.mkdir(parents=True)
        self.settings_file.write_text(
            json.dumps({"language": "fr", "window": {"width": 1024}}),
            encoding="utf-8",
        )

        settings = settings_manager.load_settings()
        self.assertEqual(settings["language"], "fr")
        self.assertEqual(settings["window"]["width"], 1024)
        self.assertEqual(settings["window"]["height"], settings_manager.DEFAULT_SETTINGS["window"]["height"])

    def test_legacy_settings_are_migrated(self):
        self.legacy_file.parent.mkdir(parents=True)
        self.legacy_file.write_text(
            json.dumps({"language": "en", "window": {"height": 640}}),
            encoding="utf-8",
        )

        settings = settings_manager.load_settings()
        self.assertEqual(settings["language"], "en")
        self.assertEqual(settings["window"]["height"], 640)
        self.assertTrue(self.settings_file.is_file())
        self.assertTrue(self.legacy_file.is_file())

    def test_invalid_settings_fall_back_to_defaults(self):
        self.settings_file.parent.mkdir(parents=True)
        self.settings_file.write_text("not json", encoding="utf-8")

        self.assertEqual(settings_manager.load_settings(), settings_manager.DEFAULT_SETTINGS)

    def test_invalid_values_are_reset_to_defaults(self):
        self.settings_file.parent.mkdir(parents=True)
        self.settings_file.write_text(
            json.dumps({
                "theme": "does_not_exist",
                "language": "xx",
                "show_seconds": "yes",
                "date_format": 123,
                "window": {"width": "abc", "height": -5, "x": "left", "fullscreen": "no"},
            }),
            encoding="utf-8",
        )

        settings = settings_manager.load_settings()
        defaults = settings_manager.DEFAULT_SETTINGS
        self.assertEqual(settings["theme"], defaults["theme"])
        self.assertEqual(settings["language"], defaults["language"])
        self.assertIs(settings["show_seconds"], defaults["show_seconds"])
        self.assertEqual(settings["date_format"], defaults["date_format"])
        self.assertEqual(settings["window"]["width"], defaults["window"]["width"])
        self.assertEqual(settings["window"]["height"], defaults["window"]["height"])
        self.assertIsNone(settings["window"]["x"])
        self.assertIs(settings["window"]["fullscreen"], defaults["window"]["fullscreen"])

    def test_valid_values_are_preserved_after_sanitize(self):
        self.settings_file.parent.mkdir(parents=True)
        self.settings_file.write_text(
            json.dumps({
                "theme": "nord",
                "language": "fr",
                "show_seconds": False,
                "date_format": "%Y-%m-%d",
                "window": {"x": 10, "y": 20, "width": 800, "height": 600, "fullscreen": True},
            }),
            encoding="utf-8",
        )

        settings = settings_manager.load_settings()
        self.assertEqual(settings["theme"], "nord")
        self.assertEqual(settings["language"], "fr")
        self.assertIs(settings["show_seconds"], False)
        self.assertEqual(settings["date_format"], "%Y-%m-%d")
        self.assertEqual(settings["window"]["x"], 10)
        self.assertEqual(settings["window"]["y"], 20)
        self.assertEqual(settings["window"]["width"], 800)
        self.assertIs(settings["window"]["fullscreen"], True)


if __name__ == "__main__":
    unittest.main()
