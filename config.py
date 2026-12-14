"""Application constants and paths for bundled resources and user settings."""
import sys
from pathlib import Path

from platformdirs import user_config_dir

APP_NAME = "botyaratime"

# PyInstaller extracts a one-file bundle to ``sys._MEIPASS``. In a regular
# source checkout, resources live next to this module.
_BUNDLE_DIR = getattr(sys, "_MEIPASS", None)
RESOURCE_DIR = Path(_BUNDLE_DIR) if _BUNDLE_DIR else Path(__file__).resolve().parent


def resource_path(*parts):
    """Return the path to a resource in both source and frozen builds."""
    return RESOURCE_DIR.joinpath(*parts)


CONFIG_DIR = Path(user_config_dir(APP_NAME, appauthor=False))
SETTINGS_FILE = CONFIG_DIR / "settings.json"

# Earlier versions saved settings beside the source file. Read that file once
# and migrate it to the OS-specific config directory when possible.
if getattr(sys, "frozen", False):
    _LEGACY_SETTINGS_DIR = Path(sys.executable).resolve().parent
else:
    _LEGACY_SETTINGS_DIR = Path(__file__).resolve().parent
LEGACY_SETTINGS_FILE = _LEGACY_SETTINGS_DIR / "botyaratime_settings.json"

FONT_REGULAR = resource_path("assets", "fonts", "DejaVuSans.ttf")
FONT_BOLD = resource_path("assets", "fonts", "DejaVuSans-Bold.ttf")
EMOJI_FONT = resource_path("assets", "fonts", "NotoColorEmoji.ttf")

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
