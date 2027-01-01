# -*- coding: utf-8 -*-
"""
Рендер текста с эмодзи через Pillow.

Штатный pygame.font не умеет цветные эмодзи-глифы (вместо них — пустые
квадраты), поэтому строку разбиваем на куски "обычный текст" / "эмодзи"
и рисуем их разными шрифтами через PIL, а результат конвертируем в
pygame.Surface. Шрифты приложения находятся в assets/fonts и включаются в
сборку. Если Pillow или комплектные шрифты недоступны, используется обычный
pygame-рендер (без цветных эмодзи, но без краша).
"""
import os
import re
import functools

import pygame

from config import EMOJI_FONT, FONT_BOLD, FONT_REGULAR

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


_EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000026FF"
    "\U00002700-\U000027BF"
    "\U0001F1E6-\U0001F1FF"
    "\U00002B00-\U00002BFF"
    "\U00002300-\U000023FF"
    "\U0000200D"  # zero width joiner — часть ZWJ-последовательностей
    "\U000020E3"  # combining enclosing keycap
    "\U0000FE00-\U0000FE0F"  # вариационные селекторы
    "]+",
    flags=re.UNICODE,
)

# Приоритет — шрифты, включённые в проект и сборку. Системные варианты
# остаются запасным вариантом для запуска исходников без папки assets.
_TEXT_FONT_NAMES = [
    "notosans", "dejavusans", "liberationsans", "arial",
    "segoeui", "helvetica", "verdana", "freesans", "sans",
]
_EMOJI_FONT_NAMES = [
    "notocoloremoji", "noto color emoji", "notoemoji",
    "segoeuiemoji", "segoe ui emoji", "applecoloremoji",
    "apple color emoji", "twemoji", "emojione color",
]


def _fc_lookup_emoji_path():
    """На Linux с fontconfig спрашиваем напрямую fc-match/fc-list - это
    надёжнее, чем гадать по именам через SDL2."""
    import subprocess
    import shutil

    if not shutil.which("fc-match"):
        return None
    try:
        out = subprocess.run(
            ["fc-match", "-f", "%{file}", "emoji"],
            capture_output=True, text=True, timeout=2,
        )
        path = out.stdout.strip()
        if path and os.path.exists(path):
            return path
    except Exception:
        pass
    # fc-match иногда возвращает первый попавшийся шрифт вместо emoji,
    # если алиас "emoji" не настроен - подстрахуемся через fc-list.
    if shutil.which("fc-list"):
        try:
            out = subprocess.run(
                ["fc-list", ":", "file"], capture_output=True, text=True, timeout=3,
            )
            for line in out.stdout.splitlines():
                low = line.lower()
                if "emoji" in low and low.strip().rstrip(":").endswith((".ttf", ".ttc", ".otf")):
                    return line.split(":")[0].strip()
        except Exception:
            pass
    return None


def _pygame_match_font(names, bold=False):
    """Просит pygame/SDL2 найти системный шрифт по имени - кроссплатформенно."""
    try:
        pygame.font.init()
        for name in names:
            path = pygame.font.match_font(name, bold=bold)
            if path:
                return path
    except Exception:
        pass
    return None


@functools.lru_cache(maxsize=2)
def _text_font_path(bold=False):
    bundled_font = FONT_BOLD if bold else FONT_REGULAR
    if bundled_font.is_file():
        return str(bundled_font)
    return _pygame_match_font(_TEXT_FONT_NAMES, bold=bold)


@functools.lru_cache(maxsize=1)
def _emoji_font_path():
    if EMOJI_FONT.is_file():
        return str(EMOJI_FONT)

    # When running unpackaged source, permit a system emoji font as a fallback.
    path = _fc_lookup_emoji_path()
    if path and os.path.exists(path):
        return path
    path = _pygame_match_font(_EMOJI_FONT_NAMES)
    if path and os.path.exists(path):
        return path

    _warn_no_emoji_font()
    return None


