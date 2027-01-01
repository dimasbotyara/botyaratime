# -*- coding: utf-8 -*-
"""
botyaratime — стильные настольные часы на Pygame.
Запуск: python main.py
Управление:
  E или S      — открыть/закрыть меню настроек
  F11          — полноэкранный режим
  Esc          — закрыть настройки
Окно запоминает позицию, размер и полноэкранный статус между запусками.
"""
import os
import sys
import datetime

import pygame

from config import FPS, FONT_BOLD, FONT_REGULAR, MIN_WIDTH, MIN_HEIGHT
from settings_manager import load_settings, save_settings
from themes import THEMES
from localization import t
from particles import ParticleSystem
from ui import LanguageSelectScreen, SettingsMenu
from clock_display import SlidingText
import emoji_text


def make_fonts():
    pygame.font.init()

    def load_font(size, bold=False):
        bundled_font = FONT_BOLD if bold else FONT_REGULAR
        try:
            return pygame.font.Font(str(bundled_font), size)
        except (OSError, pygame.error):
            return pygame.font.SysFont("sans", size, bold=bold)

    return {
        "clock": load_font(120, bold=True),
        "date": load_font(34),
        "big": load_font(44, bold=True),
        "medium_bold": load_font(26, bold=True),
        "medium": load_font(24),
        "small_bold": load_font(20, bold=True),
        "small": load_font(20),
        "tiny": load_font(15),
    }


def position_window(settings):
    """Выставляет переменную окружения, чтобы окно открылось там же, где было."""
    win = settings["window"]
    if not win["fullscreen"] and win["x"] is not None and win["y"] is not None:
        os.environ["SDL_VIDEO_WINDOW_POS"] = f"{win['x']},{win['y']}"


def create_window(settings):
    win = settings["window"]
    flags = pygame.RESIZABLE
    size = (win["width"], win["height"])
    if win["fullscreen"]:
        flags |= pygame.FULLSCREEN
        surface = pygame.display.set_mode((0, 0), flags)
    else:
        surface = pygame.display.set_mode(size, flags)
    pygame.display.set_caption("botyaratime")
    return surface


_BG_CACHE = {}
_BG_CACHE_LIMIT = 8


def _gradient_surface(width, height, top_color, bottom_color):
    """Градиент пересоздаётся только при смене темы или размера окна —
    раньше он рисовался попиксельно каждый кадр."""
    key = (width, height, top_color, bottom_color)
    cached = _BG_CACHE.get(key)
    if cached is not None:
        return cached

    surface = pygame.Surface((width, height))
    for y in range(height):
        ratio = y / (height - 1) if height > 1 else 0.0
        r = top_color[0] + (bottom_color[0] - top_color[0]) * ratio
        g = top_color[1] + (bottom_color[1] - top_color[1]) * ratio
        b = top_color[2] + (bottom_color[2] - top_color[2]) * ratio
        pygame.draw.line(surface, (int(r), int(g), int(b)), (0, y), (width, y))

    if len(_BG_CACHE) >= _BG_CACHE_LIMIT:
        _BG_CACHE.clear()
    _BG_CACHE[key] = surface
    return surface


def draw_gradient_bg(surface, top_color, bottom_color):
    w, h = surface.get_size()
    if w <= 0 or h <= 0:
        return
    surface.blit(_gradient_surface(w, h, top_color, bottom_color), (0, 0))


