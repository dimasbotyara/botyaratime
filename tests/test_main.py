import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

import main as main_module
import settings_manager


class MainLoopTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.settings_file = Path(self.temporary_directory.name) / "settings.json"
        self.settings_patch = patch.object(settings_manager, "SETTINGS_FILE", self.settings_file)
        self.settings_patch.start()
        self.addCleanup(self.settings_patch.stop)

        self.settings_file.write_text(
            json.dumps({
                "first_run": False,
                "language": "en",
                "theme": "default_dark",
                "window": {"x": None, "y": None, "width": 900, "height": 560, "fullscreen": False},
            }),
            encoding="utf-8",
        )
        pygame.init()

    def _run_until_quit(self):
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        with self.assertRaises(SystemExit):
            main_module.main()

    def test_window_position_is_remembered(self):
        pygame.display.set_mode((900, 560))
        pygame.event.post(pygame.event.Event(pygame.WINDOWMOVED, x=123, y=45))
        self._run_until_quit()

        data = json.loads(self.settings_file.read_text(encoding="utf-8"))
        self.assertEqual((data["window"]["x"], data["window"]["y"]), (123, 45))

    def test_unknown_theme_is_reset_instead_of_crashing(self):
        self.settings_file.write_text(
            json.dumps({"first_run": False, "theme": "does_not_exist"}),
            encoding="utf-8",
        )
        pygame.display.set_mode((900, 560))
        self._run_until_quit()

        data = json.loads(self.settings_file.read_text(encoding="utf-8"))
        self.assertEqual(data["theme"], settings_manager.DEFAULT_SETTINGS["theme"])


if __name__ == "__main__":
    unittest.main()