@functools.lru_cache(maxsize=1)
def _warn_no_emoji_font():
    import sys
    msg = (
        "\n[botyaratime] Цветной emoji-шрифт не найден в системе — эмодзи не будут "
        "отображаться (обычный текст при этом рендерится нормально).\n"
        "Поставь один из вариантов и перезапусти приложение:\n"
        "  Ubuntu/Debian:  sudo apt install fonts-noto-color-emoji\n"
        "  Fedora:         sudo dnf install google-noto-emoji-color-fonts\n"
        "  Arch:           sudo pacman -S noto-fonts-emoji\n"
        "  Windows/macOS:  emoji-шрифт обычно уже есть в системе (Segoe UI Emoji / "
        "Apple Color Emoji), но если нет — просто убедись, что система обновлена.\n"
    )
    print(msg, file=sys.stderr)
    return True


@functools.lru_cache(maxsize=128)
def _load_text_font(size, bold=False):
    path = _text_font_path(bold=bold)
    if path:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return None  # fallback to pygame if no bundled or system font can be loaded


@functools.lru_cache(maxsize=1)
def _emoji_strike_font():
    """
    Растровые emoji-шрифты (Noto Color Emoji и др.) хранят глифы только
    в паре фиксированных пиксельных размеров ("strike"). Если попросить
    Pillow нарисовать их на произвольном размере (например 20px под текст
    меню), FreeType молча не находит нужный strike и рисует пустоту —
    без ошибки, просто "ничего". Поэтому рендерим на одном из штатных
    крупных размеров, а потом уменьшаем картинку сами.
    """
    path = _emoji_font_path()
    if not path:
        return None, None
    for candidate in (160, 136, 128, 109, 96, 72, 48, 36):
        try:
            f = ImageFont.truetype(path, candidate)
            return f, candidate
        except Exception:
            continue
    return None, None


@functools.lru_cache(maxsize=128)
def _render_emoji_glyph(cluster, target_px):
    """Рисует один графемный кластер emoji на 'родном' размере шрифта
    и ужимает до target_px. Кластер рисуется целиком, чтобы шрифт мог собрать
    флаг или ZWJ-последовательность в один глиф."""
    font, strike = _emoji_strike_font()
    if font is None:
        return None

    # Ширина канвы должна вмещать самую широкую последовательность (флаг,
    # семья, радуга и т.п.) — иначе края глифа обрезаются.
    try:
        probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        text_w = int(probe.textlength(cluster, font=font))
    except Exception:
        text_w = strike * len(cluster)
    canvas_w = max(strike * 2, text_w + strike * 2)
    canvas_h = strike * 2

    tmp = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    try:
        d.text((strike, 0), cluster, font=font, embedded_color=True)
    except Exception:
        return None
    bbox = tmp.getbbox()
    if not bbox:
        return None
    cropped = tmp.crop(bbox)
    if cropped.width == 0 or cropped.height == 0:
        return None
    scale = target_px / max(cropped.width, cropped.height)
    new_w = max(1, int(round(cropped.width * scale)))
    new_h = max(1, int(round(cropped.height * scale)))
    try:
        return cropped.resize((new_w, new_h), Image.LANCZOS)
    except Exception:
        return cropped.resize((new_w, new_h))


def _is_regional_indicator(ch):
    return "\U0001F1E6" <= ch <= "\U0001F1FF"


def _is_emoji_modifier(ch):
    return "\U0001F3FB" <= ch <= "\U0001F3FF"


