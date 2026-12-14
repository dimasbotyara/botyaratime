# botyaratime 🕐

[Читать на русском языке](README_RU.md)

A stylish desktop clock built with Pygame — particles, themes, and a deep settings menu.

## Install and run from source

```bash
python -m pip install -r requirements.txt
python main.py
```

Requires Python 3.10 or later. Runtime dependencies are listed in `requirements.txt`: Pygame, Pillow, and platformdirs.

The application bundles DejaVu Sans and Noto Color Emoji in `assets/fonts`, so text and color emoji do not depend on fonts installed on the user's computer. The font license notices are included beside the font files. There are no image or sound files required by the current UI.

## User settings

Settings are stored in the operating system's per-user configuration directory, not in the project or installation folder:

- **Linux:** `$XDG_CONFIG_HOME/botyaratime/settings.json` (normally `~/.config/botyaratime/settings.json`)
- **macOS:** `~/Library/Application Support/botyaratime/settings.json`
- **Windows:** `%LOCALAPPDATA%\botyaratime\settings.json`

If an older `botyaratime_settings.json` is found beside the source or executable, its settings are copied to the new location on first launch. The old file is left untouched.

## Controls

| Key | Action |
|---|---|
| `E` or `S` | open / close settings menu |
| `F11` | toggle fullscreen |
| `↑ / ↓` | navigate menu items |
| `← / →` | change the selected item's value |
| `Esc` | close settings / quit the app |

On first launch the app asks you to pick a UI language (Russian is first in the list, but English and others are right there too).

## Features

- 🕐 Big digital clock with the date underneath
- 🎞 Odometer-style digit transitions: only the characters that actually changed slide out upward while the new ones slide in from below — no more whole-clock "bouncing"
- 🪟 Freely movable and resizable window; remembers position, size, and fullscreen state between launches
- 🎨 10 themes: Default Dark/Light, Catppuccin Mocha, Nord, Dracula, Gruvbox, Tokyo Night, Solarized Dark, One Dark, Monokai
- ✨ Particle bursts on every second tick and on the hour change (toggle each independently)
- 🌍 5 UI languages: Russian (default), English, Deutsch, Español, Français — with flags
- 😀 Color emoji and consistent text rendering using bundled fonts
- 📅 Configurable date format with ready-made presets (`%d.%m.%Y`, ISO, US-style, full text, etc.)
- 🖱 Option to hide the cursor on the main screen
- 🎬 Animation toggle

## Build locally

Install the build dependencies and create a standalone executable with PyInstaller:

```bash
python -m pip install -r requirements-build.txt
python -m PyInstaller --clean --noconfirm botyaratime.spec
```

PyInstaller places the application in `dist/`. The spec file explicitly bundles Pygame, Pillow, and every font resource from `assets/fonts`. To package the local build with the README and license:

```bash
python scripts/package_release.py --version dev
```

The resulting archive is written to `release-assets/`.

## Automated releases

Pushing a version tag such as `v1.0.0` starts the GitHub Actions release workflow. It builds standalone Windows, Linux, and macOS packages, then creates a GitHub Release and attaches all three platform archives:

```bash
git tag -a v1.0.0 -m "botyaratime v1.0.0"
git push origin v1.0.0
```

The workflow is defined in `.github/workflows/release.yml`; pull requests and pushes to the main development branches run the checks in `.github/workflows/ci.yml`.

## Project structure

```
botyaratime/
├── .github/workflows/    # CI and tag-triggered release builds
├── assets/fonts/         # bundled DejaVu Sans and Noto Color Emoji fonts + notices
├── scripts/              # release archive helper
├── tests/                # settings and resource-path tests
├── main.py               # entry point, main loop, window handling, clock rendering
├── ui.py                 # first-run language screen + settings menu
├── clock_display.py      # odometer-style digit transition animation
├── emoji_text.py         # Pillow-based color emoji text rendering
├── themes.py             # theme color palettes
├── localization.py       # UI strings for 5 languages
├── particles.py          # particle system
├── settings_manager.py   # OS config-directory settings load/save and migration
├── config.py             # constants, bundled-resource and user-config paths
├── requirements.txt      # runtime dependencies
├── requirements-build.txt
└── botyaratime.spec       # PyInstaller one-file build definition
```

## License

MIT — see [LICENSE](LICENSE). Bundled fonts retain their own license notices in `assets/fonts/`.
