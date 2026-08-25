"""Общие константы проекта."""
import os

# Конфиг храним прямо в папке проекта, а не в домашней директории пользователя.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE_DIR, "botyaratime_settings.json")

FPS = 60
MIN_WIDTH, MIN_HEIGHT = 520, 340
DEFAULT_WIDTH, DEFAULT_HEIGHT = 900, 560

DATE_PRESETS = [
    "%d.%m.%Y",
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%A, %d %B %Y",
    "%d %B",
    "%B %d, %Y",
]