def _split_emoji_clusters(text):
    """Разбивает emoji-строку на графемные кластеры.

    Отдельные code point складываются в один кластер, если они образуют флаг
    (пара regional indicator), ZWJ-последовательность (семья, профессия и т.п.),
    а также когда за базовым символом следуют тон кожи, вариационный селектор
    или заключённый keycap. Рисовать такой кластер нужно одной строкой через
    Pillow — иначе шрифт/шейкер не соберёт из него единый глиф.
    """
    clusters = []
    i = 0
    n = len(text)
    while i < n:
        start = i
        if _is_regional_indicator(text[i]) and i + 1 < n and _is_regional_indicator(text[i + 1]):
            clusters.append(text[i:i + 2])
            i += 2
            continue
        i += 1
        while i < n:
            nxt = text[i]
            if nxt == "\u200d":  # ZWJ: склеиваем соседние символы в один глиф
                i += 1
                if i < n:
                    i += 1
                continue
            if "\uFE00" <= nxt <= "\uFE0F" or _is_emoji_modifier(nxt) or nxt == "\u20e3":
                i += 1
                continue
            break
        clusters.append(text[start:i])
    return clusters


def _split_runs(text):
    """Возвращает список (is_emoji, substring)."""
    runs = []
    pos = 0
    for m in _EMOJI_PATTERN.finditer(text):
        if m.start() > pos:
            runs.append((False, text[pos:m.start()]))
        runs.append((True, m.group()))
        pos = m.end()
    if pos < len(text):
        runs.append((False, text[pos:]))
    return runs or [(False, text)]


@functools.lru_cache(maxsize=256)
def render_text(text, size=20, color=(255, 255, 255), bold=True):
    """Рендерит строку (с эмодзи или без) и возвращает pygame.Surface с альфой."""
    if not PIL_AVAILABLE or not text:
        return _pygame_fallback(text, size, color, bold)

    text_font = _load_text_font(size, bold=bold)
    if text_font is None:
        # Ни один нормальный TTF-шрифт с кириллицей/юникодом не найден -
        # PIL.ImageFont.load_default() рисует только ASCII квадратиками,
        # так что лучше сразу отдать это pygame.font.SysFont (у него своя,
        # более надёжная кроссплатформенная логика поиска шрифтов).
        return _pygame_fallback(text, size, color, bold)

    runs = _split_runs(text)
    r, g, b = color[:3]
    emoji_px = int(size * 1.05)  # эмодзи визуально чуть мельче текста того же size

    # Первый проход: измеряем и подготавливаем куски для рисования.
    pieces = []  # (kind, payload, width)
    total_w = 0
    max_h = size + 6

    for is_emoji, s in runs:
        if is_emoji:
            for cluster in _split_emoji_clusters(s):
                glyph = _render_emoji_glyph(cluster, emoji_px)
                if glyph is not None:
                    pieces.append(("emoji_img", glyph, glyph.width))
                    total_w += glyph.width
                else:
                    # emoji-шрифта нет вовсе - рисуем кластер обычным шрифтом
                    # (может быть тофу, но хотя бы не пропадает молча)
                    w = int(text_font.getlength(cluster)) if hasattr(text_font, "getlength") else text_font.getsize(cluster)[0]
                    pieces.append(("text", cluster, w))
                    total_w += w
        else:
            w = int(text_font.getlength(s)) if hasattr(text_font, "getlength") else text_font.getsize(s)[0]
            pieces.append(("text", s, w))
            total_w += w

    total_w = max(total_w, 1)
    img = Image.new("RGBA", (total_w, max_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    x = 0
    baseline_y = (max_h - emoji_px) // 2
    for kind, payload, w in pieces:
        if kind == "emoji_img":
            y = baseline_y - (payload.height - emoji_px) // 2
            img.alpha_composite(payload, (x, max(0, y)))
        else:
            draw.text((x, 0), payload, font=text_font, fill=(r, g, b, 255))
        x += w

    data = img.tobytes()
    surf = pygame.image.frombuffer(data, img.size, "RGBA")
    return surf.convert_alpha()


def _pygame_fallback(text, size, color, bold):
    pygame.font.init()
    bundled_font = FONT_BOLD if bold else FONT_REGULAR
    try:
        font = pygame.font.Font(str(bundled_font), size)
    except (OSError, pygame.error):
        font = pygame.font.SysFont("sans", size, bold=bold)
    return font.render(text, True, color)