def draw_clock_screen(surface, fonts, theme, settings, time_display, now_t):
    w, h = surface.get_size()
    draw_gradient_bg(surface, theme["bg"], theme["bg_gradient"])

    now = datetime.datetime.now()
    time_fmt = "%H:%M:%S" if settings["show_seconds"] else "%H:%M"
    time_str = now.strftime(time_fmt)
    date_str = now.strftime(settings["date_format"])

    time_display.update(time_str, now_t, animate=settings["animations"])

    base_font = fonts["clock"]
    approx_w, approx_h = base_font.size(time_str)
    top_y = h // 2 - 20 - approx_h // 2
    time_rect = time_display.draw(surface, base_font, theme["fg"], w // 2, top_y, now_t)

    # Тонкая линия-акцент под временем
    line_w = max(0, min(time_rect.width + 40, w - 80))
    pygame.draw.line(
        surface, theme["accent"],
        (w // 2 - line_w // 2, time_rect.bottom + 18),
        (w // 2 + line_w // 2, time_rect.bottom + 18),
        3,
    )

    date_surf = fonts["date"].render(date_str, True, theme["secondary"])
    surface.blit(date_surf, date_surf.get_rect(center=(w // 2, time_rect.bottom + 55)))

    return time_rect


def main():
    pygame.init()
    settings = load_settings()

    is_first_run = settings.get("first_run", True)
    position_window(settings)
    surface = create_window(settings)
    fonts = make_fonts()
    clock = pygame.time.Clock()
    particles = ParticleSystem()

    lang_screen = LanguageSelectScreen() if is_first_run else None
    menu = None
    show_menu = False
    time_display = SlidingText()

    last_second = -1
    last_hour = -1
    last_position_save = 0.0
    clock_t = 0.0
    running = True

    while running:
        dt = clock.tick(FPS) / 1000.0
        clock_t += dt

        theme = THEMES[settings["theme"]]
        w, h = surface.get_size()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.VIDEORESIZE:
                if not settings["window"]["fullscreen"]:
                    new_w = max(MIN_WIDTH, event.w)
                    new_h = max(MIN_HEIGHT, event.h)
                    settings["window"]["width"] = new_w
                    settings["window"]["height"] = new_h
                    if (new_w, new_h) != (event.w, event.h):
                        surface = pygame.display.set_mode((new_w, new_h), pygame.RESIZABLE)

            elif event.type == pygame.WINDOWMOVED:
                # В обычном pygame нет get_window_position(), поэтому позиция
                # окна запоминается по событию перемещения.
                if not settings["window"]["fullscreen"]:
                    settings["window"]["x"] = event.x
                    settings["window"]["y"] = event.y
                    if clock_t - last_position_save >= 1.0:
                        last_position_save = clock_t
                        save_settings(settings)

            elif event.type == pygame.KEYDOWN:
                if is_first_run:
                    chosen = lang_screen.handle_key(event.key)
                    if chosen:
                        settings["language"] = chosen
                        settings["first_run"] = False
                        is_first_run = False
                        save_settings(settings)
                    continue

                if event.key == pygame.K_F11:
                    settings["window"]["fullscreen"] = not settings["window"]["fullscreen"]
                    if settings["window"]["fullscreen"]:
                        surface = pygame.display.set_mode((0, 0), pygame.FULLSCREEN | pygame.RESIZABLE)
                    else:
                        surface = pygame.display.set_mode(
                            (settings["window"]["width"], settings["window"]["height"]),
                            pygame.RESIZABLE,
                        )
                    save_settings(settings)

                elif event.key in (pygame.K_e, pygame.K_s) and not show_menu:
                    show_menu = True
                    menu = SettingsMenu(settings)

                elif show_menu:
                    if event.key == pygame.K_ESCAPE or event.key in (pygame.K_e, pygame.K_s):
                        show_menu = False
                        save_settings(settings)
                    elif event.key == pygame.K_UP:
                        menu.move(-1)
                    elif event.key == pygame.K_DOWN:
                        menu.move(1)
                    elif event.key == pygame.K_LEFT:
                        menu.change_value(-1)
                    elif event.key == pygame.K_RIGHT:
                        menu.change_value(1)

                elif event.key == pygame.K_ESCAPE:
                    running = False

        if is_first_run:
            lang_screen.draw(surface, fonts, THEMES[settings["theme"]])
            pygame.display.flip()
            continue

        # курсор на главном экране (в меню курсор всегда виден)
        if show_menu:
            pygame.mouse.set_visible(True)
        else:
            pygame.mouse.set_visible(settings["show_cursor"])

        time_rect = draw_clock_screen(surface, fonts, theme, settings, time_display, clock_t)

        now = datetime.datetime.now()
        if settings["particles_enabled"]:
            if settings["particles_on_tick"] and now.second != last_second:
                last_second = now.second
                cx, cy = time_rect.centerx, time_rect.bottom + 10
                particles.burst(cx, cy, theme["particle"], count=10,
                                 speed_range=(0.4, 1.6), life_range=(0.5, 1.0))
            if settings["particles_on_hour"] and now.minute == 0 and now.second == 0 and now.hour != last_hour:
                last_hour = now.hour
                particles.burst(w // 2, h // 2, theme["accent"], count=90,
                                 speed_range=(1.5, 5.0), life_range=(1.0, 2.0), size_range=(2, 6))
        else:
            particles.clear()

        particles.update(dt)
        particles.draw(surface)

        hint_color = theme["secondary"]
        hint_text = f"{t(settings['language'], 'hint_open')}   {t(settings['language'], 'hint_fullscreen')}"
        hint_surf = emoji_text.render_text(hint_text, size=15, color=hint_color, bold=False)
        surface.blit(hint_surf, (16, h - hint_surf.get_height() - 12))

        if show_menu:
            menu.draw(surface, fonts, theme)

        pygame.display.flip()

    save_settings(settings)
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
