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
        elif key == pygame.K_RETURN:
            return LANGUAGE_ORDER[self.index]
        return None

    def draw(self, surface, fonts, theme):
        w, h = surface.get_size()
        surface.fill(theme["bg"])
        code = LANGUAGE_ORDER[self.index]
        title = t(code, "choose_language_title")
        title_surf = emoji_text.render_text(title, size=40, color=theme["fg"], bold=True)
        surface.blit(title_surf, title_surf.get_rect(center=(w // 2, h // 2 - 80)))

        for i, lc in enumerate(LANGUAGE_ORDER):
            name = LANGUAGES[lc]["native_name"]
            selected = i == self.index
            color = theme["accent"] if selected else theme["secondary"]
            size = 26 if selected else 23
            label = ("▸ " if selected else "   ") + name
            surf = emoji_text.render_text(label, size=size, color=color, bold=selected)
            y = h // 2 - 10 + i * 44
            surface.blit(surf, surf.get_rect(center=(w // 2, y)))

        hint = t(code, "press_enter")
        hint_surf = emoji_text.render_text(hint, size=18, color=theme["secondary"], bold=False)
        surface.blit(hint_surf, hint_surf.get_rect(center=(w // 2, h - 50)))


class SettingsMenu:
    """Меню настроек, открывается по E / S."""

    def __init__(self, settings):
        self.settings = settings
        self.index = 0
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
            return t(lang, "date_format"), preview
        return key, ""

    def draw(self, surface, fonts, theme):
        w, h = surface.get_size()
        lang = self.settings["language"]

        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        surface.blit(overlay, (0, 0))

        panel_w = min(560, w - 60)
        panel_h = min(70 + len(self.rows) * 50 + 70, h - 40)
        panel_x = (w - panel_w) // 2
        panel_y = (h - panel_h) // 2

        panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        pygame.draw.rect(panel, theme["menu_bg"], panel.get_rect(), border_radius=18)
        pygame.draw.rect(panel, theme["menu_border"], panel.get_rect(), width=2, border_radius=18)

        title_surf = emoji_text.render_text(t(lang, "settings_title"), size=26, color=theme["menu_highlight"], bold=True)
        panel.blit(title_surf, (28, 22))

        y = 70
        for i, key in enumerate(self.rows):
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
                                  (28, y + 30), (panel_w - 28, y + 30), 1)
            y += 50

        hint1 = emoji_text.render_text(t(lang, "hint_move"), size=15, color=theme["secondary"], bold=False)
        hint2 = emoji_text.render_text(t(lang, "hint_close"), size=15, color=theme["secondary"], bold=False)
        panel.blit(hint1, (28, panel_h - 52))
        panel.blit(hint2, (28, panel_h - 30))

        surface.blit(panel, (panel_x, panel_y))
