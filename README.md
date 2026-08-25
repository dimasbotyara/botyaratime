# botyaratime 🕐

[Читать на русском языке](README_RU.md)

A stylish desktop clock built with Pygame — particles, themes, and a deep settings menu.

## Install

```bash
pip install -r requirements.txt
python main.py
```

Requires **pygame 2.x** (uses `pygame.display.get_window_position`) and **Pillow** (used to render color emoji, since pygame's own font module can't).

> ⚠️ If emoji aren't showing in the UI (but regular text looks fine) — your
> system simply has no color emoji font installed. Grab one:
> - **Ubuntu/Debian**: `sudo apt install fonts-noto-color-emoji`
> - **Fedora**: `sudo dnf install google-noto-emoji-color-fonts`
> - **Arch**: `sudo pacman -S noto-fonts-emoji`
> - **Windows/macOS**: usually built in already (Segoe UI Emoji / Apple Color Emoji)
>
> The app prints a hint to the console if no emoji font is found.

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
- 😀 Real color emoji throughout the UI, rendered via Pillow instead of pygame's own (emoji-blind) font module
- 📅 Configurable date format with ready-made presets (`%d.%m.%Y`, ISO, US-style, full text, etc.)
- 🖱 Option to hide the cursor on the main screen
- 🎬 Animation toggle

## Project structure

```
botyaratime/
├── main.py              # entry point, main loop, window handling, clock rendering
├── ui.py                 # first-run language screen + settings menu
├── clock_display.py       # odometer-style digit transition animation
├── emoji_text.py            # Pillow-based color emoji text rendering
├── themes.py                 # theme color palettes
├── localization.py            # UI strings for 5 languages
├── particles.py                 # particle system
├── settings_manager.py           # JSON settings & window geometry load/save
└── config.py                       # constants, paths, date presets
```

Settings are stored in `botyaratime_settings.json` right inside the project folder (git-ignored, so it never ends up in the repo).

## License

MIT — see [LICENSE](LICENSE).
