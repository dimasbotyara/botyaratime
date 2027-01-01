"""Load, migrate, and save settings in the user's OS configuration directory."""
import copy
import datetime
import json
import os
import tempfile
from pathlib import Path

from config import (
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    LEGACY_SETTINGS_FILE,
    SETTINGS_FILE,
)
from localization import LANGUAGE_ORDER
from themes import THEME_ORDER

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


_BOOLEAN_KEYS = (
    "first_run",
    "animations",
    "particles_enabled",
    "particles_on_tick",
    "particles_on_hour",
    "show_cursor",
    "show_seconds",
)


def _is_valid_date_format(value):
    if not isinstance(value, str) or not value:
        return False
    try:
        datetime.datetime.now().strftime(value)
    except (ValueError, TypeError):
        return False
    return True


def sanitize_settings(settings):
    """Приводит загруженные настройки к безопасным значениям по умолчанию.

    Файл настроек может быть отредактирован вручную или получен при миграции
    из старой версии, поэтому неизвестная тема/язык, строка вместо булева
    значения или нечисловой размер окна не должны ронять приложение.
    Некорректные значения заменяются значениями по умолчанию.
    """
    result = copy.deepcopy(settings)

    for key in _BOOLEAN_KEYS:
        if not isinstance(result.get(key), bool):
            result[key] = copy.deepcopy(DEFAULT_SETTINGS[key])

    if result.get("language") not in LANGUAGE_ORDER:
        result["language"] = copy.deepcopy(DEFAULT_SETTINGS["language"])
    if result.get("theme") not in THEME_ORDER:
        result["theme"] = copy.deepcopy(DEFAULT_SETTINGS["theme"])
    if not _is_valid_date_format(result.get("date_format")):
        result["date_format"] = copy.deepcopy(DEFAULT_SETTINGS["date_format"])

    window = result.get("window")
    if not isinstance(window, dict):
        result["window"] = copy.deepcopy(DEFAULT_SETTINGS["window"])
        return result

    default_window = DEFAULT_SETTINGS["window"]
    for key in ("x", "y"):
        value = window.get(key)
        if value is not None and (isinstance(value, bool) or not isinstance(value, int)):
            window[key] = copy.deepcopy(default_window[key])
    for key in ("width", "height"):
        value = window.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            window[key] = copy.deepcopy(default_window[key])
    if not isinstance(window.get("fullscreen"), bool):
        window["fullscreen"] = copy.deepcopy(default_window["fullscreen"])
    return result


def _deep_merge(base, override):
    """Merge a settings document over defaults without sharing mutable values."""
    result = copy.deepcopy(base)
    if not isinstance(override, dict):
        return result

    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def _read_settings(path):
    try:
        with Path(path).open("r", encoding="utf-8") as settings_file:
            data = json.load(settings_file)
    except (json.JSONDecodeError, OSError, UnicodeError):
        return None
    return data if isinstance(data, dict) else None


def load_settings():
    """Read current settings, migrating the pre-OS-config file if found."""
    data = _read_settings(SETTINGS_FILE)
    if data is not None:
        return sanitize_settings(_deep_merge(DEFAULT_SETTINGS, data))

    legacy_path = Path(LEGACY_SETTINGS_FILE)
    if legacy_path != Path(SETTINGS_FILE):
        legacy_data = _read_settings(legacy_path)
        if legacy_data is not None:
            settings = sanitize_settings(_deep_merge(DEFAULT_SETTINGS, legacy_data))
            save_settings(settings)
            return settings

    return sanitize_settings(copy.deepcopy(DEFAULT_SETTINGS))


def save_settings(settings):
    """Atomically save settings; return False rather than crashing on I/O errors."""
    settings_path = Path(SETTINGS_FILE)
    temporary_path = None
    try:
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        file_descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{settings_path.name}.",
            suffix=".tmp",
            dir=str(settings_path.parent),
        )
        temporary_path = Path(temporary_name)
        with os.fdopen(file_descriptor, "w", encoding="utf-8") as settings_file:
            json.dump(settings, settings_file, ensure_ascii=False, indent=2)
            settings_file.write("\n")
        os.replace(temporary_path, settings_path)
        return True
    except (OSError, TypeError, ValueError):
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass
        return False
