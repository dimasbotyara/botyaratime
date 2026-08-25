# -*- coding: utf-8 -*-
"""
Рендер текста с эмодзи через Pillow.

Штатный pygame.font не умеет цветные эмодзи-глифы (вместо них — пустые
квадраты), поэтому строку разбиваем на куски "обычный текст" / "эмодзи"
и рисуем их разными шрифтами через PIL, а результат конвертируем в
pygame.Surface. Если Pillow или подходящих шрифтов на системе нет —
тихо откатываемся на обычный pygame-рендер (без эмодзи, но без краша).
"""
import os
import re
import functools

import pygame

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
    "\U0000FE0F"
    "]+",
    flags=re.UNICODE,
)

# Захардкоженные пути - последний рубеж, если ничего не нашлось ни через
# pygame/fontconfig, ни через glob-поиск по стандартным папкам ОС.
_EMOJI_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
    "/usr/share/fonts/noto/NotoColorEmoji.ttf",
    "/usr/share/fonts/truetype/noto-emoji/NotoColorEmoji.ttf",
    "/usr/share/fonts/google-noto-emoji/NotoColorEmoji.ttf",
    "/usr/share/fonts/google-noto/NotoColorEmoji.ttf",
    "C:/Windows/Fonts/seguiemj.ttf",
    "/System/Library/Fonts/Apple Color Emoji.ttc",
]

_TEXT_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]

# Названия шрифтов, которые пробуем найти через pygame/SDL2 (а оно, в свою
# очередь, использует fontconfig на Linux, DirectWrite на Windows, CoreText
# на macOS) - это надёжнее захардкоженных путей и работает на любой ОС.
_TEXT_FONT_NAMES = [
    "notosans", "dejavusans", "liberationsans", "arial",
    "segoeui", "helvetica", "verdana", "freesans", "sans",
]
_EMOJI_FONT_NAMES = [
    "notocoloremoji", "noto color emoji", "notoemoji",
    "segoeuiemoji", "segoe ui emoji", "applecoloremoji",
    "apple color emoji", "twemoji", "emojione color",
]

# Стандартные папки со шрифтами по ОС - шаримся glob'ом, если ни имя,
# ни готовый путь не сработали.
_FONT_SEARCH_DIRS = [
    "/usr/share/fonts",
    "/usr/local/share/fonts",
    os.path.expanduser("~/.fonts"),
    os.path.expanduser("~/.local/share/fonts"),
    "C:/Windows/Fonts",
    "/System/Library/Fonts",
    "/Library/Fonts",
    os.path.expanduser("~/Library/Fonts"),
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


def _glob_search(patterns):
    """Ищет файлы шрифтов по маске в стандартных папках ОС."""
    for base in _FONT_SEARCH_DIRS:
        if not os.path.isdir(base):
            continue
        for root, _dirs, files in os.walk(base):
            for fname in files:
                low = fname.lower()
                if low.endswith((".ttf", ".ttc", ".otf")) and any(p in low for p in patterns):
                    return os.path.join(root, fname)
    return None


def _find_font(hardcoded, name_list, bold, glob_patterns):
    # 1. Пытаемся через pygame/SDL2 (fontconfig / DirectWrite / CoreText)
    path = _pygame_match_font(name_list, bold=bold)
    if path and os.path.exists(path):
        return path
    # 2. Захардкоженные типовые пути по ОС
    for p in hardcoded:
        if os.path.exists(p):
            return p
    # 3. Полный обход стандартных папок со шрифтами по маске имени
    return _glob_search(glob_patterns)


@functools.lru_cache(maxsize=1)
def _text_font_path():
    patterns = ["dejavusans", "notosans", "liberationsans", "arial", "segoeui", "verdana"]
    return _find_font(_TEXT_FONT_CANDIDATES, _TEXT_FONT_NAMES, False, patterns)


@functools.lru_cache(maxsize=1)
def _emoji_font_path():
    # 1. fontconfig напрямую (самый надёжный способ на Linux)
    path = _fc_lookup_emoji_path()
    if path and os.path.exists(path):
        return path
    # 2. через SDL2 / захардкоженные пути / glob
    patterns = ["coloremoji", "emoji"]
    path = _find_font(_EMOJI_FONT_CANDIDATES, _EMOJI_FONT_NAMES, False, patterns)
    if path:
        return path
    # 3. эмодзи-шрифта в системе действительно нет - предупреждаем один раз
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


@functools.lru_cache(maxsize=64)
def _load_text_font(size):
    path = _text_font_path()
    if path:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return None  # сигнал наверх: нормального шрифта нет вообще, уходим в pygame-fallback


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


def _render_emoji_glyph(ch, target_px):
    """Рисует один emoji-символ на 'родном' размере шрифта и ужимает до target_px."""
    font, strike = _emoji_strike_font()
    if font is None:
        return None
    canvas = strike * 2
    tmp = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    try:
        d.text((0, 0), ch, font=font, embedded_color=True)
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

    text_font = _load_text_font(size)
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
            for ch in s:
                glyph = _render_emoji_glyph(ch, emoji_px)
                if glyph is not None:
                    pieces.append(("emoji_img", glyph, glyph.width))
                    total_w += glyph.width
                else:
                    # emoji-шрифта нет вовсе - рисуем символ обычным шрифтом
                    # (может быть тофу, но хотя бы не пропадает молча)
                    w = int(text_font.getlength(ch)) if hasattr(text_font, "getlength") else text_font.getsize(ch)[0]
                    pieces.append(("text", ch, w))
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
    font = pygame.font.SysFont("Segoe UI, Arial", size, bold=bold)
    return font.render(text, True, color)
