import unittest

from config import (
    CONFIG_DIR,
    EMOJI_FONT,
    FONT_BOLD,
    FONT_REGULAR,
    RESOURCE_DIR,
    SETTINGS_FILE,
    resource_path,
)


class ResourcePathTests(unittest.TestCase):
    def test_bundled_fonts_are_present(self):
        for font_path in (FONT_REGULAR, FONT_BOLD, EMOJI_FONT):
            with self.subTest(font=font_path.name):
                self.assertTrue(font_path.is_file(), f"Missing bundled font: {font_path}")

    def test_resource_path_is_relative_to_application_resources(self):
        self.assertEqual(resource_path("assets", "fonts"), RESOURCE_DIR / "assets" / "fonts")

    def test_settings_path_is_separate_from_application_resources(self):
        self.assertEqual(SETTINGS_FILE.parent, CONFIG_DIR)
        self.assertNotEqual(SETTINGS_FILE.parent, RESOURCE_DIR)
        self.assertEqual(SETTINGS_FILE.name, "settings.json")


if __name__ == "__main__":
    unittest.main()
