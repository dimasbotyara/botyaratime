"""Экран выбора языка при первом запуске и меню настроек."""
import pygame
from localization import LANGUAGE_ORDER, LANGUAGES, t
from themes import THEMES, THEME_ORDER
from config import DATE_PRESETS
import emoji_text


class LanguageSelectScreen:
    """Показывается один раз при первом запуске."""

    def __init__(self):
        self.index = 0  # русский первый по умолчанию

    def handle_key(self, key):
        if key in (pygame.K_UP, pygame.K_LEFT):
            self.index = (self.index - 1) % len(LANGUAGE_ORDER)
        elif key in (pygame.K_DOWN, pygame.K_RIGHT):
            self.index = (self.index + 1) % len(LANGUAGE_ORDER)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            return LANGUAGE_ORDER[self.index]
        return None

    def draw(self, surface, fonts, theme):
        w, h = surface.get_size()
        surface.fill(theme["bg"])
        code = LANGUAGE_ORDER[self.index]
        title = t(code, "choose_language_title")
        title_surf = emoji_text.render_text(title, size=40, color=theme["fg"], bold=True)

        # Раскладка подстраивается под высоту окна, чтобы на минимальном
        # размере подсказка и список языков не наезжали друг на друга.
        count = len(LANGUAGE_ORDER)
        spacing = min(44, max(28, (h - 170) // count))
        block_h = (count - 1) * spacing
        start_y = max(70, (h - block_h) // 2)
        title_y = max(24, start_y - 78)

        surface.blit(title_surf, title_surf.get_rect(center=(w // 2, title_y)))

        for i, lc in enumerate(LANGUAGE_ORDER):
            name = LANGUAGES[lc]["native_name"]
            selected = i == self.index
            color = theme["accent"] if selected else theme["secondary"]
            size = 26 if selected else 23
            label = ("▸ " if selected else "   ") + name
            surf = emoji_text.render_text(label, size=size, color=color, bold=selected)
            y = start_y + i * spacing
            surface.blit(surf, surf.get_rect(center=(w // 2, y)))

        hint = t(code, "press_enter")
        hint_surf = emoji_text.render_text(hint, size=18, color=theme["secondary"], bold=False)
        surface.blit(hint_surf, hint_surf.get_rect(center=(w // 2, h - 40)))


class SettingsMenu:
    """Меню настроек, открывается по E / S."""

    ROW_HEIGHT = 44
    TOP_PADDING = 64
    BOTTOM_PADDING = 58

    def __init__(self, settings):
        self.settings = settings
        self.index = 0
        self.offset = 0
        self.rows = self._build_rows()

    def _build_rows(self):
        return [
            "language",
            "theme",
            "animations",
            "particles_enabled",
            "particles_on_tick",
            "particles_on_hour",
            "show_cursor",
            "show_seconds",
            "date_preset",
        ]

    def move(self, delta):
        self.index = (self.index + delta) % len(self.rows)

    def change_value(self, delta):
        key = self.rows[self.index]
        s = self.settings
        if key == "language":
            i = LANGUAGE_ORDER.index(s["language"])
            s["language"] = LANGUAGE_ORDER[(i + delta) % len(LANGUAGE_ORDER)]
        elif key == "theme":
            i = THEME_ORDER.index(s["theme"])
            s["theme"] = THEME_ORDER[(i + delta) % len(THEME_ORDER)]
        elif key in ("animations", "particles_enabled", "particles_on_tick",
                     "particles_on_hour", "show_cursor", "show_seconds"):
            s[key] = not s[key]
        elif key == "date_preset":
            if s["date_format"] in DATE_PRESETS:
                i = DATE_PRESETS.index(s["date_format"])
            else:
                i = 0
            s["date_format"] = DATE_PRESETS[(i + delta) % len(DATE_PRESETS)]

    def _row_label_and_value(self, key, lang):
        s = self.settings
        on = t(lang, "on")
        off = t(lang, "off")
        if key == "language":
            return t(lang, "language"), LANGUAGES[s["language"]]["native_name"]
        if key == "theme":
            return t(lang, "theme"), THEMES[s["theme"]]["label"]
        if key == "animations":
            return t(lang, "animations"), on if s["animations"] else off
        if key == "particles_enabled":
            return t(lang, "particles"), on if s["particles_enabled"] else off
        if key == "particles_on_tick":
            return t(lang, "particles_on_tick"), on if s["particles_on_tick"] else off
        if key == "particles_on_hour":
            return t(lang, "particles_on_hour"), on if s["particles_on_hour"] else off
        if key == "show_cursor":
            return t(lang, "show_cursor"), on if s["show_cursor"] else off
        if key == "show_seconds":
            return t(lang, "show_seconds"), on if s["show_seconds"] else off
        if key == "date_preset":
            import datetime
            preview = datetime.datetime.now().strftime(s["date_format"])
            return t(lang, "date_preset"), preview
        return key, ""

    def draw(self, surface, fonts, theme):
        w, h = surface.get_size()
        lang = self.settings["language"]

        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        surface.blit(overlay, (0, 0))

        panel_w = min(560, max(200, w - 24))
        needed_h = self.TOP_PADDING + len(self.rows) * self.ROW_HEIGHT + self.BOTTOM_PADDING
        panel_h = min(needed_h, max(220, h - 24))
        panel_x = (w - panel_w) // 2
        panel_y = (h - panel_h) // 2

        panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        pygame.draw.rect(panel, theme["menu_bg"], panel.get_rect(), border_radius=18)
        pygame.draw.rect(panel, theme["menu_border"], panel.get_rect(), width=2, border_radius=18)

        title_surf = emoji_text.render_text(t(lang, "settings_title"), size=26, color=theme["menu_highlight"], bold=True)
        panel.blit(title_surf, (28, 20))

        # Если строки не помещаются, меню прокручивается за выделенным пунктом.
        visible = max(1, (panel_h - self.TOP_PADDING - self.BOTTOM_PADDING) // self.ROW_HEIGHT)
        offset = max(0, min(self.offset, max(0, len(self.rows) - visible)))
        if self.index < offset:
            offset = self.index
        elif self.index >= offset + visible:
            offset = self.index - visible + 1
        self.offset = offset

        y = self.TOP_PADDING
        for i in range(offset, min(len(self.rows), offset + visible)):
            key = self.rows[i]
            label, value = self._row_label_and_value(key, lang)
            selected = i == self.index
            row_color = theme["menu_highlight"] if selected else theme["menu_fg"]
            prefix = "▸ " if selected else "   "
            size = 20
            label_surf = emoji_text.render_text(prefix + label, size=size, color=row_color, bold=selected)
            value_surf = emoji_text.render_text(str(value), size=size, color=row_color, bold=selected)
            panel.blit(label_surf, (28, y))
            panel.blit(value_surf, (panel_w - 28 - value_surf.get_width(), y))
            if selected:
                pygame.draw.line(panel, theme["menu_highlight"],
                                  (28, y + self.ROW_HEIGHT - 10),
                                  (panel_w - 28, y + self.ROW_HEIGHT - 10), 1)
            y += self.ROW_HEIGHT

        if offset > 0:
            pygame.draw.polygon(panel, theme["menu_fg"],
                                 [(panel_w - 34, 30), (panel_w - 26, 38), (panel_w - 18, 30)])
        if offset + visible < len(self.rows):
            pygame.draw.polygon(panel, theme["menu_fg"],
                                 [(panel_w - 34, panel_h - 26), (panel_w - 26, panel_h - 34),
                                  (panel_w - 18, panel_h - 26)])

        hint1 = emoji_text.render_text(t(lang, "hint_move"), size=15, color=theme["secondary"], bold=False)
        hint2 = emoji_text.render_text(t(lang, "hint_close"), size=15, color=theme["secondary"], bold=False)
        panel.blit(hint1, (28, panel_h - 46))
        panel.blit(hint2, (28, panel_h - 26))

        surface.blit(panel, (panel_x, panel_y))
