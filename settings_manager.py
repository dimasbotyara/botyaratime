"""Загрузка / сохранение настроек и геометрии окна в JSON."""
import json
import os
from config import SETTINGS_FILE, DEFAULT_WIDTH, DEFAULT_HEIGHT

DEFAULT_SETTINGS = {
    "first_run": True,
    "language": "ru",
    "theme": "default_dark",
    "animations": True,
    "particles_enabled": True,
    "particles_on_tick": True,
    "particles_on_hour": True,
    "show_cursor": True,
    "show_seconds": True,
    "date_format": "%d.%m.%Y",
    "window": {
        "x": None,
        "y": None,
        "width": DEFAULT_WIDTH,
        "height": DEFAULT_HEIGHT,
        "fullscreen": False,
    },
}


def _deep_merge(base, override):
    result = dict(base)
    for k, v in override.items():
        if k in result and isinstance(result[k], dict) and isinstance(v, dict):
            result[k] = _deep_merge(result[k], v)
        else:
            result[k] = v
    return result


def load_settings():
    if not os.path.exists(SETTINGS_FILE):
        return json.loads(json.dumps(DEFAULT_SETTINGS))
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return _deep_merge(DEFAULT_SETTINGS, data)
    except (json.JSONDecodeError, OSError):
        return json.loads(json.dumps(DEFAULT_SETTINGS))


def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except OSError:
        pass
