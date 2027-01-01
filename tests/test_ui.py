import copy
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

import main as main_module
from settings_manager import DEFAULT_SETTINGS
from themes import THEMES
from ui import LanguageSelectScreen, SettingsMenu


class UiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.fonts = main_module.make_fonts()

    def _draw(self, size):
        pygame.display.set_mode(size)
        surface = pygame.display.get_surface()
        menu = SettingsMenu(copy.deepcopy(DEFAULT_SETTINGS))
        menu.draw(surface, self.fonts, THEMES["default_dark"])
        LanguageSelectScreen().draw(surface, self.fonts, THEMES["default_dark"])
        pygame.display.flip()

    def test_menu_fits_default_window(self):
        self._draw((900, 560))

    def test_menu_scrolls_on_minimum_window(self):
        self._draw((520, 340))

    def test_menu_keeps_selection_visible_while_scrolling(self):
        pygame.display.set_mode((520, 340))
        surface = pygame.display.get_surface()
        settings = copy.deepcopy(DEFAULT_SETTINGS)
        menu = SettingsMenu(settings)
        for _ in range(len(menu.rows) - 1):
            menu.move(1)
        menu.draw(surface, self.fonts, THEMES["default_dark"])

        panel_h = min(
            menu.TOP_PADDING + len(menu.rows) * menu.ROW_HEIGHT + menu.BOTTOM_PADDING,
            max(220, surface.get_height() - 24),
        )
        visible = max(1, (panel_h - menu.TOP_PADDING - menu.BOTTOM_PADDING) // menu.ROW_HEIGHT)
        self.assertEqual(menu.index, len(menu.rows) - 1)
        self.assertGreater(menu.offset, 0)
        self.assertGreaterEqual(menu.index, menu.offset)
        self.assertLess(menu.index, menu.offset + visible)


if __name__ == "__main__":
    unittest.main()
